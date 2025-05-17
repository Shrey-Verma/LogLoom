from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from settings import settings

mongodb_client = MongoClient(settings.mongodb_uri, server_api=ServerApi("1"))
