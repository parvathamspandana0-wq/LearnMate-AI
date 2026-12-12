
import streamlit as st


# ==========================================
# HELPER: READ CORRECT ANSWER
# ==========================================

def get_correct_answer(question):

    # Current Quiz Generator format: dictionary
    if isinstance(question, dict):
        return question.get("correct_answer")

    # Backward compatibility with older tuple/list format
    if isinstance(question, (list, tuple)) and len(question) > 2:
        return question[2]

    return None


# ==========================================
# MAIN STUDY PLANNER
# ==========================================

def render_study_planner():

    st.header("📅 Smart Study Planner")

    st.write(
        "Create a personalized study schedule based on "
        "your learning goals, knowledge level and quiz performance."
    )

    st.divider()

    # ==========================================
    # 1. CHECK QUIZ PERFORMANCE
    # ==========================================

    quiz_available = False
    quiz_score = 0
    quiz_percentage = 0
    quiz_subject = ""
    questions = []

    stored_questions = st.session_state.get("quiz_questions", [])
    stored_answers = st.session_state.get("quiz_answers", [])

    if (
        st.session_state.get("quiz_submitted", False)
        and isinstance(stored_questions, list)
        and isinstance(stored_answers, list)
        and len(stored_questions) > 0
        and len(stored_questions) == len(stored_answers)
    ):

        questions = stored_questions

        quiz_subject = st.session_state.get(
            "quiz_subject", ""
        )

        valid_result = True

        for index, question in enumerate(questions):

            correct_answer = get_correct_answer(question)

            if correct_answer is None:
                valid_result = False
                break

            if stored_answers[index] == correct_answer:
                quiz_score += 1

        if valid_result:

            quiz_available = True

            quiz_percentage = round(
                (quiz_score / len(questions)) * 100
            )

        else:

            quiz_score = 0

    # ==========================================
    # 2. DISPLAY QUIZ PERFORMANCE
    # ==========================================

    st.subheader("📊 Latest Quiz Performance")

    if quiz_available:

        col1, col2, col3 = st.columns(3)

        col1.metric("Subject", quiz_subject)

        col2.metric(
            "Quiz Score",
            f"{quiz_score}/{len(questions)}"
        )

        col3.metric(
            "Percentage",
            f"{quiz_percentage}%"
        )

        st.progress(quiz_percentage / 100)

        if quiz_percentage >= 80:

            st.success(
                "Excellent performance! Focus on advanced "
                "practice and challenging topics."
            )

        elif quiz_percentage >= 60:

            st.info(
                "Good progress! Revise mistakes and practise "
                "the concepts you find difficult."
            )

        else:

            st.warning(
                "More practice is recommended. Focus on "
                "understanding fundamental concepts."
            )

    else:

        st.info(
            "No completed quiz result found. Complete a quiz "
            "in Practice Quiz to receive performance-based "
            "recommendations here."
        )

    st.divider()

    # ==========================================
    # 3. STUDENT PROFILE
    # ==========================================

    st.subheader("👩‍🎓 Your Learning Profile")

    col1, col2 = st.columns(2)

    with col1:

        name = st.text_input(
            "Your Name",
            placeholder="Enter your name",
            key="planner_name"
        )

        subject = st.selectbox(
            "Select Subject",
            [
                "Python",
                "DBMS",
                "Mathematics",
                "English",
                "AI"
            ],
            key="planner_subject"
        )

        level = st.selectbox(
            "Your Learning Level",
            [
                "Beginner",
                "Intermediate",
                "Advanced"
            ],
            key="planner_level"
        )

    with col2:

        goal = st.text_input(
            "Your Learning Goal",
            placeholder="Example: Learn Python loops",
            key="planner_goal"
        )

        weak_topic = st.text_input(
            "Difficult Topic (Optional)",
            placeholder="Example: Python for loops",
            key="planner_weak_topic"
        )

        hours = st.slider(
            "Daily Study Time",
            min_value=1,
            max_value=8,
            value=2,
            step=1,
            key="planner_hours"
        )

    st.divider()

    # ==========================================
    # 4. GENERATE STUDY PLAN
    # ==========================================

    if st.button(
        "✨ Generate My Study Plan",
        type="primary",
        use_container_width=True,
        key="generate_study_plan"
    ):

        if not name.strip() or not goal.strip():

            st.warning(
                "Please enter your name and learning goal."
            )

        else:

            # Check whether quiz belongs to selected subject

            use_quiz_result = (
                quiz_available
                and quiz_subject.strip().lower()
                == subject.strip().lower()
            )

            total_minutes = hours * 60

            # ======================================
            # 5. PERSONALIZED TIME DISTRIBUTION
            # ======================================

            if use_quiz_result:

                if quiz_percentage < 60:

                    learn_percent = 50
                    practice_percent = 30

                    recommendation = (
                        "Your quiz score indicates that you "
                        "should focus more on fundamental concepts."
                    )

                elif quiz_percentage < 80:

                    learn_percent = 30
                    practice_percent = 40

                    recommendation = (
                        "You are progressing well. Focus on "
                        "practice and correcting mistakes."
                    )

                else:

                    learn_percent = 25
                    practice_percent = 50

                    recommendation = (
                        "Excellent work! Challenge yourself "
                        "with advanced questions and practical tasks."
                    )

            else:

                if level == "Beginner":

                    learn_percent = 50
                    practice_percent = 30

                elif level == "Intermediate":

                    learn_percent = 35
                    practice_percent = 40

                else:

                    learn_percent = 25
                    practice_percent = 50

                recommendation = (
                    "Your schedule is based on your selected "
                    "learning level and study preferences."
                )

            learn_minutes = int(
                total_minutes * learn_percent / 100
            )

            practice_minutes = int(
                total_minutes * practice_percent / 100
            )

            revision_minutes = (
                total_minutes
                - learn_minutes
                - practice_minutes
            )

            # ======================================
            # 6. DISPLAY PERSONALIZED PLAN
            # ======================================

            st.divider()

            st.header(
                f"🎯 Personalized Study Plan for {name.strip()}"
            )

            col1, col2, col3 = st.columns(3)

            col1.metric("Subject", subject)

            col2.metric("Learning Level", level)

            col3.metric(
                "Total Study Time",
                f"{hours} Hours"
            )

            st.write("**Your Goal:**", goal)

            if weak_topic.strip():

                st.write(
                    "**Focus Topic:**",
                    weak_topic
                )

            # ======================================
            # 7. QUIZ-BASED ANALYSIS
            # ======================================

            if use_quiz_result:

                st.subheader("📈 Quiz-Based Analysis")

                st.write(
                    f"Your latest {subject} quiz score: "
                    f"{quiz_score}/{len(questions)} "
                    f"({quiz_percentage}%)."
                )

                st.info(recommendation)

            else:

                st.info(recommendation)

                if quiz_available:

                    st.caption(
                        "Your latest quiz belongs to a different "
                        "subject, so it was not used for this plan."
                    )

            # ======================================
            # 8. DAILY STUDY SCHEDULE
            # ======================================

            st.divider()

            st.subheader("🗓️ Your Daily Study Schedule")

            topic = (
                weak_topic.strip()
                if weak_topic.strip()
                else goal.strip()
            )

            schedule = [
                {
                    "time": "Session 1",
                    "title": f"Learn {topic}",
                    "minutes": learn_minutes,
                    "description": (
                        "Understand concepts, study definitions "
                        "and learn examples."
                    )
                },
                {
                    "time": "Session 2",
                    "title": f"Practice {subject}",
                    "minutes": practice_minutes,
                    "description": (
                        "Solve exercises, answer questions "
                        "and apply what you learned."
                    )
                },
                {
                    "time": "Session 3",
                    "title": "Revision and Self-Assessment",
                    "minutes": revision_minutes,
                    "description": (
                        "Review important concepts and identify "
                        "areas for improvement."
                    )
                }
            ]

            for item in schedule:

                with st.container(border=True):

                    col1, col2 = st.columns([3, 1])

                    with col1:

                        st.markdown(
                            f"**{item['time']} — {item['title']}**"
                        )

                        st.caption(
                            item["description"]
                        )

                    with col2:

                        st.metric(
                            "Duration",
                            f"{item['minutes']} min"
                        )

            # ======================================
            # 9. LEARNING RECOMMENDATIONS
            # ======================================

            st.divider()

            st.subheader(
                "💡 Personalized Learning Recommendations"
            )

            if level == "Beginner":

                st.write(
                    "- Start with basic concepts.\n"
                    "- Understand simple examples.\n"
                    "- Practise step by step."
                )

            elif level == "Intermediate":

                st.write(
                    "- Focus on problem-solving.\n"
                    "- Practise practical exercises.\n"
                    "- Improve your conceptual understanding."
                )

            else:

                st.write(
                    "- Solve advanced problems.\n"
                    "- Build practical projects.\n"
                    "- Explore real-world applications."
                )

            # ======================================
            # 10. PERFORMANCE-BASED ADVICE
            # ======================================

            if use_quiz_result:

                st.subheader(
                    "🤖 Performance-Based Advice"
                )

                if quiz_percentage < 60:

                    st.write(
                        "Revise the fundamentals and take "
                        "another quiz after practising."
                    )

                elif quiz_percentage < 80:

                    st.write(
                        "Review incorrect answers and practise "
                        "similar questions."
                    )

                else:

                    st.write(
                        "Try a more challenging quiz and apply "
                        "your knowledge in a small project."
                    )

            # ======================================
            # 11. COMPLETION
            # ======================================

            st.divider()

            st.success(
                "Your personalized study plan is ready! "
                "Follow your schedule consistently."
            )

            st.balloons()
