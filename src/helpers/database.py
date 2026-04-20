from pymongo import MongoClient
from helpers.config import get_settings

class Database:
    client = None
    db = None
    
    @classmethod
    def connect(cls):
        settings = get_settings()
        cls.client = MongoClient(settings.MONGODB_URL)
        cls.db = cls.client[settings.APP_NAME]
        return cls.db
    
    @classmethod
    def get_db(cls):
        if cls.db is None:
            cls.connect()
        return cls.db
    
    @classmethod
    def close(cls):
        if cls.client:
            cls.client.close()
            cls.client = None
            cls.db = None
