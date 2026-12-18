
from datetime import datetime


# ICAR-IIVR tomato temperature reference values.
CHILLING_REFERENCE = 15.0
STAGE_SPECIFIC_REFERENCE = 12.0

SENSITIVE_STAGES = [
    "Early vegetative",
    "Flowering"
]


def assess_tomato_cold_exposure(records, growth_stage):

    valid_records = []

    for record in records:

        temperature = record.get("temperature_2m")

        if not isinstance(temperature, (int, float)):
            continue

        valid_records.append({
            "time": record["time"],
            "temperature": temperature
        })

    if not valid_records:

        return {
            "status": "INSUFFICIENT_DATA",
            "message": "Temperature forecast unavailable."
        }

    below_15 = [
        r for r in valid_records
        if r["temperature"] < CHILLING_REFERENCE
    ]

    below_12 = [
        r for r in valid_records
        if r["temperature"] < STAGE_SPECIFIC_REFERENCE
    ]

    minimum = min(
        r["temperature"] for r in valid_records
    )

    sensitive_stage = growth_stage in SENSITIVE_STAGES

    if below_12 and sensitive_stage:

        status = "STAGE_SPECIFIC_COLD_EXPOSURE"

        message = (
            "The forecast contains temperatures below "
            "12°C during a growth stage identified by "
            "ICAR-IIVR as vulnerable to low-temperature "
            "chilling injury."
        )

    elif below_15:

        status = "CHILLING_REFERENCE_CROSSED"

        message = (
            "The forecast contains temperatures below "
            "the 15°C chilling-injury reference reported "
            "in the ICAR-IIVR tomato bulletin. "
            "The crop impact depends on exposure and "
            "local field conditions."
        )

    else:

        status = "NO_REFERENCE_CROSSED"

        message = (
            "The configured low-temperature reference "
            "levels were not crossed. This does not "
            "guarantee absence of crop stress."
        )

    return {
        "status": status,
        "crop": "Tomato",
        "growth_stage": growth_stage,
        "minimum_forecast_temperature": round(minimum, 1),
        "hours_below_15": len(below_15),
        "hours_below_12": len(below_12),
        "times_below_12": [
            r["time"] for r in below_12
        ],
        "message": message,
        "source": (
            "ICAR-IIVR Technical Bulletin No. 119, 2025"
        )
    }
