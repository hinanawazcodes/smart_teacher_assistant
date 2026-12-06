"""
Smart Teacher Assistant — entry file (the app starts here)
Run with:   streamlit run Home.py

This ONE file does everything for the first screen:
    1. page settings and the shared design
    2. the sidebar menu (navigation)
    3. the clean Home page (welcome + 3 key numbers + feature cards)
Every other page lives in the  views/  folder.
The detailed numbers and charts are on the Dashboard page.
"""

from datetime import date, datetime
from html import escape

import streamlit as st

import config
from services import analytics_service, attendance_service, student_service
from services.database import create_tables
from services.llm import is_api_key_set
from services.sample_data import load_sample_data
from ui import theme
from ui.feedback import show_error

st.set_page_config(page_title=theme.APP_NAME, page_icon=":material/school:", layout="wide")
create_tables()
theme.inject_css()
st.logo(str(config.APP_DIR / "ui" / "assets" / "logo.svg"), size="large")

# ---------------------------------------------------------------------------
# Extra design that only the Home page needs
# ---------------------------------------------------------------------------
HOME_CSS = """
<style>
.hero {position: relative; overflow: hidden; border-radius: 22px; padding: 34px 38px; color: #fff;
       background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
       box-shadow: 0 14px 30px rgba(79, 70, 229, .28);}
.hero::before {content: ""; position: absolute; right: -60px; top: -80px; width: 280px; height: 280px;
               border-radius: 50%; background: rgba(255, 255, 255, .10);}
.hero::after {content: ""; position: absolute; right: 120px; bottom: -110px; width: 220px; height: 220px;
              border-radius: 50%; background: rgba(255, 255, 255, .07);}
.hero > * {position: relative; z-index: 1;}
.hero .hello {font-size: .95rem; font-weight: 600; opacity: .85; margin: 0 0 6px 0;}
.hero h1 {margin: 0; padding: 0; color: #fff; font-size: 2.1rem; font-weight: 800; letter-spacing: -.02em;}
.hero p.lead {margin: 10px 0 18px 0; max-width: 560px; font-size: 1.02rem; line-height: 1.55; opacity: .92;}
.hero .chip {display: inline-flex; align-items: center; gap: 6px; margin-right: 8px; padding: 6px 13px;
             border-radius: 999px; font-size: .8rem; font-weight: 600; background: rgba(255, 255, 255, .16);
             border: 1px solid rgba(255, 255, 255, .25);}
.hero .chip .dot {width: 8px; height: 8px; border-radius: 50%; display: inline-block;}
.hero .chip .dot.on {background: #4ADE80;} .hero .chip .dot.off {background: #FCA5A5;}

.st-key-start_here {background: #EEF2FF; border: 1.5px solid #C7D2FE; border-radius: 16px; padding: 1rem 1.3rem;}
.st-key-start_here p {margin: 0;}
[class*="st-key-feature_"] {transition: box-shadow .15s ease, transform .15s ease, border-color .15s ease;
                            background: #fff;}
[class*="st-key-feature_"]:hover {box-shadow: 0 10px 24px rgba(15, 23, 42, .09); transform: translateY(-2px);
                                  border-color: #C7D2FE;}
.feature-icon {width: 48px; height: 48px; border-radius: 14px; display: flex; align-items: center;
               justify-content: center; margin-bottom: 12px;}
.feature-icon span {font-size: 26px;}
.feature-title {font-size: 1.05rem; font-weight: 700; color: #0F172A; margin-bottom: 4px;}
.feature-text {font-size: .9rem; color: #64748B; line-height: 1.5; min-height: 2.8em; margin-bottom: 16px;}
</style>
"""

# (soft background, strong colour) for each feature icon
TONES = {
    "indigo": ("#EEF2FF", "#4F46E5"),
    "green": ("#DCFCE7", "#16A34A"),
    "sky": ("#E0F2FE", "#0284C7"),
    "amber": ("#FEF3C7", "#D97706"),
    "rose": ("#FFE4E6", "#E11D48"),
    "violet": ("#EDE9FE", "#7C3AED"),
}


def greeting():
    """Good morning / afternoon / evening, from the computer's clock."""
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


# ---------------------------------------------------------------------------
# The Home page
# ---------------------------------------------------------------------------
def home_page():
    st.markdown(HOME_CSS, unsafe_allow_html=True)

    # ---------- 1. Welcome banner ----------
    ai_on = is_api_key_set()
    status = (
        '<span class="chip"><span class="dot on"></span>AI connected</span>'
        if ai_on
        else '<span class="chip"><span class="dot off"></span>AI not connected</span>'
    )
    today_text = date.today().strftime("%A, %d %B %Y")
    st.markdown(
        f"""
        <div class="hero">
          <p class="hello">{greeting()} 👋</p>
          <h1>Welcome to {escape(theme.APP_NAME)}</h1>
          <p class="lead">Manage your students and attendance, create quizzes and assignments with AI,
             and get quick answers about your class, all in one place.</p>
          <span class="chip">{today_text}</span>{status}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---------- 2. Start here: load the demo class (only while the app has no students) ----------
    try:
        students = student_service.get_all_students()
    except Exception as error:
        show_error("home_page_students", error, "We couldn't load your class. Please try again.")
        students = None

    if students is not None and students.empty:
        st.write("")
        with st.container(border=True, key="start_here"):
            left, right = st.columns([3, 1.3], vertical_alignment="center")
            left.markdown(
                "**👋 First time here? Start with the demo class.**  \n"
                "Load 8 demo students with marks and 5 days of attendance, so you can try every page right away."
            )
            if right.button("Load sample class data", type="primary", icon=":material/science:", width="stretch"):
                try:
                    added = load_sample_data()
                    st.success(f"Added {added} students with marks and 5 days of attendance.")
                    st.rerun()
                except Exception as error:
                    show_error("load_sample_data", error)

    # ---------- 3. Today at a glance (only 3 numbers; hidden until there are students) ----------
    if students is not None and not students.empty:
        theme.section("Today at a glance")
        try:
            today_sheet = attendance_service.get_attendance_by_date(date.today().isoformat())
            present = int((today_sheet["status"] == "Present").sum())
            marked = int((today_sheet["status"] != "Not marked").sum())
            summary = analytics_service.get_class_summary(analytics_service.get_student_overview())

            c1, c2, c3 = st.columns(3)
            with c1:
                theme.stat_card("Students", len(students), "groups", "indigo", "In your class")
            with c2:
                if marked:
                    theme.stat_card("Present today", f"{present} / {len(students)}", "how_to_reg", "green",
                                    f"{marked} marked so far")
                else:
                    theme.stat_card("Present today", "Not marked", "how_to_reg", "amber", "Attendance not taken yet")
            with c3:
                at_risk = summary["at_risk"]
                theme.stat_card("Need extra help", at_risk, "warning", "red" if at_risk else "slate",
                                "At-risk students" if at_risk else "No student at risk")
        except Exception as error:
            show_error("home_page_numbers", error, "We couldn't load today's numbers. Please try again.")

    # ---------- 4. Feature cards ----------
    theme.section("What would you like to do?")
    features = [
        ("students", students_page, "groups", "indigo", "Students",
         "Add students, import a class list and manage marks."),
        ("attendance", attendance_page, "fact_check", "green", "Attendance",
         "Mark Present or Absent and see the class report."),
        ("quiz", quiz_page, "quiz", "violet", "Quiz Generator",
         "Create a multiple-choice quiz on any topic in seconds."),
        ("assignment", assignment_page, "assignment", "amber", "Assignment Generator",
         "Write assignments with tasks and a marking rubric."),
        ("notes", notes_page, "menu_book", "sky", "Class Notes",
         "Upload your notes so the AI can answer from them."),
        ("assistant", assistant_page, "smart_toy", "rose", "AI Assistant",
         "Ask about attendance, marks and students in plain English."),
    ]
    for row_start in range(0, len(features), 3):
        columns = st.columns(3)
        for column, (key, page, icon, tone, title, text) in zip(columns, features[row_start:row_start + 3]):
            soft, strong = TONES[tone]
            with column:
                with st.container(border=True, key=f"feature_{key}"):
                    st.markdown(
                        f"""
                        <div class="feature-icon" style="background:{soft};color:{strong}">
                          <span class="material-symbols-rounded">{icon}</span></div>
                        <div class="feature-title">{escape(title)}</div>
                        <div class="feature-text">{escape(text)}</div>
                        """,
                        unsafe_allow_html=True,
                    )
                    st.page_link(page, label="Open", icon=":material/arrow_forward:", width="stretch")

    # ---------- 5. Link to the detailed Dashboard ----------
    st.write("")
    with st.container(border=True):
        left, right = st.columns([3, 1], vertical_alignment="center")
        left.markdown("**Want the full picture?**  \nSee charts, top students and the at-risk list on the Dashboard.")
        right.page_link(dashboard_page, label="Open Dashboard", icon=":material/dashboard:", width="stretch")


# ---------------------------------------------------------------------------
# Sidebar menu
# ---------------------------------------------------------------------------
home = st.Page(home_page, title="Home", icon=":material/home:", url_path="home", default=True)
dashboard_page = st.Page("views/dashboard.py", title="Dashboard", icon=":material/dashboard:")
students_page = st.Page("views/students.py", title="Students", icon=":material/groups:")
attendance_page = st.Page("views/attendance.py", title="Attendance", icon=":material/fact_check:")
quiz_page = st.Page("views/quiz_generator.py", title="Quiz Generator", icon=":material/quiz:")
assignment_page = st.Page("views/assignment_generator.py", title="Assignment Generator", icon=":material/assignment:")
notes_page = st.Page("views/class_notes.py", title="Class Notes", icon=":material/menu_book:")
assistant_page = st.Page("views/ai_assistant.py", title="AI Assistant", icon=":material/smart_toy:")

pages = {
    "Overview": [home, dashboard_page],
    "Classroom": [students_page, attendance_page],
    "AI Tools": [quiz_page, assignment_page, notes_page, assistant_page],
}

navigation = st.navigation(pages)
theme.sidebar_footer()
navigation.run()