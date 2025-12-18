from pymongo import MongoClient

MONGO_URI = ""

class MyMongoClient:

  def __init__(self, uri: str = MONGO_URI):
    self.client = MongoClient(uri)

