import os
import json
import uuid
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError


TABLE_NAME = os.getenv(
    "WINFARM_DYNAMODB_TABLE",
    "WinFarmAssessments"
)

AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")


def save_assessment(
    farm_profile,
    risks,
    advisories,
    financial_estimate=None,
    crop_assessment=None
):
    """
    Save one farm weather assessment to DynamoDB.
    Uses the EC2 IAM role for AWS authentication.
    """

    dynamodb = boto3.resource(
        "dynamodb",
        region_name=AWS_REGION
    )

    table = dynamodb.Table(TABLE_NAME)

    assessment_id = str(uuid.uuid4())

    item = {
        "assessment_id": assessment_id,
        "created_at": datetime.now(timezone.utc).isoformat(),

        "location": str(farm_profile.get("location", "")),
        "crop": str(farm_profile.get("crop", "")),
        "growth_stage": str(
            farm_profile.get("growth_stage", "Not sure")
        ),

        "risks_json": json.dumps(risks, default=str),
        "advisories_json": json.dumps(advisories, default=str),

        "financial_estimate_json": json.dumps(
            financial_estimate or {},
            default=str
        ),

        "crop_assessment_json": json.dumps(
            crop_assessment or {},
            default=str
        )
    }

    try:
        table.put_item(Item=item)
        return assessment_id

    except ClientError as error:
        raise RuntimeError(
            f"Could not save assessment to DynamoDB: {error}"
        ) from error