"""
test_app.py - Automated Unit & Integration Tests for AI Healthcare Chatbot
"""

import os
import sys
import uuid
import sqlite3

# Ensure stdout handles UTF-8 on Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

print("=" * 60)
print("1. TESTING DATABASE OPERATIONS (database.py)")
print("=" * 60)

import database

# Test DB initialization
assert database.init_db(), "Database initialization failed"
print("[OK] database.init_db() succeeded")

# Test saving messages in isolated sessions
session_a = f"test_session_{uuid.uuid4()}"
session_b = f"test_session_{uuid.uuid4()}"

assert database.save_message(session_a, "user", "I have a headache"), "Failed to save user message in session A"
assert database.save_message(session_a, "assistant", "Headaches can have several causes."), "Failed to save assistant message in session A"
assert database.save_message(session_b, "user", "What can I do for a mild fever?"), "Failed to save user message in session B"
print("[OK] database.save_message() succeeded across multiple sessions")

# Test get_chat_history
history_a = database.get_chat_history(session_a)
assert len(history_a) == 2, f"Expected 2 messages in session A, got {len(history_a)}"
assert history_a[0]["role"] == "user"
assert history_a[0]["content"] == "I have a headache"
assert history_a[1]["role"] == "assistant"
print(f"[OK] database.get_chat_history() retrieved {len(history_a)} messages correctly")

# Test session isolation
history_b = database.get_chat_history(session_b)
assert len(history_b) == 1, f"Expected 1 message in session B, got {len(history_b)}"
assert history_b[0]["content"] == "What can I do for a mild fever?"
print("[OK] Session isolation verified: Session A and Session B do not mix")

# Test Session Management Actions (Share, Rename, Pin, Archive, Delete)
assert database.rename_session(session_a, "Custom Headache Followup"), "Failed to rename session"
all_sess = database.get_all_sessions(limit=20)
found_sess = [s for s in all_sess if s["session_id"] == session_a]
assert found_sess and found_sess[0]["title"] == "Custom Headache Followup", "Rename verification failed"
print("[OK] database.rename_session() succeeded")

assert database.toggle_pin_session(session_a), "Failed to toggle pin"
all_sess = database.get_all_sessions(limit=20)
found_sess = [s for s in all_sess if s["session_id"] == session_a]
assert found_sess and found_sess[0]["is_pinned"] == True, "Pin verification failed"
print("[OK] database.toggle_pin_session() succeeded (pinned to top)")

assert database.toggle_archive_session(session_a), "Failed to archive session"
active_sess = database.get_all_sessions(limit=20, include_archived=False)
assert not any(s["session_id"] == session_a for s in active_sess), "Archived session still in active list"
archived_sess = database.get_all_sessions(limit=20, only_archived=True)
assert any(s["session_id"] == session_a for s in archived_sess), "Archived session not in archive list"
print("[OK] database.toggle_archive_session() succeeded")

transcript = database.get_session_transcript(session_a)
assert "Healthcare Consultation Transcript" in transcript
assert "I have a headache" in transcript
print("[OK] database.get_session_transcript() generated shareable Markdown")

assert database.delete_session(session_a), "Failed to delete session"
assert len(database.get_chat_history(session_a)) == 0, "Session messages were not deleted"
print("[OK] database.delete_session() permanently removed session")

# Clean up session B
database.delete_session(session_b)

print("\n" + "=" * 60)
print("2. TESTING AI MODULE & STREAMING INFERENCE (ai.py)")
print("=" * 60)

import ai

print(f"API key configured status: {ai.is_api_key_configured()}")
print(f"Configured model: {ai.get_configured_model()}")

test_messages = [
    {"role": "user", "content": "I have a cough and mild sore throat."}
]

reply, error = ai.generate_healthcare_response(test_messages)
if ai.is_api_key_configured():
    assert reply is not None, f"Expected non-empty reply, got error: {error}"
    print(f"[OK] Live AI response received successfully ({len(reply)} chars)")
else:
    assert error is not None
    print(f"[OK] Graceful error handling for missing key verified: {error}")

# Test System Prompt content rules
assert "EDUCATIONAL PURPOSE ONLY" in ai.HEALTHCARE_SYSTEM_PROMPT
assert "NO DEFINITIVE DIAGNOSES" in ai.HEALTHCARE_SYSTEM_PROMPT
assert "NO PRESCRIPTION MEDICATION" in ai.HEALTHCARE_SYSTEM_PROMPT
assert "RECOGNIZE RED FLAGS & EMERGENCIES" in ai.HEALTHCARE_SYSTEM_PROMPT
print("[OK] Healthcare safety guidelines confirmed in system prompt")

print("\n" + "=" * 60)
print("3. TESTING APP IMPORTS")
print("=" * 60)

import streamlit
print("[OK] Streamlit package imported successfully:", streamlit.__version__)

import dotenv
print("[OK] python-dotenv package imported successfully")

print("\n" + "=" * 60)
print("ALL AUTOMATED TESTS PASSED SUCCESSFULLY! 🚀")
print("=" * 60)
