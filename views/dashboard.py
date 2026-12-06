"""Dashboard — the whole class on one page."""

from datetime import date, timedelta

import streamlit as st

import config
from services import analytics_service, attendance_service, student_service
from services.notes_service import list_note_files
from services.sample_data import load_sample_data
from ui import theme
from ui.feedback import show_error

theme.page_header("dashboard", "Dashboard", "Welcome back! Here is how your class is doing.")

students = student_service.get_all_students()

# ---------- Empty state: no students yet -----------------------------------
if students.empty:
    theme.empty_state(
        "groups",
        "No students yet",
        "Add your students on the Students page, or load a demo class to explore the app.",
    )
    st.write("")
    if st.button("Load sample class data (8 students)", type="primary", icon=":material/science:"):
        try:
            added = load_sample_data()
            st.success(f"Added {added} students with marks and 5 days of attendance.")
            st.rerun()
        except Exception as error:
            show_error("load_sample_data", error)
    st.stop()

# ---------- Filters ----------------------------------------------------------
results_all = student_service.get_results()
subjects = sorted(results_all["subject"].unique()) if not results_all.empty else []

f1, f2, _ = st.columns([1, 1, 2])
subject = f1.selectbox(
    "Subject (for marks)",
    ["All subjects"] + subjects,
    help="Changes the marks numbers: class average, top and lowest students, low-marks risk.",
)
subject = None if subject == "All subjects" else subject

period = f2.selectbox(
    "Attendance period",
    ["All days", "Last 7 days", "Last 30 days"],
    help="Changes the attendance numbers: class attendance and low-attendance risk.",
)
start_date = None
if period == "Last 7 days":
    start_date = (date.today() - timedelta(days=6)).isoformat()
elif period == "Last 30 days":
    start_date = (date.today() - timedelta(days=29)).isoformat()

overview = analytics_service.get_student_overview(subject=subject, start_date=start_date)
summary = analytics_service.get_class_summary(overview)
today_sheet = attendance_service.get_attendance_by_date(date.today().isoformat())

# ---------- 1. Big numbers -----------------------------------------------------
c1, c2, c3, c4 = st.columns(4)
with c1:
    theme.stat_card("Students", summary["students"], "groups", "indigo", "In your class")
with c2:
    value = f"{summary['class_attendance']}%" if summary["class_attendance"] is not None else "No data"
    theme.stat_card("Attendance", value, "fact_check", "green", period)
with c3:
    value = f"{summary['class_average_marks']}%" if summary["class_average_marks"] is not None else "No data"
    theme.stat_card("Average marks", value, "grade", "sky", subject or "All subjects")
with c4:
    theme.stat_card(
        "At risk", summary["at_risk"], "warning", "red" if summary["at_risk"] else "slate", "Need extra help"
    )

st.write("")
t1, t2, t3, t4 = st.columns(4)
with t1:
    theme.stat_card("Present today", int((today_sheet["status"] == "Present").sum()), "how_to_reg", "green")
with t2:
    theme.stat_card("Absent today", int((today_sheet["status"] == "Absent").sum()), "person_off", "red")
with t3:
    theme.stat_card("Not marked", int((today_sheet["status"] == "Not marked").sum()), "pending", "amber")
with t4:
    theme.stat_card("Notes files", len(list_note_files()), "menu_book", "indigo")

# ---------- 2. Quick actions ---------------------------------------------------
theme.section("Quick actions")
q1, q2, q3, q4 = st.columns(4)
q1.page_link("views/attendance.py", label="Mark attendance", icon=":material/fact_check:", width="stretch")
q2.page_link("views/students.py", label="Add a student", icon=":material/person_add:", width="stretch")
q3.page_link("views/quiz_generator.py", label="Create a quiz", icon=":material/quiz:", width="stretch")
q4.page_link("views/ai_assistant.py", label="Ask the AI Assistant", icon=":material/smart_toy:", width="stretch")

# ---------- 3. Charts ----------------------------------------------------------
theme.section("Class overview")
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.markdown("**Average marks by subject**")
        st.caption("Whole class, all subjects (not affected by the filters)")
        subject_avg = analytics_service.get_subject_averages()
        if subject_avg.empty:
            st.info("No marks available yet.")
        else:
            st.bar_chart(subject_avg, color="#4F46E5")

with right:
    with st.container(border=True):
        st.markdown("**Class attendance by date**")
        st.caption("% of the class present each day (not affected by the filters)")
        trend = attendance_service.get_attendance_trend()
        if trend.empty:
            st.info("No attendance records available yet.")
        else:
            st.line_chart(trend.set_index("date")["present_percent"], color="#16A34A")

# ---------- 4. Top and weakest students -----------------------------------------
theme.section("Top and weakest students")
top, bottom = analytics_service.get_top_and_bottom(overview)
left, right = st.columns(2)
with left:
    with st.container(border=True):
        st.markdown("**Top 3 students**")
        if top.empty:
            st.info("No marks available yet.")
        else:
            st.dataframe(top, hide_index=True, width="stretch")
with right:
    with st.container(border=True):
        st.markdown("**Need more help (lowest 3)**")
        if bottom.empty:
            st.info("No marks available yet.")
        else:
            st.dataframe(bottom, hide_index=True, width="stretch")

# ---------- 5. At-risk students --------------------------------------------------
theme.section(
    "At-risk students",
    f"A student is at risk if attendance is below {config.LOW_ATTENDANCE_LIMIT}% "
    f"or average marks are below {config.LOW_MARKS_LIMIT}%. You can change these limits in config.py.",
)
at_risk = analytics_service.get_at_risk(overview)
if at_risk.empty:
    st.success("Great! No student is at risk right now.", icon=":material/check_circle:")
else:
    st.dataframe(at_risk, hide_index=True, width="stretch")
    st.download_button(
        "Download at-risk list (CSV)",
        at_risk.to_csv(index=False).encode("utf-8"),
        file_name="at_risk_students.csv",
        mime="text/csv",
        icon=":material/download:",
    )

with st.expander("See all students (full table)"):
    st.dataframe(overview, hide_index=True, width="stretch")

with st.expander("Load sample class data"):
    st.write("Adds 8 demo students with marks and 5 days of attendance, so you can try every page.")
    if st.button("Load sample class data (8 students)", icon=":material/science:"):
        try:
            added = load_sample_data()
            if added:
                st.success(f"Added {added} students with marks and 5 days of attendance.")
                st.rerun()
            else:
                st.info("Sample data is already loaded.")
        except Exception as error:
            show_error("load_sample_data", error)
