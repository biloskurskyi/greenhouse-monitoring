import json
import time

import paho.mqtt.client as mqtt
from django.conf import settings
from django.core.management.base import BaseCommand

from edge_admin.models import Reading

QOS = 1
BATCH_SIZE = 200
PUBLISH_TIMEOUT_SECONDS = 5
IDLE_SECONDS = 1


def build_message(reading):
    topic = f"{settings.MQTT_TOPIC_ROOT}/{settings.ZONE_CODE}/{reading.sensor.code}"
    payload = {
        "sensor": reading.sensor.code,
        "zone": settings.ZONE_CODE,
        "kind": reading.sensor.kind,
        "value": reading.value,
        "measured_at": reading.measured_at.isoformat(),
    }
    return topic, json.dumps(payload)


def publish_pending(client):
    if not client.is_connected():
        return
    pending = Reading.objects.filter(published=False).select_related("sensor").order_by("id")[:BATCH_SIZE]
    for reading in pending:
        topic, payload = build_message(reading)
        info = client.publish(topic, payload, qos=QOS)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            return
        info.wait_for_publish(PUBLISH_TIMEOUT_SECONDS)
        if not info.is_published():
            return
        reading.published = True
        reading.save(update_fields=["published"])


class Command(BaseCommand):
    def handle(self, *args, **options):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"rpi-{settings.ZONE_CODE}")
        client.connect_async(settings.MQTT_HOST, settings.MQTT_PORT)
        client.loop_start()
        while True:
            publish_pending(client)
            time.sleep(IDLE_SECONDS)
