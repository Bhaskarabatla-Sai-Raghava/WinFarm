
def calculate_financial_exposure(
    yield_kg_per_acre,
    price_rupees_per_quintal
):

    if yield_kg_per_acre <= 0:
        raise ValueError("Yield must be greater than zero.")

    if price_rupees_per_quintal <= 0:
        raise ValueError("Selling price must be greater than zero.")

    price_per_kg = price_rupees_per_quintal / 100

    crop_value = yield_kg_per_acre * price_per_kg

    # Illustrative what-if scenarios.
    # These are NOT scientifically predicted crop losses.
    scenarios = []

    for loss_percentage in [5, 10, 15]:

        exposure = crop_value * (loss_percentage / 100)

        scenarios.append({
            "Scenario": f"{loss_percentage}% yield loss",
            "Assumed loss": f"{loss_percentage}%",
            "Value at risk (₹/acre)": round(exposure)
        })

    return {
        "crop_value_per_acre": round(crop_value),
        "price_per_kg": price_per_kg,
        "scenarios": scenarios
    }
