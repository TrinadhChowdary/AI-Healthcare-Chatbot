"""
app.py - AI Healthcare Chatbot Streamlit Application

Main frontend user interface for the AI Healthcare Chatbot.
Features real-time streaming, bottom Stop button, fast Gemini inference,
and a rich session management menu (Share, Rename, Pin, Archive, Delete).
"""

import uuid
import logging
import streamlit as st
import database
import ai

# Configure logger
logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# 1. Page Configuration
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Healthcare Assistant",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -----------------------------------------------------------------------------
# Custom CSS Styling (Medical Theme + Modern Context Menu + Bottom Stop Button)
# -----------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .main {
        background-color: #f8fafc;
    }

    /* Disclaimer Banner */
    .disclaimer-banner {
        background-color: #fff7ed;
        border-left: 5px solid #f97316;
        border-radius: 8px;
        padding: 14px 18px;
        margin-bottom: 20px;
        color: #9a3412;
        font-size: 0.92rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .disclaimer-banner strong {
        color: #7c2d12;
    }

    /* Welcome Card */
    .welcome-card {
        background: linear-gradient(135deg, #eff6ff 0%, #f0fdf4 100%);
        border: 1px solid #bfdbfe;
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 24px;
    }
    .welcome-title {
        color: #1e3a8a;
        font-size: 1.6rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .welcome-subtitle {
        color: #334155;
        font-size: 1.05rem;
        margin-bottom: 16px;
    }

    /* Suggested Questions */
    .suggestion-header {
        font-size: 0.95rem;
        font-weight: 600;
        color: #475569;
        margin-top: 10px;
        margin-bottom: 10px;
    }

    /* Footer Note */
    .footer-note {
        text-align: center;
        font-size: 0.8rem;
        color: #64748b;
        padding: 10px;
        margin-top: 20px;
    }

    /* -------------------------------------------------------------------------
       STOP BUTTON: Move Streamlit Stop Widget from top header to bottom input bar
       ------------------------------------------------------------------------- */
    [data-testid="stStatusWidget"] {
        position: fixed !important;
        bottom: 24px !important;
        right: max(20px, calc(50% - 350px)) !important;
        top: auto !important;
        left: auto !important;
        z-index: 1000000 !important;
        display: flex !important;
        align-items: center !important;
        gap: 8px !important;
        background: #ffffff !important;
        border: 1.5px solid #ef4444 !important;
        border-radius: 20px !important;
        padding: 3px 10px 3px 12px !important;
        box-shadow: 0 4px 14px rgba(239, 68, 68, 0.25) !important;
        animation: pulse-stop 2s infinite ease-in-out !important;
    }

    @keyframes pulse-stop {
        0%, 100% { box-shadow: 0 4px 14px rgba(239, 68, 68, 0.25); }
        50% { box-shadow: 0 4px 22px rgba(239, 68, 68, 0.45); }
    }

    /* Hide default running icons to show clean AI Stop widget */
    [data-testid="stStatusWidgetRunningIcon"],
    [data-testid="stStatusWidgetRunningManIcon"] {
        display: none !important;
    }

    /* Generating... indicator text */
    [data-testid="stStatusWidget"]::before {
        content: "Generating..." !important;
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        color: #ef4444 !important;
        letter-spacing: 0.2px !important;
    }

    /* Style Stop Button inside widget */
    [data-testid="stStatusWidget"] button {
        background: #ef4444 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 4px 12px !important;
        font-size: 0.82rem !important;
        font-weight: 700 !important;
        cursor: pointer !important;
        display: inline-flex !important;
        align-items: center !important;
        gap: 4px !important;
        transition: all 0.15s ease-in-out !important;
    }

    [data-testid="stStatusWidget"] button:hover {
        background: #dc2626 !important;
        transform: scale(1.04) !important;
    }

    [data-testid="stStatusWidget"] button::before {
        content: "■ " !important;
        font-size: 0.85rem !important;
        line-height: 1 !important;
    }

    /* Hide normal submit button ➤ while generating */
    body:has([data-testid="stStatusWidget"]) [data-testid="stChatInputSubmitButton"] {
        visibility: hidden !important;
        pointer-events: none !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    /* -------------------------------------------------------------------------
       SIDEBAR CONTEXT MENU: Sleek Dark Dropdown matching user screenshot
       ------------------------------------------------------------------------- */
    /* Sidebar 3-dots button */
    [data-testid="stSidebar"] div[data-testid="stPopover"] > button {
        padding: 2px 4px !important;
        min-height: 38px !important;
        border-radius: 8px !important;
        border: 1px solid transparent !important;
        background: transparent !important;
        color: #64748b !important;
        font-size: 1.1rem !important;
        line-height: 1 !important;
    }
    [data-testid="stSidebar"] div[data-testid="stPopover"] > button:hover {
        background: #e2e8f0 !important;
        color: #0f172a !important;
    }

    /* Dark floating context menu body */
    div[data-testid="stPopoverBody"] {
        background-color: #212121 !important;
        color: #ececec !important;
        border: 1px solid #3d3d3d !important;
        border-radius: 14px !important;
        padding: 8px 10px !important;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.55) !important;
        min-width: 190px !important;
    }

    div[data-testid="stPopoverBody"] button {
        background: transparent !important;
        color: #ececec !important;
        border: none !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 8px 12px !important;
        border-radius: 8px !important;
        font-size: 0.92rem !important;
        font-weight: 500 !important;
        width: 100% !important;
        display: flex !important;
        align-items: center !important;
        gap: 10px !important;
        transition: background 0.15s ease !important;
    }

    div[data-testid="stPopoverBody"] button:hover {
        background: #2f2f2f !important;
        color: #ffffff !important;
    }

    /* Delete button red highlight */
    div[data-testid="stPopoverBody"] button:last-of-type {
        color: #ef4444 !important;
    }
    div[data-testid="stPopoverBody"] button:last-of-type:hover {
        background: rgba(239, 68, 68, 0.18) !important;
        color: #f87171 !important;
    }

    /* Input text in rename expander inside dark popover */
    div[data-testid="stPopoverBody"] input {
        background-color: #2b2b2b !important;
        color: #ffffff !important;
        border: 1px solid #444 !important;
    }
    div[data-testid="stPopoverBody"] details {
        background-color: transparent !important;
        color: #ececec !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# -----------------------------------------------------------------------------
# 2. Database & State Initialization
# -----------------------------------------------------------------------------
database.init_db()

if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    loaded_history = database.get_chat_history(st.session_state.session_id)
    st.session_state.messages = [
        {"role": item["role"], "content": item["content"]}
        for item in loaded_history
    ]

if "selected_suggestion" not in st.session_state:
    st.session_state.selected_suggestion = None

if "show_share_dialog" not in st.session_state:
    st.session_state.show_share_dialog = None


def start_new_chat():
    """Generates a fresh session ID and clears active conversation state."""
    st.session_state.session_id = str(uuid.uuid4())
    st.session_state.messages = []
    st.session_state.selected_suggestion = None


def clear_current_chat():
    """Removes all messages for current session from both SQLite and state."""
    database.clear_chat_history(st.session_state.session_id)
    st.session_state.messages = []
    st.session_state.selected_suggestion = None


def switch_to_session(target_session_id: str):
    """Switches active session to a previously saved conversation."""
    st.session_state.session_id = target_session_id
    loaded_history = database.get_chat_history(target_session_id)
    st.session_state.messages = [
        {"role": item["role"], "content": item["content"]}
        for item in loaded_history
    ]
    st.session_state.selected_suggestion = None


# -----------------------------------------------------------------------------
# 3. Share Modal Dialog
# -----------------------------------------------------------------------------
@st.dialog("📤 Share Healthcare Consultation")
def render_share_dialog(sess_id: str):
    transcript = database.get_session_transcript(sess_id)
    st.caption("You can copy the transcript below or download it as a clean Markdown file.")
    st.text_area("Consultation Summary", value=transcript, height=240)
    
    col1, col2 = st.columns(2)
    with col1:
        st.download_button(
            "⬇️ Download .md File",
            data=transcript,
            file_name=f"healthcare_consultation_{sess_id[:8]}.md",
            mime="text/markdown",
            use_container_width=True
        )
    with col2:
        if st.button("Close", use_container_width=True):
            st.session_state.show_share_dialog = None
            st.rerun()


# Open share dialog if requested
if st.session_state.show_share_dialog:
    render_share_dialog(st.session_state.show_share_dialog)


# -----------------------------------------------------------------------------
# 4. Sidebar: New Chat, Session List with Dropdown Menu, Safety Guide
# -----------------------------------------------------------------------------
with st.sidebar:
    st.title("🏥 AI Healthcare Assistant")
    st.caption("AI assistant for general health information and symptom guidance.")
    st.divider()

    # New Chat and Clear Chat Buttons
    col_new, col_clear = st.columns(2)
    with col_new:
        if st.button("➕ New Chat", use_container_width=True):
            start_new_chat()
            st.rerun()

    with col_clear:
        if st.button("🗑️ Clear Chat", use_container_width=True):
            clear_current_chat()
            st.success("Chat history cleared!")
            st.rerun()

    st.divider()

    # Active & Pinned Chat Sessions
    st.subheader("💬 Chat Sessions")
    active_sessions = database.get_all_sessions(limit=20, include_archived=False)

    if active_sessions:
        for sess in active_sessions:
            sess_id = sess["session_id"]
            title = sess["title"]
            is_active = (sess_id == st.session_state.session_id)
            is_pinned = sess.get("is_pinned", False)

            col_btn, col_dots = st.columns([0.82, 0.18])
            
            with col_btn:
                pin_prefix = "📌 " if is_pinned else ""
                active_prefix = "👉 " if is_active else ""
                btn_label = f"{pin_prefix}{active_prefix}{title}"
                if st.button(btn_label, key=f"sess_{sess_id}", use_container_width=True):
                    if not is_active:
                        switch_to_session(sess_id)
                        st.rerun()

            with col_dots:
                # 3-dots Popover Context Menu matching user screenshot
                with st.popover("···", help="Options"):
                    # 1. Share
                    if st.button("📤 Share", key=f"share_{sess_id}", use_container_width=True):
                        st.session_state.show_share_dialog = sess_id
                        st.rerun()

                    # 2. Rename
                    with st.expander("✏️ Rename", expanded=False):
                        new_name = st.text_input("Title", value=title, key=f"rename_input_{sess_id}")
                        if st.button("Save", key=f"save_name_{sess_id}"):
                            if new_name.strip():
                                database.rename_session(sess_id, new_name.strip())
                                st.rerun()

                    # 3. Pin chat
                    pin_label = "📌 Unpin chat" if is_pinned else "📌 Pin chat"
                    if st.button(pin_label, key=f"pin_{sess_id}", use_container_width=True):
                        database.toggle_pin_session(sess_id)
                        st.rerun()

                    # 4. Archive
                    if st.button("🗄️ Archive", key=f"arch_{sess_id}", use_container_width=True):
                        database.toggle_archive_session(sess_id)
                        st.rerun()

                    # 5. Delete
                    if st.button("🗑️ Delete", key=f"del_{sess_id}", use_container_width=True):
                        database.delete_session(sess_id)
                        if sess_id == st.session_state.session_id:
                            start_new_chat()
                        st.rerun()
    else:
        st.info("No saved sessions yet. Start chatting!")

    # Archived Sessions Section
    archived_sessions = database.get_all_sessions(limit=10, only_archived=True)
    if archived_sessions:
        with st.expander("🗄️ Archived Chats", expanded=False):
            for asess in archived_sessions:
                asess_id = asess["session_id"]
                atitle = asess["title"]
                acol1, acol2 = st.columns([0.78, 0.22])
                with acol1:
                    if st.button(f"📄 {atitle}", key=f"arch_open_{asess_id}", use_container_width=True):
                        switch_to_session(asess_id)
                        st.rerun()
                with acol2:
                    if st.button("Unarchive", key=f"unarch_{asess_id}", help="Restore to active list"):
                        database.toggle_archive_session(asess_id)
                        st.rerun()

    st.divider()

    # Safety & Emergency Guide
    with st.expander("🚨 Emergency & Safety Guide", expanded=False):
        st.markdown(
            """
            **Seek immediate emergency care for:**
            - Severe, crushing chest pain or pressure
            - Sudden difficulty breathing or shortness of breath
            - Sudden numbness, facial drooping, or stroke symptoms
            - Sudden severe, blinding headache
            - Severe allergic reactions (anaphylaxis)
            - Uncontrollable bleeding or loss of consciousness

            **Emergency Contacts:**
            - 🚨 **US / Canada:** 911
            - 🚨 **UK:** 999 or 111
            - 🚨 **India:** 112 or 102
            - 🚨 **Europe:** 112
            """
        )

    # API and System Status
    with st.expander("⚙️ System Status", expanded=False):
        api_ready = ai.is_api_key_configured()
        if api_ready:
            st.success("Gemini API Key: Configured ✅")
        else:
            st.warning("Gemini API Key: Not configured ⚠️")
            st.caption("Add `GEMINI_API_KEY` to your `.env` file.")
        st.write(f"**Model:** `{ai.get_configured_model()}`")
        st.write(f"**Session ID:** `{st.session_state.session_id[:8]}...`")
        st.write(f"**Database:** SQLite (`healthcare_chatbot.db`)")


# -----------------------------------------------------------------------------
# 5. Main Chat Interface
# -----------------------------------------------------------------------------

# Prominent Medical Disclaimer Banner
st.markdown(
    """
    <div class="disclaimer-banner">
        <strong>⚠️ Medical Disclaimer:</strong> This chatbot provides general health information only 
        and is <strong>not a substitute for professional medical diagnosis, advice, or treatment</strong>. 
        If you are experiencing severe, sudden, or emergency symptoms, seek immediate medical attention or 
        contact your local emergency services immediately.
    </div>
    """,
    unsafe_allow_html=True
)

SUGGESTED_QUESTIONS = [
    "What are common symptoms of a cold?",
    "What can cause a headache?",
    "What should I do for mild fever?",
    "Why might I have a sore throat?",
    "How can I stay hydrated?"
]

# Welcome Screen (When conversation is empty)
if len(st.session_state.messages) == 0:
    st.markdown(
        """
        <div class="welcome-card">
            <div class="welcome-title">🏥 AI Healthcare Assistant</div>
            <div class="welcome-subtitle">How can I help you today?</div>
            <p>I am here to provide reliable general health education and basic guidance. Ask me about:</p>
            <ul>
                <li><strong>Common symptoms</strong> (fever, cold, cough, headache, sore throat, allergies)</li>
                <li><strong>General health information</strong> and preventive wellness</li>
                <li><strong>Healthy lifestyle</strong> and daily hydration/nutrition</li>
                <li><strong>Basic self-care guidance</strong> and home remedies</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown('<div class="suggestion-header">💡 Suggested Questions to get started:</div>', unsafe_allow_html=True)

    cols = st.columns(len(SUGGESTED_QUESTIONS))
    for i, question in enumerate(SUGGESTED_QUESTIONS):
        with cols[i]:
            if st.button(question, key=f"sug_{i}", use_container_width=True):
                st.session_state.selected_suggestion = question
                st.rerun()

# Display all existing conversation messages
for msg in st.session_state.messages:
    role = msg["role"]
    avatar = "🧑‍💻" if role == "user" else "🏥"
    with st.chat_message(role, avatar=avatar):
        st.markdown(msg["content"])

# Chat Input at bottom
user_prompt = st.chat_input("Ask a health question or describe symptoms...")

if st.session_state.selected_suggestion:
    user_prompt = st.session_state.selected_suggestion
    st.session_state.selected_suggestion = None

# -----------------------------------------------------------------------------
# 6. Process User Message & Fast Streaming Response
# -----------------------------------------------------------------------------
if user_prompt:
    # 1. Save and display user message
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    database.save_message(st.session_state.session_id, "user", user_prompt)

    with st.chat_message("user", avatar="🧑‍💻"):
        st.markdown(user_prompt)

    # 2. Stream assistant response with Stop capability
    with st.chat_message("assistant", avatar="🏥"):
        response_placeholder = st.empty()
        full_response = ""
        error_message = None

        response_placeholder.markdown("⏳ **Analyzing health inquiry...**")

        try:
            for chunk, error in ai.generate_healthcare_response_stream(
                st.session_state.messages
            ):
                if error:
                    error_message = error
                    break

                if chunk:
                    full_response += chunk
                    response_placeholder.markdown(full_response + "▌")
        except Exception as e:
            logger.info(f"Generation interrupted or finished: {e}")
        finally:
            # If interrupted by Stop button, preserve and save whatever was generated!
            if error_message:
                response_placeholder.empty()
                st.error(error_message)
                if not ai.is_api_key_configured():
                    st.info(
                        "💡 Add your Gemini API key to the `.env` file:\n\n"
                        "```env\n"
                        "GEMINI_API_KEY=your_actual_gemini_api_key\n"
                        "```"
                    )
            elif full_response:
                response_placeholder.markdown(full_response)
                st.session_state.messages.append({"role": "assistant", "content": full_response})
                database.save_message(
                    st.session_state.session_id,
                    "assistant",
                    full_response
                )

# Footer reminder
st.markdown(
    """
    <div class="footer-note">
        ⚠️ AI Healthcare Chatbot provides educational guidance only. Always consult a licensed doctor for diagnosis and treatment.
    </div>
    """,
    unsafe_allow_html=True
)