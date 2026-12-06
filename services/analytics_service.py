"""
analytics_service.py — numbers for the dashboard  (NEW in Phase 2)
-------------------------------------------------------------------
This file combines attendance + marks into ready-to-show tables.
It has NO Streamlit code, so later the AI agent and the ML model
(Phase 3 and 4) can use these same functions.
"""

import pandas as pd

from services import attendance_service
import config
from services import student_service


def get_student_overview(subject=None, start_date=None, end_date=None):
    """
    One row per student: attendance %, average marks %, and a risk reason.
    subject    -> only count marks of this subject (None = all subjects)
    start_date / end_date -> only count attendance in this date range
    """
    overview = attendance_service.get_attendance_summary(start_date, end_date)

    results = student_service.get_results()
    if subject:
        results = results[results["subject"] == subject]

    if results.empty:
        overview["average_marks_%"] = float("nan")
    else:
        average = results.groupby("roll_no")["percentage"].mean().round(1)
        average.name = "average_marks_%"
        overview = overview.merge(average, left_on="roll_no", right_index=True, how="left")

    # A simple loop also works when there are no students yet
    overview["risk_reason"] = [_find_risk_reason(row) for _, row in overview.iterrows()]
    return overview


def _find_risk_reason(row):
    """Return a short text like 'Low attendance, Low marks' (empty text = no risk)."""
    reasons = []
    if row["total_days"] > 0 and row["attendance_%"] < config.LOW_ATTENDANCE_LIMIT:
        reasons.append("Low attendance")
    marks = row["average_marks_%"]
    if pd.notna(marks) and marks < config.LOW_MARKS_LIMIT:
        reasons.append("Low marks")
    return ", ".join(reasons)


def get_class_summary(overview):
    """The big numbers at the top of the dashboard."""
    total_days = overview["total_days"].sum()
    class_attendance = (
        round(overview["present_days"].sum() * 100 / total_days, 1) if total_days > 0 else None
    )
    marks = overview["average_marks_%"].dropna()
    return {
        "students": len(overview),
        "class_attendance": class_attendance,
        "class_average_marks": round(marks.mean(), 1) if not marks.empty else None,
        "at_risk": int((overview["risk_reason"] != "").sum()),
    }


def get_subject_averages():
    """Average percentage of the whole class in each subject (for a bar chart)."""
    results = student_service.get_results()
    if results.empty:
        return pd.Series(dtype=float, name="percentage")
    return results.groupby("subject")["percentage"].mean().round(1)


def get_top_and_bottom(overview, how_many=3):
    """Best and weakest students by average marks."""
    ranked = overview.dropna(subset=["average_marks_%"]).sort_values("average_marks_%", ascending=False)
    columns = ["roll_no", "name", "average_marks_%", "attendance_%"]
    return ranked.head(how_many)[columns], ranked.tail(how_many).iloc[::-1][columns]


def get_at_risk(overview):
    """Only the students who need help."""
    columns = ["roll_no", "name", "attendance_%", "average_marks_%", "risk_reason"]
    return overview[overview["risk_reason"] != ""][columns]
