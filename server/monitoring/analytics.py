from datetime import timedelta
from io import BytesIO

import numpy as np
import pandas as pd
from django.utils import timezone
from matplotlib.figure import Figure
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression

from monitoring import mongo

SEED = 42
HISTORY_DAYS = 14
ANOMALY_SHARE = 0.02
Z_LIMIT = 5
MAD_TO_STD = 1.4826
MIN_ROWS = 24
WATERING_JUMP = 10
MIN_SEGMENT_ROWS = 3
SECONDS_IN_HOUR = 3600
VALUE_COLUMNS = ["avg", "min", "max", "count"]


def load_frame(sensor_code):
    end = timezone.now()
    summaries = mongo.find_summaries(sensor_code, end - timedelta(days=HISTORY_DAYS), end)
    if not summaries:
        return pd.DataFrame(columns=VALUE_COLUMNS)
    frame = pd.DataFrame(summaries).set_index("period_start")[VALUE_COLUMNS]
    frame.index = frame.index.tz_convert(timezone.get_current_timezone())
    return frame


def describe_sensor(frame):
    values = frame["avg"].to_numpy()
    return {
        "count": int(values.size),
        "mean": round(float(np.mean(values)), 2),
        "std": round(float(np.std(values)), 2),
        "min": round(float(frame["min"].min()), 2),
        "median": round(float(np.median(values)), 2),
        "max": round(float(frame["max"].max()), 2),
    }


def find_anomalies(frame):
    residual = frame["avg"] - frame["avg"].groupby(frame.index.hour).transform("median")
    model = IsolationForest(contamination=ANOMALY_SHARE, random_state=SEED)
    labels = model.fit_predict(residual.to_frame())
    deviation = np.abs(residual - residual.median())
    scale = MAD_TO_STD * np.median(deviation)
    return frame[(labels == -1) & (deviation > Z_LIMIT * scale)]


def last_drying_segment(frame):
    jumps = frame.index[frame["avg"].diff() > WATERING_JUMP]
    if len(jumps) == 0:
        return frame
    return frame.loc[jumps[-1] :]


def forecast_watering(frame, threshold):
    segment = last_drying_segment(frame)
    if len(segment) < MIN_SEGMENT_ROWS:
        return None
    hours = (segment.index - segment.index[0]).total_seconds().to_numpy() / SECONDS_IN_HOUR
    model = LinearRegression().fit(hours.reshape(-1, 1), segment["avg"].to_numpy())
    slope = float(model.coef_[0])
    if slope >= 0:
        return None
    hours_to_threshold = (threshold - float(model.intercept_)) / slope
    moment = segment.index[0] + pd.Timedelta(hours=hours_to_threshold)
    last_measurement = segment.index[-1]
    return {
        "drying_rate": round(-slope, 2),
        "moment": max(moment, last_measurement),
        "overdue": moment <= last_measurement,
    }


def analyze_sensor(sensor):
    frame = load_frame(sensor.code)
    if len(frame) < MIN_ROWS:
        return {"sensor": sensor, "stats": None}
    result = {"sensor": sensor, "stats": describe_sensor(frame), "anomalies": find_anomalies(frame)}
    if sensor.kind == "soil_moisture":
        result["forecast"] = forecast_watering(frame, sensor.min_value)
    return result


def build_chart(sensor):
    frame = load_frame(sensor.code)
    figure = Figure(figsize=(9, 3.2))
    axes = figure.subplots()
    axes.set_title(f"{sensor.name} ({sensor.code})")
    axes.axhspan(sensor.min_value, sensor.max_value, color="green", alpha=0.08)
    if len(frame) >= MIN_ROWS:
        anomalies = find_anomalies(frame)
        axes.plot(frame.index, frame["avg"], linewidth=1)
        axes.scatter(anomalies.index, anomalies["avg"], color="red", zorder=3)
    axes.grid(alpha=0.3)
    figure.autofmt_xdate()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
    return buffer.getvalue()
