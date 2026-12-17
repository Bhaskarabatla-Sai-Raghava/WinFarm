
import streamlit as st

from services.geocoding import search_locations


st.set_page_config(
    page_title="Winfarm",
    layout="wide"
)

st.title("Winfarm")

st.write(
    "Your 72-hour winter weather risk monitoring "
    "and agricultural decision-support application."
)

st.header("Register Your Farm")

with st.form("farm_registration"):

    location = st.text_input(
        "Farm location",
        placeholder="Example: Karnal, Haryana"
    )

    crop = st.selectbox(
        "Select your crop",
        [
            "Wheat",
            "Mustard",
            "Potato",
            "Peas",
            "Other"
        ]
    )

    submitted = st.form_submit_button(
        "Find My Farm"
    )


if submitted:

    if not location.strip():
        st.error("Please enter your farm location.")

    else:

        with st.spinner("Finding your farm location..."):

            try:
                results = search_locations(location)

                st.session_state["location_results"] = results
                st.session_state["selected_crop"] = crop

            except RuntimeError as error:
                st.error(str(error))


# Display matching locations
results = st.session_state.get("location_results", [])

if results:

    st.subheader("Confirm Your Farm Location")

    def location_label(index):
        item = results[index]

        return (
            f"{item['name']}, "
            f"{item.get('admin1', '')}, "
            f"{item.get('country', '')}"
        )

    selected_index = st.selectbox(
        "Which location is yours?",
        range(len(results)),
        format_func=location_label
    )

    if st.button("Confirm Location"):

        selected = results[selected_index]

        farm_profile = {
            "location": selected["name"],
            "state": selected.get("admin1"),
            "latitude": selected["latitude"],
            "longitude": selected["longitude"],
            "timezone": selected.get("timezone"),
            "crop": st.session_state["selected_crop"]
        }

        st.session_state["farm_profile"] = farm_profile

        st.success("Farm location registered!")

        st.json(farm_profile)

elif submitted and not location.strip():
    pass

elif submitted:
    st.warning(
        "No matching location found. "
        "Try entering the village with its district or state."
    )
