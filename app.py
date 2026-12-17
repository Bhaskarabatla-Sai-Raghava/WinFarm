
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
        ["Wheat", "Mustard", "Potato", "Peas", "Other"]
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
            "latitude": selected["latitude"],
            "longitude": selected["longitude"],
            "timezone": selected.get("timezone", "auto"),
            "crop": st.session_state["selected_crop"]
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

else:

    st.info(
        "Register and confirm your farm location "
        "to retrieve its weather forecast."
    )
