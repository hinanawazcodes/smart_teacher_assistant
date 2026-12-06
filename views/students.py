"""Students — add students, import a class list and manage marks."""

import sqlite3

import streamlit as st

from services import student_service
from ui import theme
from ui.feedback import show_error

theme.page_header("groups", "Students", "Add students, import a class list and manage marks.")

tab_list, tab_add, tab_import, tab_results = st.tabs(
    [":material/list: All students", ":material/person_add: Add student",
     ":material/upload_file: Import CSV", ":material/edit_note: Marks"]
)

# ---------- 1. List all students -------------------------------------------
with tab_list:
    students = student_service.get_all_students()
    if students.empty:
        theme.empty_state("groups", "No students yet", "Add a student or import a CSV file to get started.")
    else:
        search = st.text_input(
            "Search", placeholder="Search by roll number, name or class...",
            icon=":material/search:", label_visibility="collapsed",
        )
        shown = students
        if search.strip():
            text = search.strip().lower()
            mask = students.apply(lambda row: text in " ".join(row.astype(str)).lower(), axis=1)
            shown = students[mask]

        st.caption(f"Showing {len(shown)} of {len(students)} students")
        if shown.empty:
            st.info("No students match your search.")
        else:
            st.dataframe(shown, hide_index=True, width="stretch")

        st.download_button(
            "Download students (CSV)",
            students.to_csv(index=False).encode("utf-8"),
            file_name="students.csv",
            mime="text/csv",
            icon=":material/download:",
        )

        with st.expander("Delete a student"):
            st.caption("This also deletes the student's attendance and marks.")
            to_delete = st.selectbox("Student to delete", [""] + students["roll_no"].tolist())
            if to_delete and st.button("Delete student", type="primary", icon=":material/delete:"):
                try:
                    student_service.delete_student(to_delete)
                    st.success(f"Deleted {to_delete}.")
                    st.rerun()
                except Exception as error:
                    show_error("delete_student", error)

# ---------- 2. Add one student ---------------------------------------------
with tab_add:
    with st.form("add_student", clear_on_submit=True):
        col1, col2 = st.columns(2)
        roll_no = col1.text_input("Roll number", placeholder="R009")
        name = col2.text_input("Full name")
        class_name = col1.text_input("Class", value="Grade 8-A")
        email = col2.text_input("Email (optional)")

        if st.form_submit_button("Save student", type="primary", icon=":material/save:"):
            if not roll_no.strip() or not name.strip():
                st.error("Roll number and name are required.")
            else:
                try:
                    student_service.add_student(roll_no, name, class_name, email)
                    st.success(f"Added {name}.")
                except sqlite3.IntegrityError:  # PRIMARY KEY stops duplicates
                    st.error(f"Roll number {roll_no} already exists.")
                except Exception as error:
                    show_error("add_student", error)

# ---------- 3. Import many students from a CSV -----------------------------
with tab_import:
    st.write("Upload a CSV file with these columns: `roll_no`, `name`, `class_name`, `email`")
    csv_file = st.file_uploader("Upload CSV", type="csv", label_visibility="collapsed")

    if csv_file and st.button("Import students", type="primary", icon=":material/upload:"):
        try:
            added = student_service.import_students_from_csv(csv_file)
            st.success(f"Imported {added} new students.")
        except ValueError as error:  # our own readable message about missing columns
            st.error(str(error))
        except Exception as error:
            show_error("import_students_from_csv", error, "We couldn't read that file. Please check it is a valid CSV.")

# ---------- 4. Marks --------------------------------------------------------
with tab_results:
    students = student_service.get_all_students()
    if students.empty:
        theme.empty_state("edit_note", "Add students first", "Marks can be saved once your class list is ready.")
    else:
        st.caption("Saving marks again for the same student and subject **updates** the old marks.")
        with st.form("add_result", clear_on_submit=True):
            col1, col2, col3, col4 = st.columns(4)
            student = col1.selectbox("Student", students["roll_no"] + " - " + students["name"])
            subject = col2.text_input("Subject", value="Math")
            marks = col3.number_input("Marks", min_value=0.0, value=50.0)
            total = col4.number_input("Total marks", min_value=1.0, value=100.0)

            if st.form_submit_button("Save marks", type="primary", icon=":material/save:"):
                roll_no = student.split(" - ")[0]  # "R001 - Ali Raza" -> "R001"
                try:
                    student_service.add_result(roll_no, subject, marks, total)
                    st.success("Marks saved.")
                except ValueError as error:  # our own readable message (e.g. marks above total)
                    st.error(str(error))
                except Exception as error:
                    show_error("add_result", error)

        results = student_service.get_results()
        if results.empty:
            theme.empty_state("grade", "No marks saved yet", "Use the form above to save the first marks.")
        else:
            show = results.drop(columns=["id"])
            st.dataframe(show, hide_index=True, width="stretch")

            st.download_button(
                "Download marks (CSV)",
                show.to_csv(index=False).encode("utf-8"),
                file_name="marks.csv",
                mime="text/csv",
                icon=":material/download:",
            )

            with st.expander("Delete a wrong mark"):
                labels = {
                    f"{row.roll_no} - {row.name} - {row.subject} ({row.marks:g}/{row.total_marks:g})": row.id
                    for row in results.itertuples()
                }
                wrong = st.selectbox("Mark to delete", [""] + list(labels))
                if wrong and st.button("Delete this mark", type="primary", icon=":material/delete:"):
                    try:
                        student_service.delete_result(labels[wrong])
                        st.success("Mark deleted.")
                        st.rerun()
                    except Exception as error:
                        show_error("delete_result", error)

            theme.section("Average percentage of each student")
            st.bar_chart(results.groupby("name")["percentage"].mean(), color="#4F46E5")
