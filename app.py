
import streamlit as st

# Page configuration
st.set_page_config(
    page_title="Project Title",
    layout="wide"
)

# Application heading
st.title("Project Title")

st.subheader("Your farm's winter weather companion")

st.write(
    "Monitor upcoming weather risks, "
    "understand crop-specific advisories, "
    "and estimate financial exposure."
)

st.info(
    "Start by registering your farm location "
    "and the crop you have planted."
)

# Farmer registration form
with st.form("farm_registration"):

    st.header("Farm Registration")

    location = st.text_input(
        "Farm Location",
        placeholder="Village, District, State"
    )

    crop = st.selectbox(
        "Select the crop planted",
        [
            "Select a crop",
            "Wheat",
            "Mustard",
            "Potato",
            "Peas",
            "Other"
        ]
    )

    submitted = st.form_submit_button(
        "Register Farm"
    )

# Validate farmer inputs
if submitted:

    if not location.strip():
        st.error("Please enter your farm location.")

    elif crop == "Select a crop":
        st.error("Please select your crop.")

    else:
        st.success("Farm profile registered!")

        st.write("**Location:**", location.strip())
        st.write("**Crop:**", crop)

        st.info(
            "Weather monitoring will be connected "
            "in the next development stage."
        )
