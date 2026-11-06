from functools import lru_cache

from django.conf import settings
from pymongo import ASCENDING, DESCENDING, MongoClient

COLLECTION_NAME = "summaries"


@lru_cache
def get_collection():
    collection = MongoClient(settings.MONGO_URL, tz_aware=True)[settings.MONGO_DB][COLLECTION_NAME]
    collection.create_index([("sensor_code", ASCENDING), ("period_start", ASCENDING)], unique=True)
    return collection


def add_summary(summary):
    return get_collection().insert_one(summary).inserted_id


def add_summaries(summaries):
    return len(get_collection().insert_many(summaries).inserted_ids)


def find_summaries(sensor_code, start, end):
    query = {"sensor_code": sensor_code, "period_start": {"$gte": start, "$lt": end}}
    return list(get_collection().find(query).sort("period_start", ASCENDING))


def get_latest_summary(sensor_code):
    return get_collection().find_one({"sensor_code": sensor_code}, sort=[("period_start", DESCENDING)])


def delete_summaries_before(moment):
    return get_collection().delete_many({"period_start": {"$lt": moment}}).deleted_count


def count_summaries():
    return get_collection().count_documents({})
