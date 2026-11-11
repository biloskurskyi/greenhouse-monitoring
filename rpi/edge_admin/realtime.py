from datetime import timedelta

import numpy as np
import pandas as pd
from django.utils import timezone

WINDOW_MINUTES = 10
ROLLING_WINDOW = "1min"
TREND_EPSILON = 0.2
STALE_INTERVALS = 3
MIN_TREND_ROWS = 3
SECONDS_IN_MINUTE = 60


def load_recent(sensor, now):
    rows = sensor.readings.filter(measured_at__gte=now - timedelta(minutes=WINDOW_MINUTES))
    frame = pd.DataFrame(list(rows.values("measured_at", "value")), columns=["measured_at", "value"])
    return frame.set_index("measured_at").sort_index()


def slope_per_minute(frame):
    if len(frame) < MIN_TREND_ROWS:
        return 0.0
    minutes = (frame.index - frame.index[0]).total_seconds().to_numpy() / SECONDS_IN_MINUTE
    return float(np.polyfit(minutes, frame["value"].to_numpy(), 1)[0])


def name_trend(slope):
    if slope > TREND_EPSILON:
        return "росте"
    if slope < -TREND_EPSILON:
        return "падає"
    return "стабільно"


def name_status(sensor, value):
    if value < sensor.min_value:
        return "нижче норми"
    if value > sensor.max_value:
        return "вище норми"
    return "норма"


def describe_state(sensor, now):
    frame = load_recent(sensor, now)
    if frame.empty:
        return {"sensor": sensor, "status": "немає даних"}
    age = (now - frame.index[-1]).total_seconds()
    if age > STALE_INTERVALS * sensor.poll_interval:
        return {"sensor": sensor, "status": "немає даних", "updated_at": frame.index[-1]}
    current = float(frame["value"].iloc[-1])
    slope = slope_per_minute(frame)
    return {
        "sensor": sensor,
        "status": name_status(sensor, current),
        "updated_at": frame.index[-1],
        "current": current,
        "rolling_mean": round(float(frame["value"].rolling(ROLLING_WINDOW).mean().iloc[-1]), 2),
        "minimum": float(frame["value"].min()),
        "maximum": float(frame["value"].max()),
        "slope": round(slope, 2) + 0.0,
        "trend": name_trend(slope),
        "count": len(frame),
    }


def describe_node(sensors):
    now = timezone.now()
    return [describe_state(sensor, now) for sensor in sensors]
