
import streamlit as st

st.set_page_config(
    page_title="LearnMate AI Study Planner",
    page_icon="📚",
    layout="wide"
)

st.title("📚 LearnMate AI")
st.subheader("Your Personalized Study Planner")

st.write(
    "Create a study plan based on your learning level, "
    "study time and academic goals."
)

st.divider()

# Student information
st.header("Student Profile")

name = st.text_input("Enter your name")

subject = st.selectbox(
    "Select your subject",
    ["Python", "DBMS", "Mathematics", "English", "AI"]
)

level = st.selectbox(
    "Your knowledge level",
    ["Beginner", "Intermediate", "Advanced"]
)

goal = st.text_input(
    "What do you want to achieve?",
    placeholder="Example: Learn Python loops"
)

hours = st.slider(
    "How many hours can you study today?",
    min_value=1,
    max_value=8,
    value=2
)

weak_topic = st.text_input(
    "Which topic do you find difficult?",
    placeholder="Example: For loops"
)

st.divider()

# Generate study plan
if st.button("✨ Generate My Study Plan"):

    if name.strip() == "" or goal.strip() == "":
        st.warning("Please enter your name and learning goal.")

    else:
        st.success(f"Welcome, {name}!")

        st.header("🎯 Your Personalized Study Plan")

        st.write(f"**Subject:** {subject}")
        st.write(f"**Learning Level:** {level}")
        st.write(f"**Your Goal:** {goal}")

        # Divide study time into sessions
        total_minutes = hours * 60

        if weak_topic.strip():
            weak_minutes = int(total_minutes * 0.4)
            practice_minutes = int(total_minutes * 0.35)
            revision_minutes = total_minutes - weak_minutes - practice_minutes

            st.subheader("Today's Schedule")

            st.write(
                f"1. Learn {weak_topic} – "
                f"{weak_minutes} minutes"
            )

            st.write(
                f"2. Practice {subject} questions – "
                f"{practice_minutes} minutes"
            )

            st.write(
                f"3. Revise important concepts – "
                f"{revision_minutes} minutes"
            )

        else:
            learn_minutes = int(total_minutes * 0.5)
            practice_minutes = int(total_minutes * 0.3)
            revision_minutes = total_minutes - learn_minutes - practice_minutes

            st.subheader("Today's Schedule")

            st.write(
                f"1. Learn new concepts – "
                f"{learn_minutes} minutes"
            )

            st.write(
                f"2. Practice questions – "
                f"{practice_minutes} minutes"
            )

            st.write(
                f"3. Revise what you learned – "
                f"{revision_minutes} minutes"
            )

        st.divider()

        st.subheader("💡 Learning Recommendation")

        if level == "Beginner":
            st.info(
                "Start with basic concepts and simple examples. "
                "Practice step by step."
            )

        elif level == "Intermediate":
            st.info(
                "Focus on problem-solving and practical exercises."
            )

        else:
            st.info(
                "Practice advanced problems and real-world projects."
            )

        st.balloons()
