"""MongoDB connection. Set MONGO_URI to your Atlas / local URI.
USE_MOCK=1 uses an in-memory database (handy for demos and tests)."""
import os
if os.getenv("USE_MOCK") == "1":
    import mongomock
    _client = mongomock.MongoClient()
else:
    from pymongo import MongoClient
    _client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017"))

db = _client[os.getenv("MONGO_DB", "vvce_mca_certs")]
events = db["events"]
certificates = db["certificates"]
attendance = db["attendance"]
