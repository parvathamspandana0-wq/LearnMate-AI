
import streamlit as st

st.title("🤖 LearnMate AI Tutor")

st.write(
    "Learn difficult topics through simple explanations "
    "and examples."
)

st.divider()

# Student inputs
st.header("Ask Your Question")

subject = st.selectbox(
    "Choose your subject",
    ["Python", "DBMS", "Mathematics", "AI", "English"]
)

level = st.selectbox(
    "Your learning level",
    ["Beginner", "Intermediate", "Advanced"]
)

topic = st.text_input(
    "Enter the topic you find difficult",
    placeholder="Example: Python for loop"
)

if st.button("Explain This Topic"):

    if topic.strip() == "":
        st.warning("Please enter a topic first.")

    else:
        st.success("Your explanation is ready!")

        st.subheader("📖 Simple Explanation")

        if "loop" in topic.lower():

            st.write(
                "A loop is used to repeat a block of "
                "code multiple times."
            )

            st.code(
                "for i in range(5):\n"
                "    print(i)",
                language="python"
            )

            st.write(
                "This program prints numbers from 0 to 4."
            )

        elif "variable" in topic.lower():

            st.write(
                "A variable is a name used to store "
                "a value in a program."
            )

            st.code(
                'name = "Spandana"\n'
                'age = 18',
                language="python"
            )

        else:

            st.write(
                f"You are learning {topic} in {subject}."
            )

            st.write(
                "Start by understanding the basic "
                "definition, then study an example "
                "and practise a question."
            )

        st.divider()

        st.subheader("🎯 Learning Recommendation")

        if level == "Beginner":
            st.info(
                "Learn the basic definition first. "
                "Then practise with simple examples."
            )

        elif level == "Intermediate":
            st.info(
                "Try solving practical problems "
                "related to this topic."
            )

        else:
            st.info(
                "Explore advanced concepts and "
                "build a small project."
            )
