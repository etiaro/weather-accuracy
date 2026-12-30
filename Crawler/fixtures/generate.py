"""Generate deterministic weather-series v1.2 fixtures using only the standard library."""
import argparse
import json
import math
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

STATIONS = [
    ("EPWA", "Warsaw Chopin Airport", 52.1657, 20.9671, 110),
    ("EGLL", "London Heathrow", 51.47, -0.4543, 25),
    ("EDDB", "Berlin Brandenburg", 52.3667, 13.5033, 48),
]
VERSION = "1.2"


def utc(t):
    return t.isoformat().replace("+00:00", "Z")


def record(station, valid, mode, kind, provider, model, temperature, rain, lead=0):
    code, name, lat, lon, elevation = station
    forecast = kind == "forecast"
    issued = valid - timedelta(minutes=lead)
    fetched = issued + timedelta(minutes=5)
    if mode == "historical":
        fetched = datetime(2026, 12, 1, tzinfo=timezone.utc)
    wind = 2 + valid.hour % 5
    condition = "partly_cloudy"
    if rain:
        condition = "snow" if temperature <= 0 else "rain"
    return {
        "record_type": kind,
        "acquisition_mode": mode,
        "source": {"provider": provider, "model_or_network": model,
                   "station_id": code, "station_name": name},
        "location": {"lat": lat, "lon": lon, "elevation_m": elevation},
        "timestamps": {"issued_at": utc(issued), "valid_at": utc(valid),
                       "fetched_at": utc(fetched)},
        "metrics": {
            "temperature_c": temperature,
            "feels_like_c": temperature - 2,
            "dew_point_c": temperature - (1 if rain else 5),
            "humidity_pct": 93 if rain else 70,
            "pressure_msl_hpa": 1008 if rain else 1018,
            "pressure_surface_hpa": (1008 if rain else 1018) - round(elevation / 8),
            "wind": {"speed_ms": wind, "gust_ms": wind + 3,
                     "direction_deg": valid.hour * 15},
            "precipitation": {"rate_mm_h": rain, "accumulation_1h_mm": rain,
                              "probability_pct": (80 if rain else 10) if forecast else None},
            "sky": {"cloud_cover_pct": 95 if rain else 35,
                    "visibility_m": 5000 if rain else 10000, "condition_code": condition},
            "air_quality": {"pm2_5_ug_m3": None, "pm10_ug_m3": None},
        },
        "raw_payload_ref": None,
    }


def add_extended_fields(item):
    """Enrich a fresh basic record after missing measurements have been applied."""
    metrics = item["metrics"]
    temp = metrics["temperature_c"]
    precipitation = metrics["precipitation"]
    amount = precipitation["accumulation_1h_mm"]
    snow = temp <= 0 and amount > 0
    precipitation.update({
        "type": "snow" if snow else "rain" if amount else "none",
        "period_s": 3600,
        "rain_mm": 0 if snow else amount,
        "snowfall_cm": amount if snow else 0,
    })
    metrics["wind"]["variable_direction"] = False
    metrics["sky"]["cloud_cover_low_pct"] = 75 if amount else 15
    metrics["ground_temperature_c"] = temp - 1
    metrics["air_quality"]["no2_ug_m3"] = 18
    item["location"]["station_type"] = "airport"
    item["measurement"] = {"temperature_height_m": 2, "wind_height_m": 10}
    missing = {}
    if metrics["humidity_pct"] is None:
        missing["metrics.humidity_pct"] = "sensor_offline"
    if metrics["dew_point_c"] is None:
        missing["metrics.dew_point_c"] = "missing"
    if metrics["wind"]["gust_ms"] is None:
        missing["metrics.wind.gust_ms"] = "unsupported"
    if metrics["sky"]["visibility_m"] is None:
        missing["metrics.sky.visibility_m"] = "unsupported"
    item["quality"] = {"status": "valid", "flags": [], "missing_fields": missing,
                       "derived_fields": ["metrics.feels_like_c"]}
    if item["record_type"] != "forecast":
        return

    item["source"]["model_version"] = "1.0"
    item["timestamps"]["model_run_at"] = item["timestamps"]["issued_at"]
    item["measurement"].update({"precipitation_probability_period_s": 3600,
                                "precipitation_threshold_mm": 0.1})
    item["forecast"] = {"forecast_type": "ensemble_mean", "model_resolution_km": 10}
    item["uncertainty"] = {
        "temperature_c": {"p10": temp - 2, "p50": temp, "p90": temp + 2, "std_dev": 1.5},
        "precipitation_exceedance": [
            {"threshold_mm": threshold, "period_s": 3600,
             "probability_pct": precipitation["probability_pct"] * fraction}
            for threshold, fraction in [(1, 0.75), (5, 0.25)]
        ],
    }


def series(full, missing_data=True, extended=False):
    for item in basic_series(full, missing_data):
        if extended:
            add_extended_fields(item)
        yield item


def basic_series(full, missing_data):
    seasons = [(1, 0), (4, 10), (7, 22), (10, 9)]
    days = [(15, "historical"), (16, "live")]
    stations = STATIONS
    horizons = [(360, 1), (1440, 2), (4320, 3)]
    if not full:
        seasons, days, stations, horizons = seasons[:1], days[:1], stations[:1], horizons[:1]
    for month, base in seasons:
        for day, mode in days:
            for i, station in enumerate(stations):
                for hour in range(24 if full else 4):
                    valid = datetime(2026, month, day, hour, tzinfo=timezone.utc)
                    temp = base + 2 * i + round(5 * math.cos((hour - 15) * math.pi / 12))
                    rain = 1 if hour % 6 in (2, 3) else 0
                    args = station, valid, mode
                    # Repeat the same UTC gaps so the small fixture stays a subset.
                    if not missing_data or hour != 3:
                        actual = record(*args, "observation_actual", "mock-stations", "sensor", temp, rain)
                        if missing_data and hour in (1, 2):
                            actual["metrics"]["humidity_pct"] = None
                        yield actual
                    yield record(*args, "observation_interpolated", "mock-grid", "grid", temp + 3, rain)
                    # Swap error patterns to vary rankings by station and season.
                    north, west = (-1, 0, 1, 0), (2, 2, 0, 0)
                    if (i + month) % 2 == 0:
                        north, west = west, north
                    for lead, scale in horizons:
                        for provider, model, errors in [
                            ("mock-north", "N1", north),
                            ("mock-west", "W1", west),
                        ]:
                            if missing_data and provider == "mock-west" and hour == 1:
                                continue
                            error = scale * errors[(hour + i) % 4]
                            prediction = record(*args, "forecast", provider, model,
                                                temp + error, max(0, rain + error), lead)
                            prediction["metrics"]["wind"]["speed_ms"] += error / 2
                            if missing_data:
                                metrics = prediction["metrics"]
                                if provider == "mock-north":
                                    metrics["wind"]["gust_ms"] = None
                                    if hour == 2:
                                        metrics["dew_point_c"] = None
                                elif provider == "mock-west":
                                    metrics["sky"]["visibility_m"] = None
                            yield prediction


# The mock provider accepts ordered variable groups and uses SI-style weather units.
MOCK_VARIABLES = [
    ("temperature_c", "°C"), ("feels_like_c", "°C"), ("dew_point_c", "°C"),
    ("humidity_pct", "%"), ("pressure_msl_hpa", "hPa"), ("pressure_surface_hpa", "hPa"),
    ("wind", None), ("precipitation", None), ("sky", None), ("air_quality", None),
    ("ground_temperature_c", "°C"),
]


def json_bytes(data):
    return (json.dumps(data, indent=2, allow_nan=False) + "\n").encode("utf-8")


def write_archive(root, records, extended):
    """Simulate one response per provider, station, UTC day and fetch time."""
    root.mkdir(parents=True, exist_ok=True)

    batches = {}
    for item in records:
        source, times = item["source"], item["timestamps"]
        key = (source["provider"], source["station_id"], item["acquisition_mode"],
               times["valid_at"][:10], times["fetched_at"])
        batches.setdefault(key, []).append(item)

    profile = "extended" if extended else "basic"
    for index, (key, batch) in enumerate(batches.items(), 1):
        provider, station, mode, _, fetched = key
        timestamp = datetime.strptime(fetched, "%Y-%m-%dT%H:%M:%SZ")
        fetch_id = f"{timestamp:%Y%m%dT%H%M%SZ}-{index:04d}"
        ref = f"raw/{provider}/{fetch_id}.json"
        path = root / ref
        path.parent.mkdir(parents=True, exist_ok=True)
        location = batch[0]["location"]
        valid = [item["timestamps"]["valid_at"] for item in batch]
        # Capture the same complete mock response for both converter profiles.
        rows = []
        for item in batch:
            item["raw_payload_ref"] = ref
            row = deepcopy(item)
            add_extended_fields(row)
            del row["raw_payload_ref"], row["acquisition_mode"], row["timestamps"]["fetched_at"]
            del row["source"]["provider"]
            rows.append(row)
            if extended:
                add_extended_fields(item)
        body = json_bytes({"rows": rows})
        fetch = {
            "fetch_id": fetch_id, "endpoint": f"https://{provider}.invalid/weather",
            "crawler_version": "mock-1", "http_status": 200, "response_time_ms": 125,
            "content_type": "application/json", "response_size_bytes": len(body), "retry_count": 0,
        }
        meta = {
            "schema_version": VERSION, "provider": provider, "acquisition_mode": mode,
            "fetched_at": fetched, "raw_payload_ref": ref, "fetch": fetch,
            "request": {
                "method": "GET", "parameters": {"model": batch[0]["source"]["model_or_network"]},
                "locations": [{"station_id": station, "lat": location["lat"], "lon": location["lon"]}],
                "start_at": min(valid), "end_at": max(valid),
                "variables": [{"name": name, "unit": unit} for name, unit in MOCK_VARIABLES],
            },
        }
        path.write_bytes(body)
        temporary = path.with_suffix(".meta.tmp")
        temporary.write_bytes(json_bytes(meta))
        temporary.replace(path.with_suffix(".meta.json"))
        output = root / "normalized" / profile / provider / path.name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(json_bytes({
            "schema_version": VERSION, "fetch": {**fetch, "parser_version": "mock-1"},
            "weather-data": batch,
        }))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Generate all stations and seasons")
    parser.add_argument("--extended", action="store_true",
                        help="Include extended measurements and research fields alongside basic data")
    parser.add_argument("--no-missing-data", action="store_false", dest="missing_data",
                        help="Disable simulated gaps and missing metrics (complete coverage)")
    parser.add_argument("--with-meta", action="store_true",
                        help="Write raw responses, metadata and normalized batches to an empty directory")
    parser.add_argument("output", type=Path, help="Series file or archive directory with --with-meta")
    options = parser.parse_args()
    if options.with_meta:
        if options.output.exists() and (not options.output.is_dir() or any(options.output.iterdir())):
            parser.error("--with-meta requires a new or empty output directory")
        write_archive(options.output, basic_series(options.full, options.missing_data), options.extended)
    else:
        records = series(options.full, options.missing_data, options.extended)
        options.output.write_bytes(json_bytes({"schema_version": VERSION, "weather-data": list(records)}))
