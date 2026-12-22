import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()  # Load variables from the .env file

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "school_management")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = client[DB_NAME]