
import streamlit as st
import time

from google import genai
from google.genai import types, errors


MODEL = "gemini-3.8-flash"


def render_ai_tutor():

    # ==========================================
    # 1. PAGE TITLE
    # ==========================================

    st.header("🤖 LearnMate AI Tutor")

    st.write(
        "Your personal AI learning assistant. "
        "Ask questions, understand concepts and improve your skills."
    )

    st.divider()

    # ==========================================
    # 2. GEMINI API CONNECTION
    # ==========================================

    try:
        api_key = st.secrets.get("GEMINI_API_KEY")

        if not api_key:
            st.error(
                "Gemini API key is missing. "
                "Please check .streamlit/secrets.toml."
            )
            return

        client = genai.Client(api_key=api_key)

    except Exception as e:
        st.error("Unable to initialize Gemini.")
        st.caption(str(e))
        return

    # ==========================================
    # 3. STUDENT LEARNING SETTINGS
    # ==========================================

    st.sidebar.subheader("🎓 AI Tutor Settings")

    level = st.sidebar.selectbox(
        "Your Learning Level",
        ["Beginner", "Intermediate", "Advanced"],
        key="tutor_level"
    )

    language = st.sidebar.selectbox(
        "Explanation Language",
        ["English", "Simple English", "Telugu", "Hindi"],
        key="tutor_language"
    )

    answer_style = st.sidebar.selectbox(
        "Explanation Style",
        [
            "Simple Explanation",
            "Step-by-Step Explanation",
            "Detailed Explanation",
            "Exam Preparation"
        ],
        key="tutor_answer_style"
    )

    st.sidebar.info(
        "LearnMate AI adapts its explanations "
        "according to your learning preferences."
    )

    # ==========================================
    # 4. CHAT SESSION
    # ==========================================

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # ==========================================
    # 5. GEMINI AI TUTOR FUNCTION
    # ==========================================

    def ask_gemini(question, history):

        system_instruction = f"""
You are LearnMate AI, a helpful and intelligent academic tutor.

Your purpose is to help students understand academic subjects
and improve their knowledge.

STUDENT LEVEL: {level}
LANGUAGE: {language}
EXPLANATION STYLE: {answer_style}

YOUR RESPONSIBILITIES:

1. Answer academic questions from different subjects.
2. Do not restrict yourself to prepared lessons.
3. Explain concepts according to the student's level.
4. Use clear and understandable language.
5. Give definitions before detailed explanations.
6. Explain difficult concepts step by step.
7. Give practical examples wherever useful.
8. For programming, provide working code and explain it.
9. For mathematics, show calculations step by step.
10. For engineering, explain practical applications.
11. Provide exam-oriented points when requested.
12. Answer follow-up questions using conversation history.
13. Generate practice questions when requested.
14. Correct student mistakes politely and explain why.
15. Never invent information when uncertain.

Keep answers organized with suitable headings,
examples and bullet points.

Your goal is to make learning easier and more effective.
"""

        contents = []

        # Keep the latest 20 messages for context.
        recent_history = history[-20:]

        for message in recent_history:

            role = (
                "user"
                if message["role"] == "user"
                else "model"
            )

            contents.append(
                types.Content(
                    role=role,
                    parts=[
                        types.Part.from_text(
                            text=message["content"]
                        )
                    ]
                )
            )

        # Add the current question.
        contents.append(
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(text=question)
                ]
            )
        )

        # Retry temporary API errors up to three times.
        for attempt in range(3):

            try:

                response = client.models.generate_content(
                    model=MODEL,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        max_output_tokens=3000
                    )
                )

                if response.text:
                    return response.text

                raise RuntimeError(
                    "Gemini returned an empty response."
                )

            except errors.APIError as e:

                if e.code in [429, 500, 503] and attempt < 2:

                    wait_time = 2 ** (attempt + 1)
                    time.sleep(wait_time)

                else:
                    raise

        raise RuntimeError(
            "Unable to generate an answer after retries."
        )

    # ==========================================
    # 6. DISPLAY CHAT HISTORY
    # ==========================================

    st.subheader("💬 Chat with Your AI Tutor")

    if not st.session_state.messages:

        st.info(
            "👋 Welcome! Ask me any academic question "
            "to start learning."
        )

        st.markdown("### Example questions")

        st.markdown(
            """
            - Explain Python loops with examples.
            - What is DBMS?
            - Explain three-tier schema architecture.
            - Explain structures in C.
            - Explain differential equations.
            - What is artificial intelligence?
            """
        )

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # ==========================================
    # 7. STUDENT QUESTION INPUT
    # ==========================================

    question = st.chat_input(
        "Ask any academic question..."
    )

    if question:

        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):

            with st.spinner(
                "🤖 LearnMate AI is preparing your answer..."
            ):

                try:

                    answer = ask_gemini(
                        question,
                        st.session_state.messages
                    )

                    st.markdown(answer)

                    # Save successful conversation.
                    st.session_state.messages.append({
                        "role": "user",
                        "content": question
                    })

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })

                except errors.APIError as e:

                    st.error(
                        f"Gemini API error: {e.message}"
                    )

                    if e.code == 429:

                        st.warning(
                            "Request limit reached. "
                            "Please wait before trying again."
                        )

                    elif e.code in [500, 503]:

                        st.warning(
                            "Gemini is temporarily unavailable. "
                            "Please try again later."
                        )

                    elif e.code in [401, 403]:

                        st.warning(
                            "Please check your API key and "
                            "Gemini API access."
                        )

                except Exception as e:

                    st.error(
                        "Something went wrong while generating "
                        "your answer."
                    )

                    st.caption(str(e))

    # ==========================================
    # 8. CLEAR CONVERSATION
    # ==========================================

    st.divider()

    col1, col2 = st.columns([1, 4])

    with col1:

        if st.button(
            "🗑️ Clear Chat",
            use_container_width=True
        ):

            st.session_state.messages = []
            st.rerun()

    with col2:

        st.caption(
            "Your conversation is maintained during this session. "
            "It is not yet saved permanently."
        )

    # ==========================================
    # 9. FOOTER
    # ==========================================

    st.divider()

    st.caption(
        "LearnMate AI | Powered by Google Gemini | "
        "Personalized Academic Learning Assistant"
    )


# ==========================================
# 10. RUN AS A STANDALONE PAGE
# ==========================================

if __name__ == "__main__":

    st.set_page_config(
        page_title="LearnMate AI Tutor",
        page_icon="🤖",
        layout="wide"
    )

    render_ai_tutor()
