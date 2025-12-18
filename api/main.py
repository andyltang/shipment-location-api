from fastapi import FastAPI, HTTPException, Body, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from mongo_client import MyMongoClient
from datetime import datetime, timezone

app = FastAPI(title="Shipment Location API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # allow all origins
    allow_methods=["*"],      # allow all HTTP methods
)

collection = MyMongoClient().client.db.jobs

JOB = 'job'
SHIPMENT = 'shipment'
STATUS = 'status'
LATITUDE = 'latitude'
LONGITUDE = 'longitude'
LAST_UPDATED = 'lastUpdated'


@app.post("/v1/webhooks/jobs")
def receive_job(payload: dict = Body(...)):
  validate_payload(payload, [JOB, SHIPMENT, STATUS])
  job = payload[JOB]
  shipment = payload[SHIPMENT]
  status = payload[STATUS]
  lastUpdated = datetime.fromisoformat(payload[LAST_UPDATED])

  # find existing document to compare if new message is out of order
  existing = collection.find_one(
      {"job": job},
      {"lastUpdated": 1}
  )
  if existing and "lastUpdated" in existing:
    if existing['lastUpdated'] > lastUpdated:
      return  # latest timestamp is indeed the latest, do not update record

  result = collection.update_one(
    filter={"shipment": shipment},
    update={"$set": {
      "job": job,
      "shipment": shipment,
      "status": status,
      "lastUpdated": lastUpdated
    }}, 
    upsert=True
  )

@app.post("/v1/webhooks/locations")
def receive_location(payload: dict = Body(...)):
  validate_payload(payload, [SHIPMENT, LATITUDE, LONGITUDE])
  shipment = payload[SHIPMENT]
  latitude = float(payload[LATITUDE])
  longitude = float(payload[LONGITUDE])
  lastUpdated = datetime.fromisoformat(payload[LAST_UPDATED])

  # find existing document to compare if new message is out of order
  existing = collection.find_one(
      {"shipment": shipment},
      {"lastUpdated": 1}
  )
  if existing and "lastUpdated" in existing:
    if existing['lastUpdated'] > lastUpdated:
      return  # latest timestamp is indeed the latest, do not update record

  result = collection.update_one(
    filter={"shipment": shipment}, 
    update={"$set": {
      "shipment": shipment,
      "latitude": latitude,
      "longitude": longitude,
      "lastUpdated": lastUpdated
    }}, 
    upsert=True
  )

@app.get("/v1/jobs")
def get_job(job_id: str | None = Query(default=None)):
  if job_id is None:
    result = collection.find({"job": {"$exists": True}}, {"_id": 0})
    return list(result)

  result = collection.find_one({"job": job_id})

  if result is None:
    raise HTTPException(status_code=404, detail="Job not found")

  return {
    "job": result.get(JOB),
    "shipment": result.get(SHIPMENT),
    "status": result.get(STATUS),
    "latitude": result.get(LATITUDE),
    "longitude": result.get(LONGITUDE),
    "lastUpdated": result.get(LAST_UPDATED)
  }

app.mount("/static", StaticFiles(directory="static", html=True), name="static")


def validate_payload(payload: dict, required: list[str]):
  for field in required:
    if field not in payload:
      raise HTTPException(
        status_code=400,
        detail=f"Field cannot be found: {field}"
      )
    if payload[field] is None:
      raise HTTPException(
        status_code=400,
        detail=f"Field value cannot be null: {field}"
      )
  