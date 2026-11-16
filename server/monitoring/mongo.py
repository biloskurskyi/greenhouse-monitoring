from datetime import timezone
from functools import lru_cache

from django.conf import settings
from pymongo import ASCENDING, DESCENDING, MongoClient, ReturnDocument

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


def add_reading_to_summary(reading):
    period_start = reading["measured_at"].astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    summary = get_collection().find_one_and_update(
        {"sensor_code": reading["sensor"], "period_start": period_start},
        {
            "$set": {
                "zone_code": reading["zone"],
                "kind": reading["kind"],
                "last_value": reading["value"],
                "last_measured_at": reading["measured_at"],
            },
            "$inc": {"count": 1, "sum": reading["value"]},
            "$min": {"min": reading["value"]},
            "$max": {"max": reading["value"]},
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    average = round(summary["sum"] / summary["count"], 2)
    get_collection().update_one({"_id": summary["_id"]}, {"$set": {"avg": average}})
