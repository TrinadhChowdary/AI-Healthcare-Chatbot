"""
database.py - SQLite Database Management for AI Healthcare Chatbot

Handles database initialization, message persistence, history retrieval,
session management (rename, pin, archive, delete, share) using SQLite
and parameterized queries.
"""

import sqlite3
import logging
from typing import List, Dict, Optional, Any

# Configure database filename and logging
DB_NAME = "healthcare_chatbot.db"
logger = logging.getLogger(__name__)


def get_connection(db_path: str = DB_NAME) -> sqlite3.Connection:
    """
    Establish and return a connection to the SQLite database.
    Enables WAL mode for concurrency and sets row factory for dict-like access.
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_NAME) -> bool:
    """
    Initializes SQLite tables:
    1. chat_history: stores individual messages per session.
    2. sessions_metadata: stores custom titles, pin status, archive status.
    """
    create_chat_table_sql = """
    CREATE TABLE IF NOT EXISTS chat_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id TEXT NOT NULL,
        role TEXT NOT NULL,
        message TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    create_metadata_table_sql = """
    CREATE TABLE IF NOT EXISTS sessions_metadata (
        session_id TEXT PRIMARY KEY,
        custom_title TEXT,
        is_pinned INTEGER DEFAULT 0,
        is_archived INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    create_indexes_sql = [
        "CREATE INDEX IF NOT EXISTS idx_session_id ON chat_history (session_id);",
        "CREATE INDEX IF NOT EXISTS idx_meta_pinned ON sessions_metadata (is_pinned);",
        "CREATE INDEX IF NOT EXISTS idx_meta_archived ON sessions_metadata (is_archived);"
    ]
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(create_chat_table_sql)
            cursor.execute(create_metadata_table_sql)
            for idx_sql in create_indexes_sql:
                cursor.execute(idx_sql)
            conn.commit()
        return True
    except sqlite3.Error as e:
        logger.error(f"Database initialization error: {e}")
        return False


def save_message(session_id: str, role: str, message: str, db_path: str = DB_NAME) -> bool:
    """Saves a single chat message (user or assistant) using parameterized queries."""
    if not session_id or not role or not message:
        return False

    insert_sql = """
    INSERT INTO chat_history (session_id, role, message)
    VALUES (?, ?, ?);
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(insert_sql, (session_id, role, message))
            conn.commit()
        return True
    except sqlite3.Error as e:
        logger.error(f"Error saving message for session {session_id}: {e}")
        return False


def get_chat_history(session_id: str, db_path: str = DB_NAME) -> List[Dict[str, Any]]:
    """Retrieves all messages for a given session_id in chronological order."""
    if not session_id:
        return []

    select_sql = """
    SELECT id, session_id, role, message, timestamp
    FROM chat_history
    WHERE session_id = ?
    ORDER BY id ASC;
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(select_sql, (session_id,))
            rows = cursor.fetchall()
            return [
                {
                    "id": row["id"],
                    "session_id": row["session_id"],
                    "role": row["role"],
                    "content": row["message"],
                    "message": row["message"],
                    "timestamp": row["timestamp"],
                }
                for row in rows
            ]
    except sqlite3.Error as e:
        logger.error(f"Error fetching chat history for session {session_id}: {e}")
        return []


def clear_chat_history(session_id: str, db_path: str = DB_NAME) -> bool:
    """Deletes all messages associated with a specific session_id."""
    if not session_id:
        return False

    delete_sql = "DELETE FROM chat_history WHERE session_id = ?;"
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(delete_sql, (session_id,))
            conn.commit()
        return True
    except sqlite3.Error as e:
        logger.error(f"Error clearing chat history for session {session_id}: {e}")
        return False


# -----------------------------------------------------------------------------
# Enhanced Session Management: Rename, Pin, Archive, Delete, Share
# -----------------------------------------------------------------------------

def rename_session(session_id: str, new_title: str, db_path: str = DB_NAME) -> bool:
    """Renames a session with a custom user-defined title."""
    if not session_id or not new_title.strip():
        return False

    sql = """
    INSERT INTO sessions_metadata (session_id, custom_title, updated_at)
    VALUES (?, ?, CURRENT_TIMESTAMP)
    ON CONFLICT(session_id) DO UPDATE SET
        custom_title = excluded.custom_title,
        updated_at = CURRENT_TIMESTAMP;
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (session_id, new_title.strip()))
            conn.commit()
        return True
    except sqlite3.Error as e:
        logger.error(f"Error renaming session {session_id}: {e}")
        return False


def toggle_pin_session(session_id: str, db_path: str = DB_NAME) -> bool:
    """Toggles the pinned status of a chat session (pins to top of sidebar)."""
    if not session_id:
        return False

    sql = """
    INSERT INTO sessions_metadata (session_id, is_pinned, updated_at)
    VALUES (?, 1, CURRENT_TIMESTAMP)
    ON CONFLICT(session_id) DO UPDATE SET
        is_pinned = CASE WHEN is_pinned = 1 THEN 0 ELSE 1 END,
        updated_at = CURRENT_TIMESTAMP;
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (session_id,))
            conn.commit()
        return True
    except sqlite3.Error as e:
        logger.error(f"Error toggling pin for session {session_id}: {e}")
        return False


def toggle_archive_session(session_id: str, db_path: str = DB_NAME) -> bool:
    """Toggles the archived status of a chat session."""
    if not session_id:
        return False

    sql = """
    INSERT INTO sessions_metadata (session_id, is_archived, updated_at)
    VALUES (?, 1, CURRENT_TIMESTAMP)
    ON CONFLICT(session_id) DO UPDATE SET
        is_archived = CASE WHEN is_archived = 1 THEN 0 ELSE 1 END,
        updated_at = CURRENT_TIMESTAMP;
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql, (session_id,))
            conn.commit()
        return True
    except sqlite3.Error as e:
        logger.error(f"Error toggling archive for session {session_id}: {e}")
        return False


def delete_session(session_id: str, db_path: str = DB_NAME) -> bool:
    """Permanently deletes all messages and metadata for a session."""
    if not session_id:
        return False

    sql_chat = "DELETE FROM chat_history WHERE session_id = ?;"
    sql_meta = "DELETE FROM sessions_metadata WHERE session_id = ?;"
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(sql_chat, (session_id,))
            cursor.execute(sql_meta, (session_id,))
            conn.commit()
        return True
    except sqlite3.Error as e:
        logger.error(f"Error deleting session {session_id}: {e}")
        return False


def get_all_sessions(
    limit: int = 25,
    include_archived: bool = False,
    only_archived: bool = False,
    db_path: str = DB_NAME
) -> List[Dict[str, Any]]:
    """
    Retrieves chat sessions with titles, pinned flags, and timestamps.
    Orders pinned chats first, followed by most recent activity.
    """
    archive_condition = ""
    if only_archived:
        archive_condition = "AND COALESCE(sm.is_archived, 0) = 1"
    elif not include_archived:
        archive_condition = "AND COALESCE(sm.is_archived, 0) = 0"

    query_sql = f"""
    SELECT 
        ch1.session_id,
        MIN(ch1.timestamp) as started_at,
        MAX(ch1.timestamp) as last_activity,
        COALESCE(sm.custom_title, (
            SELECT message FROM chat_history ch2 
            WHERE ch2.session_id = ch1.session_id AND ch2.role = 'user' 
            ORDER BY id ASC LIMIT 1
        )) as title,
        COALESCE(sm.is_pinned, 0) as is_pinned,
        COALESCE(sm.is_archived, 0) as is_archived
    FROM chat_history ch1
    LEFT JOIN sessions_metadata sm ON sm.session_id = ch1.session_id
    WHERE 1=1 {archive_condition}
    GROUP BY ch1.session_id
    ORDER BY is_pinned DESC, last_activity DESC
    LIMIT ?;
    """
    try:
        with get_connection(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(query_sql, (limit,))
            rows = cursor.fetchall()
            sessions = []
            for row in rows:
                title = row["title"] or "Health Consultation"
                title = title.strip().replace("\n", " ")
                if len(title) > 30:
                    title = title[:27] + "..."
                sessions.append({
                    "session_id": row["session_id"],
                    "title": title,
                    "preview": title,
                    "is_pinned": bool(row["is_pinned"]),
                    "is_archived": bool(row["is_archived"]),
                    "started_at": row["started_at"],
                    "last_activity": row["last_activity"],
                })
            return sessions
    except sqlite3.Error as e:
        logger.error(f"Error fetching session list: {e}")
        return []


def get_session_transcript(session_id: str, db_path: str = DB_NAME) -> str:
    """Generates a shareable Markdown transcript for the session."""
    history = get_chat_history(session_id, db_path)
    if not history:
        return "No conversation history found for this session."

    transcript_lines = [
        "# 🏥 Healthcare Consultation Transcript",
        f"**Session ID:** `{session_id}`",
        f"**Date:** {history[0]['timestamp']}",
        "---",
        ""
    ]
    for msg in history:
        author = "🧑‍💻 **User**" if msg["role"] == "user" else "🏥 **AI Healthcare Assistant**"
        transcript_lines.append(f"{author} ({msg['timestamp']}):\n")
        transcript_lines.append(f"{msg['content']}\n")
        transcript_lines.append("---\n")

    transcript_lines.append(
        "\n*⚠️ Disclaimer: This consultation summary is for informational and educational "
        "purposes only. It is not a clinical diagnosis or treatment plan.*"
    )
    return "\n".join(transcript_lines)
