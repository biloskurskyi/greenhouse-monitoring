import pandas as pd
from django.test import TestCase
from django.urls import reverse

from monitoring import analytics
from monitoring.models import Sensor, Zone

DRYING_HOURS = 20
OVERDUE_HOURS = 40
START_MOISTURE = 70.0
THRESHOLD = 40.0


class MonitoringTests(TestCase):
    def setUp(self):
        self.zone = Zone.objects.create(code="zone-t", name="Тестова зона", crop="Томати")
        self.sensor_params = {
            "zone": self.zone.pk,
            "code": "t-soil-1",
            "name": "Вологість ґрунту",
            "kind": "soil_moisture",
            "min_value": 40,
            "max_value": 75,
        }

    def test_pages_load(self):
        for name in ["zone_list", "create_zone", "create_sensor"]:
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertTemplateUsed(response, f"{name}.html")

    def test_sensor_with_wrong_norm_fails(self):
        params = self.sensor_params | {"min_value": 80, "max_value": 75}
        response = self.client.post(reverse("create_sensor"), params)
        self.assertFormError(response.context["form"], None, "Нижня межа норми має бути меншою за верхню.")
        self.assertEqual(Sensor.objects.count(), 0)

    def test_sensor_created(self):
        response = self.client.post(reverse("create_sensor"), self.sensor_params)
        self.assertRedirects(response, reverse("zone_list"))
        sensor = Sensor.objects.get(code="t-soil-1")
        self.assertEqual(sensor.zone, self.zone)
        self.assertContains(self.client.get(reverse("zone_list")), "t-soil-1")

    def test_watering_forecast_follows_drying_line(self):
        index = pd.date_range("2026-11-01", periods=DRYING_HOURS, freq="h", tz="Europe/Kyiv")
        frame = pd.DataFrame({"avg": [START_MOISTURE - hour for hour in range(DRYING_HOURS)]}, index=index)
        forecast = analytics.forecast_watering(frame, THRESHOLD)
        self.assertAlmostEqual(forecast["drying_rate"], 1.0)
        expected = index[0] + pd.Timedelta(hours=START_MOISTURE - THRESHOLD)
        self.assertLess(abs(forecast["moment"] - expected), pd.Timedelta(minutes=1))

    def test_watering_forecast_is_not_in_the_past(self):
        index = pd.date_range("2026-11-01", periods=OVERDUE_HOURS, freq="h", tz="Europe/Kyiv")
        frame = pd.DataFrame({"avg": [START_MOISTURE - hour for hour in range(OVERDUE_HOURS)]}, index=index)
        forecast = analytics.forecast_watering(frame, THRESHOLD)
        self.assertGreaterEqual(forecast["moment"], index[-1])
