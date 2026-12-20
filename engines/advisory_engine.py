
import json
from pathlib import Path


ADVISORY_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "crop_advisories.json"
)



import json
import os
import boto3

from pathlib import Path
from botocore.exceptions import ClientError


ADVISORY_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "crop_advisories.json"
)


def load_advisories():

    bucket = os.getenv("WINFARM_ADVISORY_BUCKET")

    # Use S3 when the application is running on EC2.
    if bucket:

        key = os.getenv(
            "WINFARM_ADVISORY_KEY",
            "advisories/crop_advisories.json"
        )

        region = os.getenv("AWS_REGION", "ap-south-1")

        try:
            s3 = boto3.client(
                "s3",
                region_name=region
            )

            response = s3.get_object(
                Bucket=bucket,
                Key=key
            )

            content = response["Body"].read().decode("utf-8")

            return json.loads(content)

        except (ClientError, json.JSONDecodeError) as error:
            raise RuntimeError(
                f"Unable to retrieve advisory data from S3: {error}"
            ) from error

    # Local development fallback.
    try:
        with open(
            ADVISORY_FILE,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except (OSError, json.JSONDecodeError) as error:

        raise RuntimeError(
            f"Unable to load local advisory data: {error}"
        ) from error



def generate_advisories(crop, risks):

    database = load_advisories()

    crop_database = database.get(
        "crop_guidance", {}
    ).get(crop, {})

    hazard_mapping = {
        "frost": "Frost",
        "cold": "Cold",
        "fog": "Fog"
    }

    results = []

    for risk_name, hazard_name in hazard_mapping.items():

        risk = risks.get(risk_name, {})

        status = risk.get("status", "INSUFFICIENT_DATA")

        if status in ["NO_SIGNAL", "INSUFFICIENT_DATA"]:
            continue

        advisory = crop_database.get(hazard_name)

        if advisory:

            results.append({
                "hazard": hazard_name,
                "status": status,
                "crop": crop,
                "message": advisory["message"],
                "actions": advisory["actions"],
                "source": "IMD KALP - verify current local guidance"
            })

        else:

            results.append({
                "hazard": hazard_name,
                "status": status,
                "crop": crop,
                "message": (
                    "A potential weather hazard was identified. "
                    "No verified crop-specific recommendation "
                    "is currently available in this application."
                ),
                "actions": [
                    "Check the latest IMD agricultural advisory.",
                    "Contact your local KVK or agricultural expert."
                ],
                "source": "IMD KALP"
            })

    if not results:

        results.append({
            "hazard": "General",
            "status": "NO_ACTIVE_SIGNAL",
            "crop": crop,
            "message": (
                "No configured weather-risk signal was detected. "
                "This does not guarantee that the crop is free "
                "from weather-related risk."
            ),
            "actions": [
                "Continue monitoring the weather forecast.",
                "Check the latest local agricultural advisory."
            ],
            "source": "IMD KALP"
        })

    return results
