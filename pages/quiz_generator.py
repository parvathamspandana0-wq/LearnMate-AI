import json
import random
import re
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

import streamlit as st

MODEL = "gemini-3.8-flash"
QUIZ_SIZE = 5
POOL_TARGET = 10
DATABASE_PATH = Path(__file__).resolve().parent.parent / "learnmate_quiz_cache.db"


@st.cache_resource(show_spinner=False)
def get_gemini_client(api_key):
    """Create one reusable Gemini client."""
    from google import genai
    return genai.Client(api_key=api_key)


def get_database_connection():
    """Open the persistent local question cache."""
    connection = sqlite3.connect(DATABASE_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=15000")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS quiz_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            question TEXT NOT NULL,
            options_json TEXT NOT NULL,
            correct_answer TEXT NOT NULL,
            why_correct TEXT NOT NULL,
            example TEXT NOT NULL,
            remember_tip TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            used_at TIMESTAMP,
            UNIQUE(subject, difficulty, question)
        )
        """
    )
    connection.commit()
    return connection


def get_unused_questions(subject, difficulty, limit):
    """Read unused questions from SQLite without contacting Gemini."""
    with closing(get_database_connection()) as connection:
        rows = connection.execute(
            """
            SELECT question, options_json, correct_answer,
                   why_correct, example, remember_tip
            FROM quiz_questions
            WHERE subject = ? AND difficulty = ? AND used_at IS NULL
            ORDER BY id
            LIMIT ?
            """,
            (subject, difficulty, limit),
        ).fetchall()

    return [
        {
            "question": row["question"],
            "options": json.loads(row["options_json"]),
            "correct_answer": row["correct_answer"],
            "why_correct": row["why_correct"],
            "example": row["example"],
            "remember_tip": row["remember_tip"],
        }
        for row in rows
    ]


def save_questions(subject, difficulty, questions):
    """Save newly generated questions; duplicates are ignored."""
    with closing(get_database_connection()) as connection:
        for item in questions:
            connection.execute(
                """
                INSERT OR IGNORE INTO quiz_questions (
                    subject, difficulty, question, options_json,
                    correct_answer, why_correct, example, remember_tip
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    subject,
                    difficulty,
                    item["question"],
                    json.dumps(item["options"], ensure_ascii=False),
                    item["correct_answer"],
                    item["why_correct"],
                    item["example"],
                    item["remember_tip"],
                ),
            )
        connection.commit()


def mark_questions_used(subject, difficulty, questions):
    """Mark displayed questions so the next quiz can use different ones."""
    with closing(get_database_connection()) as connection:
        for item in questions:
            connection.execute(
                """
                UPDATE quiz_questions
                SET used_at = CURRENT_TIMESTAMP
                WHERE subject = ? AND difficulty = ? AND question = ?
                """,
                (subject, difficulty, item["question"]),
            )
        connection.commit()


def generate_gemini_question_batch(subject, difficulty, number_to_generate):
    """
    Generate questions AND their explanations in one Gemini request.
    The app stores the result so later quizzes can be loaded from SQLite.
    """
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY was not found. Check your existing "
            ".streamlit/secrets.toml file."
        )

    client = get_gemini_client(api_key)
    prompt = f"""
Create exactly {number_to_generate} original multiple-choice questions
for the subject {subject}, at {difficulty} difficulty, for a college beginner.

Return ONLY valid JSON in this exact structure:
{{
  "questions": [
    {{
      "question": "Clear question",
      "options": ["Option 1", "Option 2", "Option 3", "Option 4"],
      "correct_answer": "Exact text of one option",
      "why_correct": "Explain why the answer is correct in 2-3 simple sentences.",
      "example": "Give one short practical example.",
      "remember_tip": "Give one short revision tip."
    }}
  ]
}}

Rules:
- Exactly {number_to_generate} questions.
- Exactly four distinct options per question.
- Exactly one correct answer; it must exactly match one option.
- Keep questions accurate, unambiguous and appropriate for the selected difficulty.
- Do not repeat the same question in this batch.
- Explanations must be clear, useful and beginner-friendly.
- Do not include markdown fences or text outside the JSON.
"""

    from google.genai import types

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            max_output_tokens=min(6000, max(1800, number_to_generate * 430)),
            temperature=0.5,
        ),
    )

    response_text = getattr(response, "text", None)
    if not response_text or not response_text.strip():
        raise ValueError("Gemini returned an empty response. Please try again.")

    cleaned = response_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    data = json.loads(cleaned)
    generated = data.get("questions", [])

    if not isinstance(generated, list) or len(generated) != number_to_generate:
        raise ValueError(
            f"Gemini returned {len(generated) if isinstance(generated, list) else 0} "
            f"questions instead of {number_to_generate}. Please try again."
        )

    validated = []
    for index, item in enumerate(generated, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Question {index} has an invalid format.")

        question = str(item.get("question", "")).strip()
        options = item.get("options", [])
        correct = str(item.get("correct_answer", "")).strip()
        why = str(item.get("why_correct", "")).strip()
        example = str(item.get("example", "")).strip()
        tip = str(item.get("remember_tip", "")).strip()

        if not question or not isinstance(options, list) or len(options) != 4:
            raise ValueError(f"Question {index} is missing its question or four options.")

        options = [str(option).strip() for option in options]
        if len(set(options)) != 4 or any(not option for option in options):
            raise ValueError(f"Question {index} must have four different non-empty options.")
        if correct not in options:
            raise ValueError(f"Question {index} has a correct answer outside its options.")
        if not why or not example or not tip:
            raise ValueError(f"Question {index} is missing its learning explanation.")

        validated.append(
            {
                "question": question,
                "options": options,
                "correct_answer": correct,
                "why_correct": why,
                "example": example,
                "remember_tip": tip,
            }
        )

    return validated


def get_quiz_questions(subject, difficulty):
    """
    Prefer saved unused questions. If the pool is low, top it up with Gemini.
    One Gemini call creates questions and explanations together.
    """
    cached = get_unused_questions(subject, difficulty, POOL_TARGET)

    if len(cached) >= QUIZ_SIZE:
        selected = cached[:QUIZ_SIZE]
        mark_questions_used(subject, difficulty, selected)
        return selected, "SQLite question cache", ""

    missing_to_target = max(QUIZ_SIZE - len(cached), POOL_TARGET - len(cached))
    generated = generate_gemini_question_batch(
        subject, difficulty, missing_to_target
    )
    save_questions(subject, difficulty, generated)

    # Re-read from SQLite so duplicate questions are filtered consistently.
    available = get_unused_questions(subject, difficulty, POOL_TARGET)
    if len(available) < QUIZ_SIZE:
        raise ValueError(
            "Not enough new questions were saved. Please click Generate Quiz again."
        )

    selected = available[:QUIZ_SIZE]
    mark_questions_used(subject, difficulty, selected)
    return selected, "Gemini AI + SQLite cache", ""


quiz_data = {
        "Python": {
            "Easy": [
                ("Which keyword is used to define a function?",
                 ["function", "def", "fun", "define"], "def",
                 "Python uses the def keyword to define a function."),
                ("Which symbol is used for comments?",
                 ["//", "#", "/*", "--"], "#",
                 "The # symbol is used for single-line comments."),
                ("Which data type stores True or False?",
                 ["int", "str", "bool", "float"], "bool",
                 "Boolean values are True and False."),
                ("Which function displays output?",
                 ["input()", "print()", "display()", "show()"], "print()",
                 "The print() function displays output."),
                ("Which operator is used for multiplication?",
                 ["+", "*", "/", "%"], "*",
                 "The * operator performs multiplication.")
            ],
            "Medium": [
                ("Which data structure stores key-value pairs?",
                 ["List", "Tuple", "Dictionary", "Set"], "Dictionary",
                 "A dictionary stores data as key-value pairs."),
                ("What does len() return?",
                 ["Value", "Length", "Type", "Index"], "Length",
                 "len() returns the number of items."),
                ("Which loop is used to iterate over a sequence?",
                 ["if", "for", "def", "try"], "for",
                 "A for loop iterates over a sequence."),
                ("What is the output of 10 // 3?",
                 ["3.33", "3", "1", "0"], "3",
                 "// performs floor division."),
                ("Which keyword handles exceptions?",
                 ["catch", "error", "except", "final"], "except",
                 "The except block handles exceptions.")
            ],
            "Hard": [
                ("Which concept allows a class to inherit another class?",
                 ["Encapsulation", "Inheritance", "Iteration", "Casting"],
                 "Inheritance",
                 "Inheritance allows a class to reuse another class's features."),
                ("What is a lambda function?",
                 ["Anonymous function", "Loop", "Class", "Module"],
                 "Anonymous function",
                 "A lambda is a small anonymous function."),
                ("Which collection does not allow duplicate elements?",
                 ["List", "Tuple", "Set", "String"], "Set",
                 "A set stores unique elements."),
                ("Which statement creates a generator?",
                 ["return", "yield", "break", "pass"], "yield",
                 "The yield keyword produces values from a generator."),
                ("What is the purpose of __init__?",
                 ["Delete object", "Initialize object", "Print object", "Import module"],
                 "Initialize object",
                 "__init__ initializes a newly created object.")
            ]
        },

        "DBMS": {
            "Easy": [
                ("What does DBMS stand for?",
                 ["Data Base Management System", "Digital Base System",
                  "Data Backup Management Software", "Database Machine System"],
                 "Data Base Management System",
                 "DBMS means Database Management System."),
                ("Which language is used to query relational databases?",
                 ["HTML", "SQL", "CSS", "Python"], "SQL",
                 "SQL is used to communicate with relational databases."),
                ("What is a row in a table called?",
                 ["Field", "Record", "Column", "Key"], "Record",
                 "A row represents a record."),
                ("Which key uniquely identifies a row?",
                 ["Foreign key", "Primary key", "Duplicate key", "Null key"],
                 "Primary key",
                 "A primary key uniquely identifies each record."),
                ("What does SQL stand for?",
                 ["Structured Query Language", "Simple Question Language",
                  "System Query Logic", "Standard Quick Language"],
                 "Structured Query Language",
                 "SQL stands for Structured Query Language.")
            ],
            "Medium": [
                ("Which command retrieves data?",
                 ["INSERT", "UPDATE", "SELECT", "DELETE"], "SELECT",
                 "SELECT retrieves data from a table."),
                ("Which command removes a table?",
                 ["DROP", "SELECT", "INSERT", "UPDATE"], "DROP",
                 "DROP removes a database object such as a table."),
                ("Which clause filters rows?",
                 ["ORDER BY", "WHERE", "GROUP BY", "JOIN"], "WHERE",
                 "WHERE applies conditions to rows."),
                ("Which key references another table?",
                 ["Primary key", "Foreign key", "Candidate key", "Super key"],
                 "Foreign key",
                 "A foreign key refers to a key in another table."),
                ("Which clause sorts query results?",
                 ["WHERE", "ORDER BY", "HAVING", "FROM"], "ORDER BY",
                 "ORDER BY sorts the returned records.")
            ],
            "Hard": [
                ("What does ACID stand for in databases?",
                 ["Atomicity, Consistency, Isolation, Durability",
                  "Access, Control, Input, Data",
                  "Atomicity, Control, Index, Durability",
                  "Accuracy, Consistency, Isolation, Database"],
                 "Atomicity, Consistency, Isolation, Durability",
                 "ACID describes important transaction properties."),
                ("Which normal form removes partial dependency?",
                 ["1NF", "2NF", "3NF", "BCNF"], "2NF",
                 "Second Normal Form removes partial dependencies."),
                ("Which join returns matching rows from both tables?",
                 ["LEFT JOIN", "RIGHT JOIN", "INNER JOIN", "CROSS JOIN"],
                 "INNER JOIN",
                 "INNER JOIN returns rows that match in both tables."),
                ("What is a deadlock?",
                 ["A backup", "A waiting cycle", "A query", "A data type"],
                 "A waiting cycle",
                 "A deadlock occurs when transactions wait on each other."),
                ("Which property ensures committed data survives failures?",
                 ["Atomicity", "Consistency", "Isolation", "Durability"],
                 "Durability",
                 "Durability ensures committed changes persist.")
            ]
        },

        "Mathematics": {
            "Easy": [
                ("What is 5 + 7?", ["10", "11", "12", "13"], "12",
                 "5 + 7 = 12."),
                ("What is the square of 6?",
                 ["12", "24", "36", "42"], "36",
                 "6 multiplied by 6 equals 36."),
                ("What is 10% of 100?",
                 ["5", "10", "20", "50"], "10",
                 "10% of 100 is 10."),
                ("What is the value of 2³?",
                 ["4", "6", "8", "9"], "8",
                 "2 × 2 × 2 = 8."),
                ("How many degrees are in a right angle?",
                 ["45", "60", "90", "180"], "90",
                 "A right angle measures 90 degrees.")
            ],
            "Medium": [
                ("What is the derivative of x²?",
                 ["x", "2x", "x³", "2"], "2x",
                 "Using the power rule, the derivative is 2x."),
                ("What is the value of sin 90°?",
                 ["0", "1", "-1", "0.5"], "1",
                 "sin 90 degrees equals 1."),
                ("What is the integral of 1 dx?",
                 ["0", "1", "x", "x²"], "x",
                 "The integral of 1 is x, plus a constant."),
                ("What is the value of 3² + 4²?",
                 ["12", "25", "49", "7"], "25",
                 "9 + 16 = 25."),
                ("What is the slope of y = 3x + 2?",
                 ["2", "3", "5", "1"], "3",
                 "In y = mx + c, m is the slope.")
            ],
            "Hard": [
                ("What is the derivative of sin x?",
                 ["cos x", "-cos x", "sin x", "-sin x"], "cos x",
                 "The derivative of sin x is cos x."),
                ("What is the integral of x²?",
                 ["x³/3 + C", "2x + C", "x²/2 + C", "3x + C"],
                 "x³/3 + C",
                 "Apply the integration power rule."),
                ("What is the determinant of [[1,2],[3,4]]?",
                 ["-2", "2", "10", "4"], "-2",
                 "The determinant is 1×4 - 2×3 = -2."),
                ("What is the value of log₁₀ 100?",
                 ["1", "2", "10", "100"], "2",
                 "10 raised to the power 2 equals 100."),
                ("What is the derivative of eˣ?",
                 ["0", "eˣ", "xeˣ", "1"], "eˣ",
                 "The derivative of e to the power x is e to the power x.")
            ]
        },

        "English": {
            "Easy": [
                ("Choose the correct article: ___ apple.",
                 ["A", "An", "The", "No article"], "An",
                 "An is used before a vowel sound."),
                ("What is the plural of child?",
                 ["Childs", "Children", "Childes", "Childrens"],
                 "Children",
                 "Children is the plural form of child."),
                ("Choose the opposite of happy.",
                 ["Joyful", "Sad", "Glad", "Excited"], "Sad",
                 "Sad is an opposite of happy."),
                ("Choose the correct spelling.",
                 ["Beautifull", "Beautiful", "Beutiful", "Beautifal"],
                 "Beautiful",
                 "Beautiful is the correct spelling."),
                ("Which is a verb?",
                 ["Quickly", "Run", "Blue", "Happiness"], "Run",
                 "Run is an action word, so it is a verb.")
            ],
            "Medium": [
                ("Choose the correct sentence.",
                 ["She go to college.", "She goes to college.",
                  "She going college.", "She gone college."],
                 "She goes to college.",
                 "With she, he or it, the simple present verb usually takes s/es."),
                ("What is the past tense of teach?",
                 ["Teached", "Teaching", "Taught", "Teaches"], "Taught",
                 "Taught is the past tense of teach."),
                ("Choose a synonym of rapid.",
                 ["Slow", "Fast", "Weak", "Late"], "Fast",
                 "Rapid means fast or quick."),
                ("Identify the adjective: She has a beautiful dress.",
                 ["She", "Has", "Beautiful", "Dress"], "Beautiful",
                 "Beautiful describes the noun dress."),
                ("Choose the correct preposition: He is good ___ mathematics.",
                 ["in", "at", "on", "by"], "at",
                 "The usual expression is good at something.")
            ],
            "Hard": [
                ("Choose the correct passive voice: They wrote a letter.",
                 ["A letter is written by them.",
                  "A letter was written by them.",
                  "A letter has write by them.",
                  "A letter wrote by them."],
                 "A letter was written by them.",
                 "The past simple passive uses was/were + past participle."),
                ("Choose the correct word: Neither answer ___ correct.",
                 ["are", "were", "is", "be"], "is",
                 "Neither is generally treated as singular in this construction."),
                ("What is the meaning of 'meticulous'?",
                 ["Careless", "Very careful", "Angry", "Confused"],
                 "Very careful",
                 "Meticulous means showing great attention to detail."),
                ("Choose the correct conditional sentence.",
                 ["If I study, I will pass.",
                  "If I studied, I pass tomorrow.",
                  "If I study, I passed.",
                  "If I studying, I pass."],
                 "If I study, I will pass.",
                 "The first conditional uses if + present, will + base verb."),
                ("Which is an example of an idiom?",
                 ["A red car", "Break the ice", "A tall building", "Read a book"],
                 "Break the ice",
                 "Break the ice is an idiom meaning to make people feel comfortable.")
            ]
        },

        "AI": {
            "Easy": [
                ("What does AI stand for?",
                 ["Automatic Internet", "Artificial Intelligence",
                  "Advanced Information", "Applied Internet"],
                 "Artificial Intelligence",
                 "AI stands for Artificial Intelligence."),
                ("Which is an example of AI?",
                 ["Calculator only", "Voice assistant", "Plain notebook", "Chair"],
                 "Voice assistant",
                 "Voice assistants use AI technologies."),
                ("What is data?",
                 ["Information", "Only hardware", "A keyboard", "A screen"],
                 "Information",
                 "Data is information that can be processed."),
                ("Which field teaches computers from data?",
                 ["Machine Learning", "Painting", "Typing", "Printing"],
                 "Machine Learning",
                 "Machine Learning helps computers learn patterns from data."),
                ("What is a chatbot?",
                 ["A conversation program", "A printer", "A monitor", "A cable"],
                 "A conversation program",
                 "A chatbot interacts with users through conversation.")
            ],
            "Medium": [
                ("What is supervised learning?",
                 ["Learning with labelled data",
                  "Learning without data", "Only playing games", "Deleting data"],
                 "Learning with labelled data",
                 "Supervised learning uses labelled training examples."),
                ("What does NLP stand for?",
                 ["Natural Language Processing", "New Learning Program",
                  "Network Logic Process", "Natural Logic Programming"],
                 "Natural Language Processing",
                 "NLP helps computers process human language."),
                ("Which is used for image recognition?",
                 ["Computer Vision", "Word Processing", "Spreadsheets", "Email"],
                 "Computer Vision",
                 "Computer vision works with images and videos."),
                ("What is a training dataset?",
                 ["Data used to train a model",
                  "A computer screen", "A keyboard", "A browser"],
                 "Data used to train a model",
                 "Training data helps a model learn patterns."),
                ("What is a prediction in machine learning?",
                 ["An estimated output", "A computer part",
                  "A file name", "A network cable"],
                 "An estimated output",
                 "A model uses learned patterns to estimate an output.")
            ],
            "Hard": [
                ("What is overfitting?",
                 ["Model memorizes training data too closely",
                  "Model has no data", "Model is deleted", "Model is always correct"],
                 "Model memorizes training data too closely",
                 "Overfitting means the model performs well on training data but poorly on new data."),
                ("What is a neural network inspired by?",
                 ["Human brain", "Printer", "Database table", "Keyboard"],
                 "Human brain",
                 "Artificial neural networks are loosely inspired by brain connections."),
                ("What is reinforcement learning based on?",
                 ["Rewards and penalties", "Only labelled images",
                  "Manual typing", "File compression"],
                 "Rewards and penalties",
                 "An agent learns through feedback from actions."),
                ("What does a classification model predict?",
                 ["A category or class", "Only a paragraph",
                  "A keyboard key", "A file size"],
                 "A category or class",
                 "Classification assigns inputs to categories."),
                ("What is generative AI designed to do?",
                 ["Create new content", "Only store files",
                  "Only sort folders", "Only calculate sums"],
                 "Create new content",
                 "Generative AI can produce text, images, code and other content.")
            ]
        }
    }

def render_quiz_generator():
    st.title("📝 LearnMate AI - Quiz Generator")
    st.write("Practise with AI-generated questions and learn from detailed explanations.")

    # Keep the existing quiz controls and subject/difficulty choices.
    student_name = st.text_input("Enter your name")
    col1, col2 = st.columns(2)

    with col1:
        subject = st.selectbox("Select Subject", list(quiz_data.keys()))

    with col2:
        difficulty = st.selectbox("Select Difficulty", ["Easy", "Medium", "Hard"])

    st.divider()

    # Initialise all session state used by this page.
    defaults = {
        "quiz_questions": [],
        "quiz_subject": "",
        "quiz_difficulty": "",
        "quiz_submitted": False,
        "quiz_answers": [],
        "quiz_source": "",
        "quiz_generation_error": "",
        "quiz_id": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    if st.button("✨ Generate Quiz", type="primary"):
        st.session_state.quiz_questions = []
        st.session_state.quiz_subject = subject
        st.session_state.quiz_difficulty = difficulty
        st.session_state.quiz_submitted = False
        st.session_state.quiz_answers = []
        st.session_state.quiz_generation_error = ""
        st.session_state.quiz_id = uuid.uuid4().hex

        try:
            with st.spinner(
                "🤖 Preparing your quiz. New questions are saved for faster future attempts..."
            ):
                questions, source, message = get_quiz_questions(
                    subject, difficulty
                )
            st.session_state.quiz_questions = questions
            st.session_state.quiz_source = source
        except Exception as error:
            # Keep the quiz usable if Gemini is unavailable.
            fallback = random.sample(quiz_data[subject][difficulty], QUIZ_SIZE)
            st.session_state.quiz_questions = [
                {
                    "question": q[0],
                    "options": q[1],
                    "correct_answer": q[2],
                    "why_correct": q[3],
                    "example": "Try creating a small example using this concept.",
                    "remember_tip": "Review this concept in your notes.",
                }
                for q in fallback
            ]
            st.session_state.quiz_source = "Prepared question bank (backup)"
            st.session_state.quiz_generation_error = str(error)

    if st.session_state.quiz_questions:
        if (
            st.session_state.quiz_subject != subject
            or st.session_state.quiz_difficulty != difficulty
        ):
            st.warning(
                "Your selection has changed. Click Generate Quiz to create "
                "a quiz for the selected subject and difficulty."
            )
        else:
            st.success(
                f"Quiz ready: {st.session_state.quiz_subject} - "
                f"{st.session_state.quiz_difficulty}"
            )

            if st.session_state.quiz_source == "SQLite question cache":
                st.caption(
                    "⚡ Loaded saved, unused questions from the local database. "
                    "No Gemini generation call was needed."
                )
            elif st.session_state.quiz_source == "Gemini AI + SQLite cache":
                st.caption(
                    "✨ Gemini created new questions and explanations together. "
                    "The questions were saved for faster future quizzes."
                )
            else:
                st.warning(
                    "Gemini was unavailable, so LearnMate used its prepared "
                    "backup questions. These are limited and may repeat. "
                    + st.session_state.quiz_generation_error
                )

            st.info("Answer all five questions and submit your quiz.")

            quiz_id = st.session_state.quiz_id or "current"
            with st.form(f"learnmate_quiz_form_{quiz_id}"):
                answers = []
                for index, item in enumerate(st.session_state.quiz_questions):
                    st.subheader(f"Question {index + 1}")
                    st.write(item["question"])
                    answer = st.radio(
                        "Choose your answer:",
                        item["options"],
                        key=f"quiz_answer_{quiz_id}_{index}",
                    )
                    answers.append(answer)
                    st.divider()

                submitted = st.form_submit_button("Submit My Quiz")

            if submitted:
                st.session_state.quiz_submitted = True
                st.session_state.quiz_answers = answers

            if st.session_state.quiz_submitted:
                questions = st.session_state.quiz_questions
                submitted_answers = st.session_state.quiz_answers
                score = 0
                wrong_questions = []

                st.header("📊 Your Quiz Results")

                for index, item in enumerate(questions):
                    selected = submitted_answers[index]
                    correct = item["correct_answer"]

                    if selected == correct:
                        score += 1
                        st.success(f"Question {index + 1}: Correct!")
                    else:
                        st.error(f"Question {index + 1}: Incorrect")
                        st.write(f"Your answer: {selected}")
                        st.write(f"Correct answer: **{correct}**")
                        wrong_questions.append(item["question"])

                    with st.expander(f"📘 Explanation for Question {index + 1}"):
                        st.markdown(f"**Correct answer:** {correct}")
                        st.markdown(f"**Why it is correct:** {item['why_correct']}")
                        if selected != correct:
                            st.markdown(
                                f"**Your answer:** {selected}. Review the concept "
                                "and compare it with the correct answer."
                            )
                        else:
                            st.markdown("**Your answer:** Correct. Well done!")
                        st.markdown(f"**Example:** {item['example']}")
                        st.markdown(f"**Remember:** {item['remember_tip']}")

                percentage = score * 20
                st.divider()
                st.header("🏆 Final Performance")
                col1, col2, col3 = st.columns(3)
                col1.metric("Correct Answers", score)
                col2.metric("Total Questions", QUIZ_SIZE)
                col3.metric("Percentage", f"{percentage}%")
                st.progress(percentage / 100)

                if score >= 4:
                    st.success("Excellent! You have a good understanding.")
                elif score >= 3:
                    st.info("Good effort! Revise a few concepts.")
                else:
                    st.warning(
                        "Keep practising. Review the explanations and try again."
                    )

                st.divider()
                st.header("🤖 Personalized Learning Recommendations")
                if wrong_questions:
                    name = student_name.strip() or "Student"
                    st.write(f"Hello {name}! Revise these questions:")
                    for question_text in wrong_questions:
                        st.write(f"📌 {question_text}")
                    st.info(
                        "Read the explanations and revise the related concepts "
                        "before taking another quiz."
                    )
                else:
                    st.success(
                        "Perfect score! Try another quiz or a harder difficulty."
                    )

                st.caption(
                    "LearnMate AI | Questions and detailed explanations are "
                    "generated together and saved in a local SQLite question pool."
                )

                if st.button("🔄 Start a New Quiz"):
                    st.session_state.quiz_questions = []
                    st.session_state.quiz_submitted = False
                    st.session_state.quiz_answers = []
                    st.session_state.quiz_subject = ""
                    st.session_state.quiz_difficulty = ""
                    st.session_state.quiz_source = ""
                    st.session_state.quiz_generation_error = ""
                    st.session_state.quiz_id = ""
                    st.rerun()
    else:
        st.info(
            "Choose your subject and difficulty, then click "
            "'Generate Quiz' to start."
        )

    st.divider()
    st.caption("LearnMate AI | Personalized Learning Platform")


if __name__ == "__main__":
    st.set_page_config(
        page_title="LearnMate AI - Quiz",
        page_icon="📝",
        layout="wide",
    )
    render_quiz_generator()
