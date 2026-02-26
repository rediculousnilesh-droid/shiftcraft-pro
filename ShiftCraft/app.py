import streamlit as st
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt

st.set_page_config(page_title="ShiftCraft Pro", layout="wide")
st.title("🛠 ShiftCraft Pro - Smart Headcount Planner")

# ======================================================
# SIMPLE TIME TO MINUTES CONVERTER
# ======================================================
def convert_to_minutes(value):

    if pd.isna(value):
        return None

    # If already datetime.time or Timestamp
    if hasattr(value, "hour"):
        return value.hour * 60 + value.minute

    # If string like "00:30:00"
    try:
        dt = pd.to_datetime(str(value), errors="coerce")
        if pd.isna(dt):
            return None
        return dt.hour * 60 + dt.minute
    except:
        return None


# ======================================================
# FILE UPLOAD
# ======================================================
st.sidebar.header("Upload Required Files")

volume_file = st.sidebar.file_uploader("Upload BIS Volume File", type=["xlsx"])
shift_file = st.sidebar.file_uploader("Upload Shift File", type=["xlsx"])

if volume_file and shift_file:

    # ==================================================
    # LOAD BIS FILE
    # ==================================================
    df = pd.read_excel(volume_file)

    # Force Interval from Column B (index 1)
    df["Interval_Min"] = df.iloc[:, 1].apply(convert_to_minutes)

    if df["Interval_Min"].isna().all():
        st.error("❌ Could not interpret Interval column from Column B.")
        st.write("Sample values being read:")
        st.write(df.iloc[:, 1].head())
        st.stop()

    # Day columns start from Column C onward
    day_columns = df.columns[2:].tolist()

    selected_day = st.selectbox("Select Day", day_columns)

    day_data = pd.DataFrame({
        "Interval_Min": df["Interval_Min"],
        "HC": df[selected_day]
    }).dropna()

    # ==================================================
    # LOAD SHIFT FILE (C4 onward)
    # ==================================================
    shift_raw = pd.read_excel(shift_file, header=None)

    shifts = shift_raw.iloc[3:, 2:5].copy()
    shifts.columns = ["Shift", "Start", "End"]
    shifts = shifts.dropna(subset=["Shift"])

    shifts["Start_Min"] = shifts["Start"].apply(convert_to_minutes)
    shifts["End_Min"] = shifts["End"].apply(convert_to_minutes)

    if shifts["Start_Min"].isna().any() or shifts["End_Min"].isna().any():
        st.error("❌ Could not interpret Shift times.")
        st.stop()

    # ==================================================
    # CALCULATE AVERAGE HC PER SHIFT
    # ==================================================
    results = []

    for _, shift in shifts.iterrows():

        shift_name = shift["Shift"]
        start = shift["Start_Min"]
        end = shift["End_Min"]

        matched_values = []

        for _, row in day_data.iterrows():
            interval = row["Interval_Min"]
            value = row["HC"]

            # Normal shift
            if start <= end:
                if start <= interval < end:
                    matched_values.append(value)
            # Cross-midnight shift
            else:
                if interval >= start or interval < end:
                    matched_values.append(value)

        avg_hc = sum(matched_values) / len(matched_values) if matched_values else 0

        results.append([shift_name, round(avg_hc, 2)])

    result_df = pd.DataFrame(results, columns=["Shift", "Average Headcount"])

    # ==================================================
    # DISPLAY TABLE
    # ==================================================
    st.subheader("📊 Average Headcount per Shift")
    st.dataframe(result_df, use_container_width=True)

    # ==================================================
    # LINE GRAPH
    # ==================================================
    st.subheader("📈 Line Graph")

    fig, ax = plt.subplots()
    ax.plot(result_df["Shift"], result_df["Average Headcount"], marker="o")
    ax.set_xlabel("Shift")
    ax.set_ylabel("Average Headcount")
    ax.set_title(f"Shift Distribution - {selected_day}")
    plt.xticks(rotation=45)

    st.pyplot(fig)

else:
    st.info("⬅ Please upload both files to begin.")
