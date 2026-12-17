
import requests

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "cloud_cover",
    "visibility",
    "wind_speed_10m",
    "precipitation_probability"
]


def get_72_hour_forecast(latitude, longitude, timezone="auto"):

    parameters = {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "hourly": ",".join(HOURLY_VARIABLES),
        "forecast_hours": 72,
        "timezone": timezone or "auto",
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm"
    }

    try:
        response = requests.get(
            WEATHER_URL,
            params=parameters,
            timeout=20
        )

        response.raise_for_status()
        data = response.json()

    except requests.Timeout as error:
        raise RuntimeError(
            "Weather API request timed out."
        ) from error

    except requests.RequestException as error:
        raise RuntimeError(
            f"Unable to retrieve weather: {error}"
        ) from error

    if data.get("error"):
        raise RuntimeError(
            data.get("reason", "Weather API returned an error.")
        )

    hourly = data.get("hourly", {})
    times = hourly.get("time", [])

    if not times:
        raise RuntimeError(
            "No hourly forecast data was returned."
        )

    # Convert the API's parallel arrays into individual records.
    records = []

    for index, timestamp in enumerate(times):

        record = {"time": timestamp}

        for variable in HOURLY_VARIABLES:

            values = hourly.get(variable, [])

            if index < len(values):
                record[variable] = values[index]
            else:
                record[variable] = None

        records.append(record)

    return {
        "hourly": records,
        "timezone": data.get("timezone"),
        "latitude": data.get("latitude"),
        "longitude": data.get("longitude"),
        "elevation": data.get("elevation"),
        "units": data.get("hourly_units", {})
    }
