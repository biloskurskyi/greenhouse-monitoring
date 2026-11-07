import math
import random
import time

from django.core.management.base import BaseCommand
from django.utils import timezone

from edge_admin.models import Reading, Sensor

SEED = 42
TICK_SECONDS = 1
SECONDS_IN_DAY = 86400
WAVE_PEAK_SECONDS = 15 * 3600
SOIL_DRYING_PER_TICK = 0.02
SOIL_WATERING_THRESHOLD = 45
SOIL_WATERING_LEVEL = 72


def daily_wave(moment):
    seconds = moment.hour * 3600 + moment.minute * 60 + moment.second
    return math.cos((seconds - WAVE_PEAK_SECONDS) / SECONDS_IN_DAY * 2 * math.pi)


def read_temperature(moment, rng):
    return 22 + 5 * daily_wave(moment) + rng.gauss(0, 0.3)


def read_humidity(moment, rng):
    return 68 - 10 * daily_wave(moment) + rng.gauss(0, 1)


def read_light(moment, rng):
    return max(0, 12000 * daily_wave(moment)) + rng.uniform(0, 200)


def read_soil_moisture(previous, rng):
    if previous is None or previous < SOIL_WATERING_THRESHOLD:
        return SOIL_WATERING_LEVEL + rng.gauss(0, 0.5)
    return previous - SOIL_DRYING_PER_TICK + rng.gauss(0, 0.05)


def read_sensor(sensor, moment, rng):
    if sensor.kind == "temperature":
        return read_temperature(moment, rng)
    if sensor.kind == "humidity":
        return read_humidity(moment, rng)
    if sensor.kind == "light":
        return read_light(moment, rng)
    last = sensor.readings.first()
    return read_soil_moisture(last.value if last else None, rng)


def is_due(sensor, moment):
    last = sensor.readings.first()
    return last is None or (moment - last.measured_at).total_seconds() >= sensor.poll_interval


class Command(BaseCommand):
    def handle(self, *args, **options):
        rng = random.Random(SEED)
        while True:
            moment = timezone.localtime()
            for sensor in Sensor.objects.filter(enabled=True):
                if is_due(sensor, moment):
                    value = round(read_sensor(sensor, moment, rng), 2)
                    Reading.objects.create(sensor=sensor, value=value, measured_at=moment)
            time.sleep(TICK_SECONDS)
