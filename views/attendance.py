"""Attendance — mark daily attendance and see the class report."""

from datetime import date

import streamlit as st

import config
from services import attendance_service
from ui import theme
from ui.feedback import show_error

theme.page_header("fact_check", "Attendance", "Mark daily attendance and see the class report.")

tab_mark, tab_report = st.tabs([":material/edit_calendar: Mark attendance", ":material/bar_chart: Report"])

# ---------- 1. Mark attendance ---------------------------------------------
with tab_mark:
    selected_date = st.date_input("Date", value=date.today()).isoformat()
    sheet = attendance_service.get_attendance_by_date(selected_date)

    if sheet.empty:
        theme.empty_state("groups", "No students yet", "Add students first, then you can mark their attendance.")
    else:
        saved_status = sheet["status"].tolist()  # what is really saved in the database for this date

        # Students not marked yet start as "Present" to save the teacher time
        sheet["status"] = sheet["status"].replace("Not marked", "Present")

        cards_area = st.container()  # filled below, after the table, so the cards follow the table live
        st.caption("Students who are not marked yet start as **Present**. Change the status where needed, then save.")

        # data_editor = a table the teacher can edit, like Excel
        edited = st.data_editor(
            sheet,
            hide_index=True,
            disabled=["roll_no", "name"],  # only the status column can change
            column_config={
                "roll_no": st.column_config.TextColumn("Roll no"),
                "name": st.column_config.TextColumn("Student"),
                "status": st.column_config.SelectboxColumn(
                    "Status", options=config.ATTENDANCE_STATUSES, required=True
                ),
            },
            key=f"sheet_{selected_date}",
            width="stretch",
        )

        # Summary cards: they count what is in the table RIGHT NOW (even before saving)
        counts = edited["status"].value_counts()
        total = len(edited)
        present = int(counts.get("Present", 0))
        with cards_area:
            s1, s2, s3, s4 = st.columns(4)
            with s1:
                theme.stat_card("Present", present, "check_circle", "green", f"out of {total} students")
            with s2:
                theme.stat_card("Absent", int(counts.get("Absent", 0)), "cancel", "red")
            with s3:
                theme.stat_card("Leave", int(counts.get("Leave", 0)), "event_busy", "amber")
            with s4:
                theme.stat_card("Attendance", f"{round(present * 100 / total)}%", "percent", "indigo", "Present today")
            st.write("")

        # Tell the teacher clearly if this is saved or not
        if edited["status"].tolist() == saved_status:
            st.success("This attendance is saved.", icon=":material/check_circle:")
        else:
            st.info("Not saved yet. Click **Save attendance** to keep this.", icon=":material/info:")

        if st.button("Save attendance", type="primary", icon=":material/save:"):
            try:
                statuses = dict(zip(edited["roll_no"], edited["status"]))
                attendance_service.mark_class_attendance(statuses, selected_date)
                st.success(f"Attendance saved for {selected_date}.")
            except Exception as error:
                show_error("mark_class_attendance", error)

# ---------- 2. Report -------------------------------------------------------
with tab_report:
    summary = attendance_service.get_attendance_summary()
    if summary.empty:
        theme.empty_state("bar_chart", "No report yet", "The report appears after you add students and mark attendance.")
    else:
        total_days = summary["total_days"].sum()
        class_pct = round(summary["present_days"].sum() * 100 / total_days, 1) if total_days else 0
        low_count = int(((summary["total_days"] > 0) & (summary["attendance_%"] < config.LOW_ATTENDANCE_LIMIT)).sum())

        m1, m2, m3 = st.columns(3)
        with m1:
            theme.stat_card("Students", len(summary), "groups", "indigo")
        with m2:
            theme.stat_card("Class attendance", f"{class_pct}%" if total_days else "No data", "fact_check", "green")
        with m3:
            theme.stat_card(f"Below {config.LOW_ATTENDANCE_LIMIT}%", low_count, "warning",
                            "red" if low_count else "slate", "Low attendance")

        theme.section("Attendance of each student")
        st.dataframe(summary, hide_index=True, width="stretch")

        st.download_button(
            "Download attendance report (CSV)",
            summary.to_csv(index=False).encode("utf-8"),
            file_name="attendance_report.csv",
            mime="text/csv",
            icon=":material/download:",
        )

        theme.section("Attendance percentage")
        st.bar_chart(summary.set_index("name")["attendance_%"], color="#16A34A")

        low = summary[(summary["total_days"] > 0) & (summary["attendance_%"] < config.LOW_ATTENDANCE_LIMIT)]
        if not low.empty:
            st.warning(
                f"Below {config.LOW_ATTENDANCE_LIMIT}% attendance: " + ", ".join(low["name"]),
                icon=":material/warning:",
            )