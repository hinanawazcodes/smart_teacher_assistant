"""
sample_data.py — demo data in one click
---------------------------------------
Adds 8 students (from data/sample_students.csv), their marks
in 3 subjects, and 5 days of attendance, so the class can try
every feature without typing everything by hand.
"""

import random
from datetime import date, timedelta

import config
from services.attendance_service import mark_attendance
from services.student_service import add_result, get_all_students, import_students_from_csv

SUBJECTS = ["Math", "Science", "English"]


def load_sample_data():
    """Returns how many students were added (0 if already loaded)."""
    added = import_students_from_csv(config.SAMPLE_STUDENTS_CSV)
    if added == 0:
        return 0

    random.seed(42)  # same "random" numbers every time -> same demo for everyone
    roll_numbers = get_all_students()["roll_no"].tolist()

    # Marks
    for roll_no in roll_numbers:
        for subject in SUBJECTS:
            add_result(roll_no, subject, marks=random.randint(35, 98))

    # Attendance for today and the 4 days before
    for days_ago in range(5):
        day = (date.today() - timedelta(days=days_ago)).isoformat()
        for roll_no in roll_numbers:
            status = random.choices(["Present", "Absent", "Leave"], weights=[8, 1.5, 0.5])[0]
            mark_attendance(roll_no, status, day)

    # Two students absent today, so "Who was absent today?" has an answer
    mark_attendance("R003", "Absent")
    mark_attendance("R007", "Absent")

    return added
