# 🎓 Smart Teacher Assistant

An AI-powered web app that helps teachers with their daily work: managing students and marks, taking attendance, spotting students who need help, and using AI to write quizzes and assignments, answer questions from their own class notes, and chat about their class data.

Built as an **AI/ML course final project** with Python, Streamlit, LangChain and Groq.

![Dashboard](docs/screenshots/dashboard.png)

## Features

| Section | What the teacher can do |
|---|---|
| **Dashboard** | See class attendance, average marks, today's attendance and at-risk students. Filter by subject and period. Download the at-risk list. |
| **Students** | Add students, import a class list from CSV, search, delete, save marks (saving again updates them), download CSV files. |
| **Attendance** | Mark Present / Absent / Leave for any date, see a class report, download it. |
| **Quiz Generator** | The AI writes a multiple-choice quiz (structured output), with a teacher view and downloadable student / answer copies. |
| **Assignment Generator** | The AI writes an assignment with tasks and a marking rubric, based on type, grade and topic. |
| **Class Notes (RAG)** | Upload PDF / TXT / MD notes. The AI answers from them, and quizzes and assignments can use them too. |
| **AI Assistant** | A chat agent with tools. Ask "Who was absent today?" or "Mark R005 absent today" and it reads and updates the real data. |

## AI / ML concepts used

- **LLM** (Groq, `openai/gpt-oss-20b` by default) through LangChain
- **Prompt templates and chains** for assignments
- **Structured output** (Pydantic) for quizzes
- **RAG**: load → split → embed (`all-MiniLM-L6-v2`, runs locally) → store in FAISS → retrieve → generate
- **Agent with tools** (LangChain `create_agent`) that calls normal Python functions

## Technologies

Python · Streamlit · SQLite · pandas · LangChain · Groq · FAISS · sentence-transformers · pypdf

## Installation

1. Install **Python 3.10 or newer**.
2. Open a terminal in the project folder and create a virtual environment:

   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows
   source venv/bin/activate       # macOS / Linux
   ```

3. Install the packages:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your key file. Copy `.env.example` to `.env`, then paste your free Groq key from <https://console.groq.com/keys>:

   ```
   GROQ_API_KEY=gsk_your_key_here
   ```

   > Without a key, the Dashboard, Students and Attendance pages still work. Only the AI pages need the key.

## Run the app

```bash
streamlit run Home.py
```

Then open the link shown in the terminal (usually <http://localhost:8501>).
First time? Open the **Dashboard** and click **Load sample class data** to try every page. On **Class Notes**, click **Use sample notes**.

> The first time you add notes, a small embedding model (about 90 MB) is downloaded once. This needs internet.

## Folder structure

```
smart_teacher_assistant/
├── Home.py                  # Entry point: design, sidebar menu, runs the selected page
├── config.py                # All settings in one place (paths, model, limits)
├── requirements.txt
├── .env.example             # Template for your API key (copy to .env)
├── .streamlit/config.toml   # Colour theme
│
├── views/                   # One file per page (what the teacher sees)
│   ├── dashboard.py
│   ├── students.py
│   ├── attendance.py
│   ├── quiz_generator.py
│   ├── assignment_generator.py
│   ├── class_notes.py
│   └── ai_assistant.py
│
├── services/                # The working logic: database, AI, RAG, agent (no page code)
│   ├── database.py          # SQLite tables
│   ├── student_service.py   # students and marks
│   ├── attendance_service.py
│   ├── analytics_service.py # dashboard numbers and risk rules
│   ├── quiz_service.py      # AI quiz (structured output)
│   ├── assignment_service.py# AI assignment (prompt + chain)
│   ├── notes_service.py     # RAG pipeline
│   ├── agent_service.py     # AI assistant (agent + tools)
│   ├── llm.py               # Groq chat model + local embeddings
│   └── sample_data.py       # demo class in one click
│
├── ui/                      # Design system
│   ├── theme.py             # CSS, cards, page headers, empty states
│   ├── feedback.py          # friendly messages + error log
│   └── assets/logo.svg
│
├── scripts/                 # Small terminal demos
│   ├── try_llm.py           # first AI call
│   └── try_rag.py           # watch the 5 RAG steps
│
├── tests/test_app.py        # automated checks (see docs/TESTING.md)
├── data/                    # sample_students.csv, sample_notes/ (your own data is created here)
└── docs/                    # screenshots and testing report
```

## Settings

Open `config.py` to change, for example, the low-attendance limit (`LOW_ATTENDANCE_LIMIT`), the low-marks limit (`LOW_MARKS_LIMIT`) or the number of notes passages the AI reads (`TOP_K`). To change the AI model, set `CHAT_MODEL` in `.env`.

## Troubleshooting

- **"The AI is not connected yet"**: add your key to `.env` and restart the app.
- **"We couldn't complete your request"**: something went wrong while talking to the AI or the database. The full technical error is saved in `logs/app.log`.
- **Notes fail to prepare**: check your internet connection (needed once to download the embedding model).

## Tests

```bash
python tests/test_app.py
```

See [docs/TESTING.md](docs/TESTING.md) for what is tested and what is not.

## Security

Never upload your `.env` file. It is already listed in `.gitignore`. If a key was ever shared or uploaded, create a new one at the Groq console and delete the old one.
