from __future__ import annotations

from copy import deepcopy
from types import SimpleNamespace

from bson import ObjectId
from pymongo import MongoClient
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from config import MONGODB_DB, MONGODB_URI


class InMemoryCursor:
    def __init__(self, documents: list[dict]):
        self._documents = documents

    def sort(self, key: str, direction: int):
        reverse = direction < 0
        self._documents.sort(key=lambda doc: doc.get(key), reverse=reverse)
        return self

    def __iter__(self):
        return iter(deepcopy(self._documents))


class InMemoryCollection:
    def __init__(self):
        self._documents: list[dict] = []

    def find(self, query: dict | None = None) -> InMemoryCursor:
        query = query or {}
        matches = [
            doc for doc in self._documents
            if all(doc.get(key) == value for key, value in query.items())
        ]
        return InMemoryCursor(matches)

    def find_one(self, query: dict) -> dict | None:
        for document in self._documents:
            if all(document.get(key) == value for key, value in query.items()):
                return deepcopy(document)
        return None

    def insert_one(self, document: dict):
        saved = deepcopy(document)
        saved["_id"] = ObjectId()
        self._documents.append(saved)
        return SimpleNamespace(inserted_id=saved["_id"])

    def delete_one(self, query: dict):
        deleted_count = 0
        remaining = []
        for document in self._documents:
            if deleted_count == 0 and all(
                document.get(key) == value for key, value in query.items()
            ):
                deleted_count = 1
                continue
            remaining.append(document)
        self._documents = remaining
        return SimpleNamespace(deleted_count=deleted_count)


def get_tasks_collection() -> Collection | InMemoryCollection:
    if not MONGODB_URI or not MONGODB_DB:
        return InMemoryCollection()

    try:
        client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
        return client[MONGODB_DB]["tasks"]
    except PyMongoError:
        return InMemoryCollection()


tasks_collection = get_tasks_collection()
