import os
import json
import logging
import asyncio
from typing import Dict, List, Any, Optional
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
from app.config import settings

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stadiumiq-db")

class JSONFallbackDatabase:
    """A lightweight JSON-file-based database fallback when MongoDB is unavailable."""
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.collections: Dict[str, str] = {
            "users": os.path.join(self.data_dir, "users.json"),
            "incidents": os.path.join(self.data_dir, "incidents.json"),
            "volunteers": os.path.join(self.data_dir, "volunteers.json")
        }
        # Initialize files if they don't exist
        for col_name, file_path in self.collections.items():
            if not os.path.exists(file_path):
                with open(file_path, "w") as f:
                    json.dump([], f)

    def _read(self, collection: str) -> List[Dict[str, Any]]:
        file_path = self.collections.get(collection)
        if not file_path:
            return []
        try:
            with open(file_path, "r") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading local collection {collection}: {e}")
            return []

    def _write(self, collection: str, data: List[Dict[str, Any]]):
        file_path = self.collections.get(collection)
        if not file_path:
            return
        try:
            with open(file_path, "w") as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error writing local collection {collection}: {e}")

    async def insert_one(self, collection: str, document: Dict[str, Any]) -> Dict[str, Any]:
        data = self._read(collection)
        # Handle auto-incrementing / generating _id if not present
        if "_id" not in document:
            document["_id"] = str(len(data) + 1)
        data.append(document)
        self._write(collection, data)
        return document

    async def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = self._read(collection)
        for item in data:
            match = True
            for k, v in query.items():
                if item.get(k) != v:
                    match = False
                    break
            if match:
                return item
        return None

    async def find_all(self, collection: str, query: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        data = self._read(collection)
        if not query:
            return data
        results = []
        for item in data:
            match = True
            for k, v in query.items():
                if item.get(k) != v:
                    match = False
                    break
            if match:
                results.append(item)
        return results

    async def update_one(self, collection: str, query: Dict[str, Any], update: Dict[str, Any]) -> bool:
        data = self._read(collection)
        updated = False
        for item in data:
            match = True
            for k, v in query.items():
                if item.get(k) != v:
                    match = False
                    break
            if match:
                # Simple set update
                if "$set" in update:
                    for uk, uv in update["$set"].items():
                        item[uk] = uv
                else:
                    item.update(update)
                updated = True
                break
        if updated:
            self._write(collection, data)
        return updated

class StadiumDatabase:
    def __init__(self):
        self.is_mongodb = False
        self.client = None
        self.db = None
        self.fallback_db = JSONFallbackDatabase()

    def connect(self):
        try:
            logger.info(f"Attempting to connect to MongoDB at {settings.MONGODB_URL}")
            # Try to connect with a short timeout so it doesn't block startup
            self.client = MongoClient(settings.MONGODB_URL, serverSelectionTimeoutMS=2000)
            # Trigger connection failure if server is down
            self.client.admin.command('ping')
            self.db = self.client[settings.DATABASE_NAME]
            self.is_mongodb = True
            logger.info("Successfully connected to MongoDB.")
        except (ConnectionFailure, ServerSelectionTimeoutError) as e:
            self.is_mongodb = False
            self.client = None
            self.db = None
            logger.warning(f"MongoDB connection failed: {e}. Falling back to JSON local file storage.")

    async def get_collection_data(self, collection: str, query: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        if self.is_mongodb:
            try:
                loop = asyncio.get_event_loop()
                col = self.db[collection]
                cursor = col.find(query or {})
                return await loop.run_in_executor(None, lambda: list(cursor))
            except Exception as e:
                logger.error(f"MongoDB read error: {e}. Falling back.")
        return await self.fallback_db.find_all(collection, query)

    async def get_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if self.is_mongodb:
            try:
                loop = asyncio.get_event_loop()
                col = self.db[collection]
                return await loop.run_in_executor(None, lambda: col.find_one(query))
            except Exception as e:
                logger.error(f"MongoDB find_one error: {e}. Falling back.")
        return await self.fallback_db.find_one(collection, query)

    async def save_one(self, collection: str, document: Dict[str, Any]) -> Dict[str, Any]:
        if self.is_mongodb:
            try:
                loop = asyncio.get_event_loop()
                col = self.db[collection]
                # Avoid modifications to input
                doc_copy = dict(document)
                res = await loop.run_in_executor(None, lambda: col.insert_one(doc_copy))
                doc_copy["_id"] = str(res.inserted_id)
                return doc_copy
            except Exception as e:
                logger.error(f"MongoDB insert error: {e}. Falling back.")
        return await self.fallback_db.insert_one(collection, document)

    async def update_one(self, collection: str, query: Dict[str, Any], update: Dict[str, Any]) -> bool:
        if self.is_mongodb:
            try:
                loop = asyncio.get_event_loop()
                col = self.db[collection]
                res = await loop.run_in_executor(None, lambda: col.update_one(query, update))
                return res.modified_count > 0
            except Exception as e:
                logger.error(f"MongoDB update error: {e}. Falling back.")
        return await self.fallback_db.update_one(collection, query, update)

# Global DB Instance
db_instance = StadiumDatabase()
db_instance.connect()
