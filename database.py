"""
database.py - SQLite storage for interview sessions and results
"""

import sqlite3
import json
import os
from datetime import datetime
from pathlib import Path


DB_PATH = os.getenv("SQLITE_DB_PATH", "interview_results.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db():
    """Create tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT UNIQUE NOT NULL,
            job_role    TEXT NOT NULL,
            started_at  TEXT NOT NULL,
            ended_at    TEXT,
            total_questions INTEGER DEFAULT 0,
            avg_score   REAL DEFAULT 0.0,
            readiness   TEXT
        );

        CREATE TABLE IF NOT EXISTS answers (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      TEXT NOT NULL,
            question_number INTEGER NOT NULL,
            question_text   TEXT NOT NULL,
            answer_text     TEXT NOT NULL,
            comm_score      REAL,
            tech_score      REAL,
            overall_score   REAL,
            strengths       TEXT,
            improvements    TEXT,
            suggested_answer TEXT,
            comm_feedback   TEXT,
            created_at      TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );

        CREATE TABLE IF NOT EXISTS summaries (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id      TEXT UNIQUE NOT NULL,
            overall_feedback TEXT,
            topics_to_study TEXT,
            readiness_level TEXT,
            created_at      TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );
    """)

    conn.commit()
    conn.close()


def save_session(session_id: str, job_role: str):
    conn = get_connection()
    conn.execute(
        "INSERT OR IGNORE INTO sessions (session_id, job_role, started_at) VALUES (?, ?, ?)",
        (session_id, job_role, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def save_answer(session_id: str, q_num: int, question: str, answer: str, evaluation: dict):
    conn = get_connection()
    conn.execute("""
        INSERT INTO answers
        (session_id, question_number, question_text, answer_text,
         comm_score, tech_score, overall_score,
         strengths, improvements, suggested_answer, comm_feedback, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        session_id, q_num, question, answer,
        evaluation.get("communication_score", 0),
        evaluation.get("technical_score", 0),
        evaluation.get("overall_score", 0),
        json.dumps(evaluation.get("strengths", [])),
        json.dumps(evaluation.get("improvements", [])),
        evaluation.get("suggested_answer", ""),
        evaluation.get("communication_feedback", ""),
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()


def save_summary(session_id: str, summary: dict):
    conn = get_connection()
    conn.execute(
        "UPDATE sessions SET ended_at=?, total_questions=?, avg_score=?, readiness=? WHERE session_id=?",
        (
            datetime.now().isoformat(),
            summary.get("total_questions", 0),
            summary.get("average_score", 0),
            summary.get("readiness_level", ""),
            session_id
        )
    )
    conn.execute("""
        INSERT OR REPLACE INTO summaries
        (session_id, overall_feedback, topics_to_study, readiness_level, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        session_id,
        summary.get("overall_feedback", ""),
        json.dumps(summary.get("topics_to_study", [])),
        summary.get("readiness_level", ""),
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()


def get_recent_sessions(limit: int = 10) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM sessions ORDER BY started_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_session_answers(session_id: str) -> list:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM answers WHERE session_id=? ORDER BY question_number", (session_id,)
    ).fetchall()
    conn.close()
    results = []
    for row in rows:
        r = dict(row)
        r["strengths"] = json.loads(r["strengths"] or "[]")
        r["improvements"] = json.loads(r["improvements"] or "[]")
        results.append(r)
    return results


# Initialize on import
initialize_db()
