import math
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from monitoring import mongo
from monitoring.models import Sensor

SEED = 42
DAYS = 14
HOURS_IN_DAY = 24
READINGS_PER_HOUR = 60
WATERING_THRESHOLD = 45
WATERING_LEVEL = 72
DRYING_PER_HOUR = 0.9
FAULT_KIND = "temperature"
FAULT_START_HOUR = 200
FAULT_HOURS = 5
FAULT_VALUE = -40.0


def daily_wave(hour):
    return math.sin((hour - 9) / HOURS_IN_DAY * 2 * math.pi)


def next_average(kind, hour, previous, rng):
    wave = daily_wave(hour)
    if kind == "temperature":
        return 22 + 5 * wave + rng.gauss(0, 0.4)
    if kind == "humidity":
        return 68 - 10 * wave + rng.gauss(0, 1.2)
    if kind == "light":
        return max(0, 12000 * wave) + rng.uniform(0, 300)
    if previous is None or previous < WATERING_THRESHOLD:
        return WATERING_LEVEL + rng.gauss(0, 1)
    return previous - DRYING_PER_HOUR * (1.3 + 0.7 * wave) + rng.gauss(0, 0.15)


def build_summaries(sensor, start, rng):
    summaries = []
    average = None
    for step in range(DAYS * HOURS_IN_DAY):
        period_start = start + timedelta(hours=step)
        average = next_average(sensor.kind, period_start.hour, average, rng)
        if sensor.kind == FAULT_KIND and FAULT_START_HOUR <= step < FAULT_START_HOUR + FAULT_HOURS:
            average = FAULT_VALUE
        spread = abs(rng.gauss(0, 0.5)) + 0.2
        summaries.append(
            {
                "sensor_code": sensor.code,
                "zone_code": sensor.zone.code,
                "kind": sensor.kind,
                "period_start": period_start,
                "avg": round(average, 2),
                "min": round(average - spread, 2),
                "max": round(average + spread, 2),
                "count": READINGS_PER_HOUR,
            }
        )
    return summaries


class Command(BaseCommand):
    def handle(self, *args, **options):
        rng = random.Random(SEED)
        end = timezone.now().replace(minute=0, second=0, microsecond=0)
        start = end - timedelta(days=DAYS)
        mongo.delete_summaries_before(end)
        for sensor in Sensor.objects.select_related("zone"):
            inserted = mongo.add_summaries(build_summaries(sensor, start, rng))
            self.stdout.write(f"{sensor.code}: {inserted}")
