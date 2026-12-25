# 🏥 AI Healthcare Chatbot Web Application

An intelligent, safety-first **AI Healthcare Assistant** web application built with **Python, Streamlit, OpenAI API, and SQLite**. 

This application provides general health information, preventive wellness advice, and basic self-care guidance for common symptoms (such as fever, cold, cough, headache, sore throat, stomach discomfort, and minor allergies). Designed as a clean portfolio and college capstone project, it adheres strictly to medical safety protocols and ethical AI guidelines.

---

## ⚠️ Important Medical Disclaimer

> **This chatbot provides general educational health information only and is NOT a medical doctor or a substitute for professional medical diagnosis, clinical advice, or treatment.**  
> If you or someone around you is experiencing severe, sudden, or life-threatening symptoms (such as severe chest pain, shortness of breath, signs of stroke, severe allergic reactions, or uncontrollable bleeding), **seek immediate emergency medical attention or contact your local emergency services (e.g., 911 / 112 / 999) immediately**.

---

## 🌟 Key Features

- **Conversational Health Assistant**: Interactive multi-turn chat that maintains conversation context across questions (e.g., understanding follow-up queries like *"What should I do for it?"*).
- **Strict Healthcare Guardrails**:
  - Educational scope only; never claims definitive diagnosis.
  - Never prescribes prescription medication or recommends altering existing prescriptions.
  - Explains that symptoms can stem from multiple possible causes.
  - Recognizes emergency symptoms and immediately urges urgent medical care.
  - Honest about medical uncertainty and advises consulting licensed physicians.
- **SQLite Chat Persistence**: Stores conversation history per session using parameterized SQL queries.
- **Session Management**:
  - Unique UUID per conversation session.
  - **➕ New Chat**: Spawns an isolated session with its own unique identifier.
  - **🗑️ Clear Chat**: Deletes current session messages from both the active state and SQLite database.
  - **💬 Session Switcher**: Browse and reload previous conversations from the sidebar.
- **Interactive Suggested Questions**: Quick-start suggestion chips on the home screen for common inquiries.
- **Robust Error Handling**:
  - Graceful handling of missing or invalid OpenAI API keys.
  - Handles rate limits, network disconnects, and API timeouts without crashing.
  - Safe database failure fallbacks without exposing internal SQL errors or stack traces.

---

## 🛠️ Technology Stack

| Technology | Purpose |
| :--- | :--- |
| **Python 3.10+** | Core programming language |
| **Streamlit** | Interactive modern web UI framework |
| **OpenAI Python SDK (v1.x)** | Chat completions with models like `gpt-4o-mini` / `gpt-4o` |
| **SQLite3** | Relational database for session message persistence |
| **python-dotenv** | Secure environment variable management |

---

## 📁 Project Structure

```text
healthcare-chatbot/
│
├── app.py              # Main Streamlit user interface and session flow
├── ai.py               # OpenAI client, healthcare system prompt & error handling
├── database.py         # SQLite connection, schema creation & CRUD operations
├── requirements.txt    # Minimal external Python dependencies
├── .env.example        # Template for environment variables
├── .gitignore          # Excludes secrets (.env), database files (*.db), and venv
└── README.md           # Comprehensive project documentation & guide
```

---

## ⚙️ Installation & Setup Guide

### 1. Prerequisites
- Python 3.10 or higher installed on your machine.
- An OpenAI API Key ([Get an OpenAI API Key](https://platform.openai.com/api-keys)).

### 2. Clone or Navigate to the Project
```bash
cd "D:\Projects\Healthcare chatbot"
```

### 3. Create and Activate a Virtual Environment

**On Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
*(If PowerShell restricts scripts, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first)*

**On Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

**On macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies
```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables
Copy the `.env.example` file to create your `.env` file:

**On Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**On macOS / Linux:**
```bash
cp .env.example .env
```

Open `.env` in any text editor and insert your OpenAI API key:
```ini
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_MODEL=gpt-4o-mini
```

---

## 🚀 Running the Application

Launch the Streamlit web server:
```bash
streamlit run app.py
```

The application will open automatically in your browser at:
`http://localhost:8501`

---

## 🗄️ Database Architecture (SQLite)

The application uses an SQLite database named `healthcare_chatbot.db` managed via `database.py`.

### Schema
```sql
CREATE TABLE IF NOT EXISTS chat_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    message TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_session_id ON chat_history (session_id);
```

### Core Operations in `database.py`:
- `init_db()`: Creates the table and performance index using `CREATE TABLE IF NOT EXISTS`.
- `save_message(session_id, role, message)`: Stores user questions and assistant responses using parameterized queries (`?`) to prevent SQL injection.
- `get_chat_history(session_id)`: Fetches messages in chronological sequence.
- `clear_chat_history(session_id)`: Deletes history for a specific conversation session.
- `get_all_sessions(limit=10)`: Aggregates previous sessions for the sidebar switcher.

---

## 🧠 OpenAI Integration & Healthcare Prompt Engineering

Located in `ai.py`:
- Uses the modern `OpenAI` client class (`from openai import OpenAI`).
- Sends the user and assistant message history to retain context across questions.
- Applies a dedicated **Healthcare System Prompt** that instructs the model to:
  1. Acknowledge and empathize with symptoms.
  2. Clarify that symptoms have multiple plausible causes.
  3. Offer safe home care recommendations (hydration, rest, saline gargles).
  4. Outline warning indicators for when to consult a licensed physician.
  5. Refuse to diagnose or write prescriptions.
  6. Flag urgent emergencies immediately.

---

## 🎯 Interview & College Presentation Talking Points

When presenting this project to evaluators or interviewers, emphasize:
1. **Separation of Concerns (Modular Architecture)**:
   - `app.py` focuses purely on user presentation and Streamlit lifecycle.
   - `ai.py` encapsulates AI SDK calls, prompt engineering, and API error resilience.
   - `database.py` isolates SQL logic, connection pooling, and data persistence.
2. **AI Safety & Ethics**:
   - Why LLMs in healthcare require strict negative constraints (no prescription dosing, no definite diagnosis).
   - How system prompt engineering prevents hallucinations of clinical authority.
3. **Graceful Degradation**:
   - If the user runs the app without an API key, the app displays helpful setup hints rather than throwing uncaught Python exceptions.
   - Database operations use parameterized queries with context managers (`with sqlite3.connect(...)`) to ensure connections are cleanly closed.
4. **State Management**:
   - Streamlit re-executes the script from top to bottom on each interaction; `st.session_state` and UUID tracking maintain conversational continuity.

---

## 🔮 Future Enhancements

- 🌐 **Multilingual Support**: Add multi-language translation for global health access.
- 🎙️ **Voice Input/Output**: Integrate speech-to-text (Whisper) and text-to-speech for accessible interaction.
- 📄 **Doctor Visit PDF Summary**: Allow exporting a summary of symptoms to share with a physician.
- 🏥 **Nearby Clinic Finder**: Integration with Google Maps API to locate nearby medical facilities.
