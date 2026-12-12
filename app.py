
import streamlit as st

from pages.ai_tutor import render_ai_tutor
from pages.quiz_generator import render_quiz_generator
from pages.study_planner import render_study_planner


# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="LearnMate AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# 2. PROFESSIONAL DESIGN
# ==========================================

st.markdown("""
<style>

.stApp {
    background: #f4f7fc;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1250px;
}

[data-testid="stSidebarNav"] {
    display: none;
}

[data-testid="stSidebar"] {
    background: #14213d;
}

[data-testid="stSidebar"] * {
    color: white;
}

[data-testid="stSidebar"] hr {
    border-color: #40516f;
}

h1, h2, h3 {
    color: #172554;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background: white;
    border: 1px solid #e2e8f0;
    border-radius: 16px;
}

.stButton > button {
    border-radius: 9px;
    font-weight: 600;
}

.footer {
    text-align: center;
    color: #64748b;
    padding: 25px;
    font-size: 13px;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# 3. SIDEBAR
# ==========================================

st.sidebar.markdown("# 📚 LearnMate AI")

st.sidebar.caption(
    "YOUR PERSONAL LEARNING COMPANION"
)

st.sidebar.divider()

menu = st.sidebar.radio(
    "MAIN MENU",
    [
        "Home",
        "Study Planner",
        "AI Tutor",
        "Practice Quiz"
    ],
    key="menu"
)

st.sidebar.divider()

st.sidebar.markdown("### 🎯 Learn Every Day")

st.sidebar.write(
    "Plan your preparation, understand concepts "
    "and evaluate your knowledge with AI."
)

st.sidebar.divider()

st.sidebar.caption("LearnMate AI • 2026")


# ==========================================
# 4. HOME DASHBOARD
# ==========================================

if menu == "Home":

    st.markdown(
        "<h1 style='color:#172554;'>Welcome to LearnMate AI 👋</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "### Your Intelligent Personalized Learning Platform"
    )

    st.info(
        "Learn smarter with AI-powered tutoring, "
        "personalized study planning and interactive quizzes."
    )

    st.divider()

    st.markdown("## 🚀 Explore Your Features")

    st.caption(
        "Everything you need to make your learning journey effective."
    )

    col1, col2, col3 = st.columns(3, gap="medium")

    # AI TUTOR CARD

    with col1:

        with st.container(border=True):

            st.markdown("## 🤖")

            st.subheader("AI Tutor")

            st.write(
                "Get instant academic assistance, "
                "understand difficult concepts and "
                "ask follow-up questions with AI."
            )

            st.markdown("---")

            st.markdown("**Personalized AI Assistance**")

            if st.button(
                "Open AI Tutor",
                key="home_tutor",
                use_container_width=True
            ):

                st.session_state.menu = "AI Tutor"
                st.rerun()

    # STUDY PLANNER CARD

    with col2:

        with st.container(border=True):

            st.markdown("## 📅")

            st.subheader("Study Planner")

            st.write(
                "Organize your preparation with a "
                "personalized study schedule based "
                "on your goals and available time."
            )

            st.markdown("---")

            st.markdown("**Smart Study Organization**")

            if st.button(
                "Open Study Planner",
                key="home_planner",
                use_container_width=True
            ):

                st.session_state.menu = "Study Planner"
                st.rerun()

    # PRACTICE QUIZ CARD

    with col3:

        with st.container(border=True):

            st.markdown("## 📝")

            st.subheader("Practice Quiz")

            st.write(
                "Generate AI-powered quizzes, "
                "test your understanding and "
                "learn from answer explanations."
            )

            st.markdown("---")

            st.markdown("**Knowledge Assessment**")

            if st.button(
                "Start Practice Quiz",
                key="home_quiz",
                use_container_width=True
            ):

                st.session_state.menu = "Practice Quiz"
                st.rerun()

    st.markdown(" ")

    st.divider()

    # LEARNING PROCESS

    st.markdown("## 💡 How LearnMate AI Works")

    step1, step2, step3 = st.columns(3)

    with step1:

        st.markdown("### 01. Learn")

        st.write(
            "Understand concepts using your AI Tutor."
        )

    with step2:

        st.markdown("### 02. Plan")

        st.write(
            "Organize your preparation with Study Planner."
        )

    with step3:

        st.markdown("### 03. Practice")

        st.write(
            "Evaluate your knowledge through Practice Quiz."
        )

    st.divider()

    st.markdown(
        """
        <div class="footer">
            <b>LearnMate AI</b><br>
            Personalized Learning Platform<br>
            Learn • Practice • Improve 🚀
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# 5. STUDY PLANNER
# ==========================================

elif menu == "Study Planner":

    render_study_planner()


# ==========================================
# 6. AI TUTOR
# ==========================================

elif menu == "AI Tutor":

    render_ai_tutor()


# ==========================================
# 7. PRACTICE QUIZ
# ==========================================

elif menu == "Practice Quiz":

    render_quiz_generator()


# ==========================================
# 8. FOOTER
# ==========================================

if menu != "Home":

    st.divider()

    st.caption(
        "LearnMate AI | Personalized Learning Platform"
    )
