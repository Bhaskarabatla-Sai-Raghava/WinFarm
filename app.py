
from services.dynamodb_client import save_assessment
from engines.crop_model import assess_tomato_cold_exposure
from engines.financial_engine import calculate_financial_exposure
from engines.advisory_engine import generate_advisories
from engines.risk_engine import analyze_weather
import streamlit as st
import pandas as pd

from services.geocoding import search_locations
from services.weather_client import get_72_hour_forecast


st.set_page_config(
    page_title="Winfarm",
    layout="wide"
)

st.title("Winfarm")

st.write(
    "Your 72-hour winter weather risk monitoring "
    "and agricultural decision-support application."
)


# -------------------------------------------------
# FARM REGISTRATION
# -------------------------------------------------

st.header("Register Your Farm")

with st.form("farm_registration"):

    location = st.text_input(
        "Farm location",
        placeholder="Example: Karnal, Haryana"
    )
    crop = st.selectbox(
        "Select your crop",
    [
        "Tomato",
        "Potato",
        "Wheat",
        "Maize",
        "Other"
    ]
)
    growth_stage = st.selectbox(
    "Current crop growth stage",
    [
        "Early vegetative",
        "Flowering",
        "Fruit set / fruiting",
        "Fruit development",
        "Ripening",
        "Not sure"
    ]
)

    submitted = st.form_submit_button("Find My Farm")


if submitted:

    if not location.strip():

        st.error("Please enter your farm location.")

    else:

        try:
            results = search_locations(location)

            st.session_state["location_results"] = results
            st.session_state["selected_crop"] = crop
            st.session_state["selected_growth_stage"] = growth_stage

            # Clear the previous farm and forecast.
            st.session_state.pop("farm_profile", None)
            st.session_state.pop("weather_forecast", None)

            if not results:
                st.warning("No matching location found.")

        except RuntimeError as error:
            st.error(str(error))


# -------------------------------------------------
# LOCATION CONFIRMATION
# -------------------------------------------------

results = st.session_state.get("location_results", [])

if results:

    st.subheader("Confirm your farm location")

    selected_index = st.selectbox(
        "Choose the correct location",
        range(len(results)),
        format_func=lambda i: (
            f"{results[i]['name']}, "
            f"{results[i].get('admin1', '')}, "
            f"{results[i].get('country', '')}"
        )
    )

    if st.button("Confirm Location"):

        selected = results[selected_index]
        st.session_state["farm_profile"] = {
    "location": selected["name"],
    "state": selected.get("admin1"),
    "district": selected.get("admin2") or "",
    "latitude": selected["latitude"],
    "longitude": selected["longitude"],
    "timezone": selected.get("timezone", "auto"),
    "crop": st.session_state["selected_crop"],
    "growth_stage": st.session_state.get(
        "selected_growth_stage", "Not sure"
    )
}
        

        st.session_state.pop("weather_forecast", None)


# -------------------------------------------------
# DISPLAY FARM PROFILE
# -------------------------------------------------

profile = st.session_state.get("farm_profile")


if profile:

    st.divider()

    st.header("Your Farm")

    st.write(
        f"**Location:** {profile['location']}, "
        f"{profile.get('state') or ''}"
    )
    

    st.write(f"**Crop:** {profile['crop']}")

    st.caption(
        f"Coordinates: {profile['latitude']}, "
        f"{profile['longitude']}"
    )

    # -------------------------------------------------
    # WEATHER FORECAST
    # -------------------------------------------------

    st.divider()

    st.header("72-Hour Weather Forecast")

    if st.button("Fetch / Refresh Weather"):

        try:

            with st.spinner("Retrieving weather forecast..."):

                forecast = get_72_hour_forecast(
                    latitude=profile["latitude"],
                    longitude=profile["longitude"],
                    timezone=profile.get("timezone", "auto")
                )

                st.session_state["weather_forecast"] = forecast

        except RuntimeError as error:

            st.error(str(error))


    forecast = st.session_state.get("weather_forecast")

    if forecast:

        df = pd.DataFrame(forecast["hourly"])
        

        if df.empty:
            st.warning("No weather data available.")

        else:

            # Convert time to datetime for charting.
            df["time"] = pd.to_datetime(df["time"])

            st.success(
                f"Retrieved {len(df)} hourly forecast records."
            )

            st.caption(
                f"Forecast timezone: {forecast['timezone']}"
            )

            # -----------------------------------------
            # SUMMARY METRICS
            # -----------------------------------------

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Lowest temperature",
                f"{df['temperature_2m'].min():.1f} °C"
            )

            col2.metric(
                "Highest humidity",
                f"{df['relative_humidity_2m'].max():.0f}%"
            )

            col3.metric(
                "Lowest visibility",
                f"{df['visibility'].min() / 1000:.1f} km"
            )

            # -----------------------------------------
            # TEMPERATURE CHART
            # -----------------------------------------

            st.subheader("Temperature over the next 72 hours")

            temperature_chart = df.set_index("time")[
                ["temperature_2m"]
            ]

            st.line_chart(temperature_chart)

            # -----------------------------------------
            # COMPLETE HOURLY DATA
            # -----------------------------------------

            st.subheader("Hourly weather details")

            display_df = df[
                [
                    "time",
                    "temperature_2m",
                    "relative_humidity_2m",
                    "dew_point_2m",
                    "cloud_cover",
                    "visibility",
                    "wind_speed_10m",
                    "precipitation_probability"
                ]
            ].copy()

            display_df["visibility"] = (
                display_df["visibility"] / 1000
            )

            display_df = display_df.rename(columns={
                "time": "Time",
                "temperature_2m": "Temperature (°C)",
                "relative_humidity_2m": "Humidity (%)",
                "dew_point_2m": "Dew Point (°C)",
                "cloud_cover": "Cloud Cover (%)",
                "visibility": "Visibility (km)",
                "wind_speed_10m": "Wind Speed (km/h)",
                "precipitation_probability": "Rain Probability (%)"
            })

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Weather forecasts are model estimates, "
                "not guaranteed field-level observations."
            )

            # -----------------------------------------
            # WINTER WEATHER RISK ANALYSIS
            # -----------------------------------------

            st.divider()

            st.header("Winter Weather Risk Assessment")

            try:

                risks = analyze_weather(forecast["hourly"])

                # -----------------------------------------
                # TOMATO CROP IMPACT ASSESSMENT
                # -----------------------------------------

                crop_assessment = None

                if profile["crop"] == "Tomato":

                    st.divider()

                    st.header("Tomato Crop Impact Assessment")

                    crop_assessment = assess_tomato_cold_exposure(
                        forecast["hourly"],
                        profile.get("growth_stage", "Not sure")
                    )

                    st.write(crop_assessment["message"])

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Minimum forecast temperature",
                        f"{crop_assessment['minimum_forecast_temperature']} °C"
                    )

                    col2.metric(
                        "Hours below 15°C",
                        crop_assessment["hours_below_15"]
                    )

                    col3.metric(
                        "Hours below 12°C",
                        crop_assessment["hours_below_12"]
                    )

                    st.caption(
                        f"Growth stage: {crop_assessment['growth_stage']}"
                    )

                    st.caption(
                        f"Reference: {crop_assessment['source']}"
                    )

                    st.markdown(
                        "[View ICAR-IIVR tomato research]"
                        "(https://icariivr.org.in/wp-content/uploads/2026/12/Tech-Bulletin-No.-119_NICRA-final.pdf)"
                    )

                else:

                    st.info(
                        "Crop-specific impact assessment "
                        "is currently configured for Tomato."
                    )


                col1, col2, col3 = st.columns(3)

                with col1:
                    st.subheader("Frost")

                    result = risks["frost"]

                    if result["status"] == "WATCH":
                        st.warning("Potential frost conditions")
                    else:
                        st.success("No frost-screening signal")

                    st.write(result["message"])

                    for item in result["hours"]:
                        st.caption(
                            f"{item['time']} — "
                            f"{item['temperature']} °C"
                        )

                with col2:
                    st.subheader("Cold weather")

                    result = risks["cold"]

                    if result["status"] in [
                        "VERY_COLD_SCREEN",
                        "COLD_WATCH"
                    ]:
                        st.warning(result["status"])

                    elif result["status"] == "INSUFFICIENT_DATA":
                        st.error("Insufficient data")

                    else:
                        st.success("No cold-screening signal")

                    st.write(result["message"])

                with col3:
                    st.subheader("Fog")

                    result = risks["fog"]

                    if result["status"] == "WATCH":
                        st.warning("Reduced visibility possible")
                    else:
                        st.success("No fog-screening signal")

                    st.write(result["message"])

                    for item in result["hours"]:
                        st.caption(
                            f"{item['time']} — "
                            f"{item['visibility_m']} metres"
                        )
                    
                # -----------------------------------------
                # CROP ADVISORY ENGINE
                # -----------------------------------------

                st.divider()

                st.header("Agricultural Recommendations")

                advisories = generate_advisories(
                    profile["crop"],
                    risks
                )

                for advisory in advisories:

                    with st.container(border=True):

                        st.subheader(
                            advisory["hazard"] + " Advisory"
                        )

                        st.write(advisory["message"])

                        st.markdown("**Recommended next steps**")

                        for action in advisory["actions"]:
                            st.markdown(f"- {action}")

                        st.caption(
                            f"Crop: {advisory['crop']} | "
                            f"Source reference: {advisory['source']}"
                        )

                st.markdown(
                    "[Check official IMD agricultural advisories]"
                    "(https://webgis.imd.gov.in/agro/)"
                )

                # -----------------------------------------
                # FINANCIAL RISK ESTIMATOR
                # -----------------------------------------

                st.divider()

                st.header("Financial Risk Assessment")

                st.write(
                    "Enter your expected crop yield and "
                    "selling price to estimate financial exposure."
                )

                with st.form("financial_form"):

                    expected_yield = st.number_input(
                        "Expected yield per acre (kg)",
                        min_value=0.0,
                        value=0.0,
                        step=100.0
                    )

                    selling_price = st.number_input(
                        "Expected selling price (₹/quintal)",
                        min_value=0.0,
                        value=0.0,
                        step=100.0
                    )

                    calculate = st.form_submit_button(
                        "Calculate Financial Exposure"
                    )

                if calculate:

                    if expected_yield <= 0 or selling_price <= 0:

                        st.warning(
                            "Please enter valid yield and selling price."
                        )

                    else:

                        financial = calculate_financial_exposure(
                            expected_yield,
                            selling_price
                        )

                        st.metric(
                            "Estimated crop value per acre",
                            f"₹{financial['crop_value_per_acre']:,}"
                        )

                        st.subheader(
                            "What-if Financial Exposure"
                        )

                        st.dataframe(
                            financial["scenarios"],
                            use_container_width=True,
                            hide_index=True
                        )

                        st.info(
                            "The 5%, 10% and 15% figures are "
                            "illustrative yield-loss scenarios, "
                            "not predictions of actual weather damage."
                        )
                                                # SAVE ASSESSMENT TO DYNAMODB

                        try:
                            assessment_id = save_assessment(
                                farm_profile=profile,
                                risks=risks,
                                advisories=advisories,
                                financial_estimate={
                                    "crop_value_per_acre":
                                        financial["crop_value_per_acre"],

                                    "scenarios":
                                        financial["scenarios"].to_dict(
                                            orient="records"
                                        )
                                },
                                crop_assessment=crop_assessment
                            )

                            st.success(
                                "Assessment successfully saved to DynamoDB!"
                            )

                            st.caption(
                                f"Assessment ID: {assessment_id}"
                            )

                        except RuntimeError as error:
                            st.error(str(error))


            except ValueError as error:
                st.error(str(error))


else:

    st.info(
        "Register and confirm your farm location "
        "to retrieve its weather forecast."
    )
