
import requests

GEOCODING_URL = (
    "https://geocoding-api.open-meteo.com/v1/search"
)


def search_locations(location_name):

    if not location_name or len(location_name.strip()) < 2:
        return []

    parameters = {
        "name": location_name.strip(),
        "count": 5,
        "language": "en",
        "countryCode": "IN"
    }

    try:
        response = requests.get(
            GEOCODING_URL,
            params=parameters,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        if data.get("error"):
            raise RuntimeError(
                data.get("reason", "Geocoding API error")
            )

        return data.get("results", [])

    except requests.RequestException as error:
        raise RuntimeError(
            f"Location service unavailable: {error}"
        ) from error
