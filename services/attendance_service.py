"""
attendance_service.py — daily attendance and reports
----------------------------------------------------
Mark Present / Absent / Leave for a date, and build simple reports.
"""

from datetime import date

import pandas as pd

import config
from services.database import get_connection


def mark_attendance(roll_no, status, on_date=None):
    """Save one student's attendance. Marking again on the same day updates it."""
    on_date = on_date or date.today().isoformat()  # default: today, like "2026-11-23"
    if status not in config.ATTENDANCE_STATUSES:
        raise ValueError(f"Status must be one of {config.ATTENDANCE_STATUSES}")

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO attendance (roll_no, date, status) VALUES (?, ?, ?)
            ON CONFLICT (roll_no, date) DO UPDATE SET status = excluded.status
            """,
            (roll_no, on_date, status),
        )


def mark_class_attendance(statuses, on_date):
    """statuses looks like {"R001": "Present", "R002": "Absent"}"""
    for roll_no, status in statuses.items():
        mark_attendance(roll_no, status, on_date)


def get_attendance_by_date(on_date):
    """Every student with their status on that date ('Not marked' if empty)."""
    query = """
        SELECT s.roll_no, s.name, COALESCE(a.status, 'Not marked') AS status
        FROM students s
        LEFT JOIN attendance a ON a.roll_no = s.roll_no AND a.date = ?
        ORDER BY s.roll_no
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=(on_date,))


def get_attendance_summary(start_date=None, end_date=None):
    """
    Present days, absent days and attendance % for every student.
    NEW in Phase 2: you can give a start_date and/or end_date (format YYYY-MM-DD)
    to count only those days. Leave them empty to count all days.
    """
    query = """
        SELECT s.roll_no, s.name,
               COUNT(a.id) AS total_days,
               SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_days,
               SUM(CASE WHEN a.status = 'Absent'  THEN 1 ELSE 0 END) AS absent_days
        FROM students s
        LEFT JOIN attendance a ON a.roll_no = s.roll_no
             AND (? IS NULL OR a.date >= ?)
             AND (? IS NULL OR a.date <= ?)
        GROUP BY s.roll_no
        ORDER BY s.roll_no
    """
    params = (start_date, start_date, end_date, end_date)
    with get_connection() as conn:
        df = pd.read_sql_query(query, conn, params=params)

    # Make every count a real whole number. Students with no records get 0.
    # (This also protects us when the database is empty: the columns would
    #  otherwise be "object" type and .round() would crash.)
    for column in ["total_days", "present_days", "absent_days"]:
        df[column] = pd.to_numeric(df[column]).fillna(0).astype(int)

    # Percentage = present / total * 100   (0 days marked -> 0%)
    df["attendance_%"] = 0.0
    has_days = df["total_days"] > 0
    df.loc[has_days, "attendance_%"] = (
        df.loc[has_days, "present_days"] * 100 / df.loc[has_days, "total_days"]
    ).round(1)
    return df


def get_attendance_trend():
    """NEW in Phase 2: for every date, what % of the class was present? (for a line chart)"""
    query = """
        SELECT date,
               ROUND(100.0 * SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) / COUNT(*), 1)
                   AS present_percent
        FROM attendance
        GROUP BY date
        ORDER BY date
    """
    with get_connection() as conn:
        return pd.read_sql_query(query, conn)
