from datetime import date
import pandas as pd
import streamlit as st
from planner import Topic, build_plan

st.set_page_config(page_title="Study Planner", page_icon="📚", layout="wide")
st.title("Adaptive Study Planner")
st.write("Plan study sessions around available time and self-reported confidence.")
st.caption("A rule-based prototype. Estimates are suggestions and can be adjusted.")

if "topics" not in st.session_state:
    st.session_state.topics = [
        {"Topic": "Python functions", "Confidence (1–5)": 2, "Base minutes": 45},
        {"Topic": "Data visualisation", "Confidence (1–5)": 4, "Base minutes": 30},
    ]

with st.sidebar:
    st.header("Schedule settings")
    start = st.date_input("Start date", value=date.today())
    daily = st.number_input("Minutes available per day", min_value=15, max_value=480, value=60, step=5)
    st.write("Confidence 1 means very unsure; 5 means very confident.")

st.subheader("1. Define topics")
edited = st.data_editor(pd.DataFrame(st.session_state.topics), num_rows="dynamic",
    column_config={
        "Confidence (1–5)": st.column_config.NumberColumn(min_value=1, max_value=5, step=1, required=True),
        "Base minutes": st.column_config.NumberColumn(min_value=1, max_value=600, step=1, required=True),
    }, hide_index=True, key="topic_editor", use_container_width=True)
if st.button("Generate schedule", type="primary"):
    try:
        if edited.empty or edited.isna().any().any():
            raise ValueError("Add at least one complete topic.")
        topics = [Topic(str(row["Topic"]), int(row["Confidence (1–5)"]), int(row["Base minutes"]))
                  for _, row in edited.iterrows()]
        st.session_state.plan = build_plan(topics, int(daily), start)
    except (ValueError, TypeError) as exc:
        st.error(str(exc))
        st.session_state.pop("plan", None)

if "plan" in st.session_state:
    plan = pd.DataFrame(st.session_state.plan)
    st.subheader("2. Study schedule")
    a, b = st.columns(2)
    a.metric("Total minutes", int(plan["Minutes"].sum()))
    b.metric("Study days", int(plan["Date"].nunique()))
    st.dataframe(plan, hide_index=True, use_container_width=True)
    st.subheader("Time allocation")
    st.bar_chart(plan.groupby("Topic")["Minutes"].sum())
    st.download_button("Download CSV", plan.to_csv(index=False).encode("utf-8-sig"),
                       "study_schedule.csv", "text/csv")
