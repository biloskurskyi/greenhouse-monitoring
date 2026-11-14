from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from edge_admin import realtime
from edge_admin.models import Reading, Sensor

READINGS_COUNT = 12


class EdgeAdminTests(TestCase):
    def setUp(self):
        self.sensor_params = {
            "code": "t-temp-1",
            "name": "Температура",
            "kind": "temperature",
            "gpio_pin": 4,
            "poll_interval": 5,
            "min_value": 18,
            "max_value": 28,
            "enabled": "on",
        }

    def create_sensor(self):
        return Sensor.objects.create(**(self.sensor_params | {"enabled": True}))

    def test_pages_load(self):
        pages = {
            "sensor_list": "sensor_list.html",
            "create_sensor": "sensor_form.html",
            "reading_list": "reading_list.html",
            "current_state": "current_state.html",
        }
        for name, template in pages.items():
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, template)

    def test_gpio_pin_out_of_range_fails(self):
        params = self.sensor_params | {"gpio_pin": 40}
        response = self.client.post(reverse("create_sensor"), params)
        self.assertFormError(
            response.context["form"], "gpio_pin", "Переконайтеся, що це значення менше чи дорівнює 27."
        )
        self.assertEqual(Sensor.objects.count(), 0)

    def test_sensor_created(self):
        response = self.client.post(reverse("create_sensor"), self.sensor_params)
        self.assertRedirects(response, reverse("sensor_list"))
        sensor = Sensor.objects.get(code="t-temp-1")
        self.assertEqual(sensor.gpio_pin, 4)
        self.assertTrue(sensor.enabled)

    def test_toggle_disables_sensor(self):
        sensor = self.create_sensor()
        response = self.client.post(reverse("toggle_sensor", args=[sensor.pk]))
        self.assertRedirects(response, reverse("sensor_list"))
        sensor.refresh_from_db()
        self.assertFalse(sensor.enabled)

    def test_state_reports_overheating(self):
        sensor = self.create_sensor()
        now = timezone.now()
        for step in range(READINGS_COUNT):
            measured_at = now - timedelta(seconds=5 * (READINGS_COUNT - 1 - step))
            Reading.objects.create(sensor=sensor, value=27 + 0.5 * step, measured_at=measured_at)
        state = realtime.describe_state(sensor, now)
        self.assertEqual(state["current"], 32.5)
        self.assertEqual(state["status"], "вище норми")
        self.assertEqual(state["trend"], "росте")
