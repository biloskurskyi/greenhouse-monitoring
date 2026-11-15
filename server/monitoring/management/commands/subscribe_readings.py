import json
from datetime import datetime

import paho.mqtt.client as mqtt
from django.conf import settings
from django.core.management.base import BaseCommand

from monitoring import mongo

CLIENT_ID = "greenhouse-server"
QOS = 1


def on_connect(client, userdata, flags, reason_code, properties):
    client.subscribe(f"{settings.MQTT_TOPIC_ROOT}/#", qos=QOS)


def on_message(client, userdata, message):
    reading = json.loads(message.payload)
    reading["measured_at"] = datetime.fromisoformat(reading["measured_at"])
    mongo.add_reading_to_summary(reading)


class Command(BaseCommand):
    def handle(self, *args, **options):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID, clean_session=False)
        client.on_connect = on_connect
        client.on_message = on_message
        client.connect(settings.MQTT_HOST, settings.MQTT_PORT)
        client.loop_forever()
