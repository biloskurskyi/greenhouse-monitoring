from django.db import models


class Zone(models.Model):
    code = models.SlugField("код", max_length=30, unique=True)
    name = models.CharField("назва", max_length=100)
    crop = models.CharField("культура", max_length=100)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.name


class Sensor(models.Model):
    KIND_CHOICES = [
        ("temperature", "Температура повітря, °C"),
        ("humidity", "Вологість повітря, %"),
        ("soil_moisture", "Вологість ґрунту, %"),
        ("light", "Освітленість, лк"),
    ]

    zone = models.ForeignKey(Zone, verbose_name="зона", on_delete=models.CASCADE, related_name="sensors")
    code = models.SlugField("код", max_length=30, unique=True)
    name = models.CharField("назва", max_length=100)
    kind = models.CharField("тип", max_length=20, choices=KIND_CHOICES)
    min_value = models.FloatField("нижня межа норми")
    max_value = models.FloatField("верхня межа норми")

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.name
