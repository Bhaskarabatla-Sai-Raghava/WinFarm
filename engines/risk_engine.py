
from datetime import datetime


# --------------------------------------------------
# PROTOTYPE SETTINGS
# These are screening assumptions, NOT validated
# crop-specific or official IMD warning thresholds.
# --------------------------------------------------

FROST_TEMP_SCREEN_C = 4.0
FROST_MAX_CLOUD_PERCENT = 30
FROST_MAX_WIND_KMH = 10
FROST_MAX_DEWPOINT_SPREAD_C = 3.0

COLD_CONDITION_SCREEN_C = 10.0

FOG_VISIBILITY_M = 1000
DENSE_FOG_VISIBILITY_M = 200
VERY_DENSE_FOG_VISIBILITY_M = 50


def valid_number(value):
    """Check whether a value can be used as a number."""
    if value is None:
        return False

    return isinstance(value, (int, float))


def get_overnight_records(records):
    """Return nighttime and early-morning forecast records."""

    overnight = []

    for record in records:
        try:
            hour = datetime.fromisoformat(
                record["time"]
            ).hour

            if hour >= 18 or hour <= 7:
                overnight.append(record)

        except (ValueError, KeyError, TypeError):
            continue

    return overnight


# --------------------------------------------------
# 1. FROST-CONDUCIVE CONDITIONS SCREEN
# --------------------------------------------------

def detect_frost_screen(records):

    overnight = get_overnight_records(records)

    candidates = []

    for record in overnight:

        temp = record.get("temperature_2m")
        dew = record.get("dew_point_2m")
        cloud = record.get("cloud_cover")
        wind = record.get("wind_speed_10m")

        if not all(
            valid_number(value)
            for value in [temp, dew, cloud, wind]
        ):
            continue

        dewpoint_spread = temp - dew

        # Preliminary screening combination.
        if (
            temp <= FROST_TEMP_SCREEN_C
            and cloud <= FROST_MAX_CLOUD_PERCENT
            and wind <= FROST_MAX_WIND_KMH
            and dewpoint_spread <= FROST_MAX_DEWPOINT_SPREAD_C
        ):
            candidates.append({
                "time": record["time"],
                "temperature": temp,
                "dewpoint": dew,
                "cloud_cover": cloud,
                "wind_speed": wind
            })

    if candidates:

        return {
            "status": "WATCH",
            "message": (
                "Forecast shows cold, relatively clear "
                "and light-wind nighttime conditions "
                "that may favour ground-frost formation. "
                "This does not confirm frost."
            ),
            "hours": candidates
        }

    return {
        "status": "NO_SIGNAL",
        "message": (
            "The configured frost-screening combination "
            "was not found in the available overnight data. "
            "This does not rule out frost."
        ),
        "hours": []
    }


# --------------------------------------------------
# 2. COLD-WEATHER SCREEN
# --------------------------------------------------

def detect_cold_screen(records):

    valid_records = [
        record for record in records
        if valid_number(record.get("temperature_2m"))
    ]

    if not valid_records:

        return {
            "status": "INSUFFICIENT_DATA",
            "message": "Temperature data unavailable.",
            "minimum_temperature": None
        }

    coldest = min(
        valid_records,
        key=lambda item: item["temperature_2m"]
    )

    minimum = coldest["temperature_2m"]

    if minimum <= 4:

        status = "VERY_COLD_SCREEN"
        message = (
            "Very low forecast air temperature detected. "
            "Check the official IMD warning for your region. "
            "This is not an official cold-wave declaration."
        )

    elif minimum <= COLD_CONDITION_SCREEN_C:

        status = "COLD_WATCH"
        message = (
            "Cold-weather conditions indicated by the "
            "forecast. Check the local IMD warning."
        )

    else:

        status = "NO_SIGNAL"
        message = (
            "The configured cold-weather screening "
            "threshold was not crossed."
        )

    return {
        "status": status,
        "message": message,
        "minimum_temperature": minimum,
        "time": coldest["time"]
    }


# --------------------------------------------------
# 3. FOG / REDUCED-VISIBILITY SCREEN
# --------------------------------------------------

def detect_fog_screen(records):

    candidates = []

    for record in records:

        visibility = record.get("visibility")

        if not valid_number(visibility):
            continue

        if visibility < FOG_VISIBILITY_M:

            if visibility < VERY_DENSE_FOG_VISIBILITY_M:
                category = "VERY_DENSE_VISIBILITY_RANGE"

            elif visibility < DENSE_FOG_VISIBILITY_M:
                category = "DENSE_VISIBILITY_RANGE"

            else:
                category = "REDUCED_VISIBILITY"

            candidates.append({
                "time": record["time"],
                "visibility_m": visibility,
                "category": category
            })

    if candidates:

        return {
            "status": "WATCH",
            "message": (
                "Forecast indicates reduced visibility "
                "during some hours. Possible fog conditions "
                "should be checked against local observations "
                "and official IMD warnings."
            ),
            "hours": candidates
        }

    return {
        "status": "NO_SIGNAL",
        "message": (
            "No forecast visibility below 1000 metres "
            "was detected."
        ),
        "hours": []
    }


# --------------------------------------------------
# MAIN RISK ENGINE
# --------------------------------------------------

def analyze_weather(records):

    if not records:
        raise ValueError("No weather records provided.")

    return {
        "frost": detect_frost_screen(records),
        "cold": detect_cold_screen(records),
        "fog": detect_fog_screen(records)
    }
