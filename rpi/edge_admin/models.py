from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

GPIO_PIN_MIN = 2
GPIO_PIN_MAX = 27
POLL_INTERVAL_MIN = 1
POLL_INTERVAL_MAX = 3600


class Sensor(models.Model):
    KIND_CHOICES = [
        ("temperature", "Температура повітря, °C"),
        ("humidity", "Вологість повітря, %"),
        ("soil_moisture", "Вологість ґрунту, %"),
        ("light", "Освітленість, лк"),
    ]

    code = models.SlugField("код", max_length=30, unique=True)
    name = models.CharField("назва", max_length=100)
    kind = models.CharField("тип", max_length=20, choices=KIND_CHOICES)
    gpio_pin = models.PositiveSmallIntegerField(
        "GPIO-пін",
        unique=True,
        validators=[MinValueValidator(GPIO_PIN_MIN), MaxValueValidator(GPIO_PIN_MAX)],
    )
    poll_interval = models.PositiveIntegerField(
        "інтервал опитування, с",
        default=5,
        validators=[MinValueValidator(POLL_INTERVAL_MIN), MaxValueValidator(POLL_INTERVAL_MAX)],
    )
    min_value = models.FloatField("нижня межа норми", default=0)
    max_value = models.FloatField("верхня межа норми", default=100)
    enabled = models.BooleanField("увімкнено", default=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.name


class Reading(models.Model):
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name="readings")
    value = models.FloatField()
    measured_at = models.DateTimeField(db_index=True)
    published = models.BooleanField(default=False, db_index=True)

    class Meta:
        ordering = ["-measured_at"]
