"""
app.py - AI Mock Interviewer - Main Streamlit Application

Run with: streamlit run app.py
"""

import streamlit as st
import os
import uuid
import time
import json
import tempfile
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# ── Page config (must be first Streamlit call) ────────────────────────────────
st.set_page_config(
    page_title="AI Mock Interviewer",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  /* ─── Global ─── */
  [data-testid="stAppViewContainer"] { background: #0f1117; }
  .main .block-container { padding: 2rem 2rem 4rem; max-width: 1000px; }

  /* ─── Hero header ─── */
  .hero-title {
    font-size: 2.8rem; font-weight: 700; text-align: center;
    background: linear-gradient(135deg, #6C63FF, #48CAE4);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 0.25rem;
  }
  .hero-subtitle {
    text-align: center; color: #888; font-size: 1.05rem; margin-bottom: 2rem;
  }

  /* ─── Role cards ─── */
  .role-card {
    background: #1a1d2e; border: 1px solid #2d3154;
    border-radius: 12px; padding: 1.25rem 1.5rem;
    cursor: pointer; transition: all 0.2s;
    margin-bottom: 0.75rem;
  }
  .role-card:hover { border-color: #6C63FF; background: #1e2035; }
  .role-card.selected { border-color: #6C63FF; background: #1e2035; box-shadow: 0 0 0 2px #6C63FF33; }

  /* ─── Question box ─── */
  .question-box {
    background: linear-gradient(135deg, #1a1d2e, #1e2035);
    border: 1px solid #6C63FF55; border-radius: 12px;
    padding: 1.5rem 2rem; margin: 1rem 0;
    font-size: 1.15rem; line-height: 1.7; color: #e0e0ff;
  }

  /* ─── Score cards ─── */
  .score-card {
    background: #1a1d2e; border-radius: 12px; padding: 1rem;
    text-align: center; border: 1px solid #2d3154;
  }
  .score-value {
    font-size: 2.5rem; font-weight: 700; line-height: 1;
  }
  .score-label { color: #888; font-size: 0.85rem; margin-top: 0.25rem; }

  /* ─── Progress bar ─── */
  .stProgress > div > div > div > div {
    background: linear-gradient(90deg, #6C63FF, #48CAE4);
  }

  /* ─── Feedback section ─── */
  .feedback-section {
    background: #1a1d2e; border-radius: 12px; padding: 1.25rem 1.5rem;
    border: 1px solid #2d3154; margin: 0.75rem 0;
  }
  .feedback-section h4 { color: #6C63FF; margin-top: 0; font-size: 1rem; }

  /* ─── Status badge ─── */
  .status-badge {
    display: inline-block; padding: 0.3rem 0.9rem; border-radius: 20px;
    font-size: 0.85rem; font-weight: 600; margin: 0.25rem;
  }
  .badge-ready   { background: #1b4332; color: #52d696; border: 1px solid #52d696; }
  .badge-working { background: #3b2f00; color: #f9ca24; border: 1px solid #f9ca24; }
  .badge-needs   { background: #3b0000; color: #ff6b6b; border: 1px solid #ff6b6b; }

  /* ─── Sidebar ─── */
  [data-testid="stSidebar"] { background: #0d0f1a; border-right: 1px solid #1e2035; }
</style>
""", unsafe_allow_html=True)


# ── Imports (after page config) ───────────────────────────────────────────────
from ai_engine import JOB_ROLES, generate_questions, evaluate_answer, generate_summary
from voice import text_to_speech, transcribe_audio, get_audio_html
from database import save_session, save_answer, save_summary, get_recent_sessions


# ── Session state initialization ──────────────────────────────────────────────
def init_state():
    defaults = {
        "page": "home",           # home | setup | interview | results | history
        "session_id": None,
        "job_role": None,
        "questions": [],
        "current_q": 0,
        "answers": [],
        "evaluations": [],
        "qa_pairs": [],
        "summary": None,
        "tts_path": None,
        "num_questions": 5,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ══════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🎤 AI Interviewer")
    st.markdown("---")

    if st.button("🏠 Home", use_container_width=True):
        st.session_state.page = "home"
        st.rerun()

    if st.button("📋 New Interview", use_container_width=True):
        st.session_state.page = "setup"
        st.rerun()

    if st.button("📊 History", use_container_width=True):
        st.session_state.page = "history"
        st.rerun()

    st.markdown("---")
    st.markdown("### Settings")
    n_q = st.slider("Questions per session", 3, 10, 5, key="num_q_slider")
    st.session_state.num_questions = n_q

    st.markdown("---")
    provider = os.getenv("AI_PROVIDER", "gemini").upper()
    tts = os.getenv("TTS_PROVIDER", "gtts").upper()
    stt = os.getenv("STT_PROVIDER", "google").upper()
    st.markdown(f"""
    <small style='color:#666'>
    🧠 AI: **{provider}**<br>
    🔊 TTS: **{tts}**<br>
    🎙️ STT: **{stt}**
    </small>
    """, unsafe_allow_html=True)

    if st.session_state.page == "interview":
        st.markdown("---")
        progress = (st.session_state.current_q) / max(len(st.session_state.questions), 1)
        st.progress(progress)
        st.markdown(f"<small style='color:#888'>Question {st.session_state.current_q} of {len(st.session_state.questions)}</small>", unsafe_allow_html=True)

        if st.button("⏹️ End Interview Early", use_container_width=True, type="secondary"):
            st.session_state.page = "results"
            st.rerun()


# ══════════════════════════════════════════════════════════════
# PAGE: HOME
# ══════════════════════════════════════════════════════════════
def page_home():
    st.markdown('<div class="hero-title">🎤 AI Mock Interviewer</div>', unsafe_allow_html=True)
    st.markdown('<div class="hero-subtitle">Practice real interviews with AI-powered questions, voice interaction, and detailed feedback</div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div class="feedback-section">
          <h4>🎯 Smart Questions</h4>
          <p style='color:#aaa;font-size:0.9rem'>AI generates role-specific technical and behavioral questions tailored to your job.</p>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div class="feedback-section">
          <h4>🎙️ Voice Interview</h4>
          <p style='color:#aaa;font-size:0.9rem'>Hear questions read aloud. Answer by voice or text. Transcription included.</p>
        </div>""", unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div class="feedback-section">
          <h4>📊 Instant Feedback</h4>
          <p style='color:#aaa;font-size:0.9rem'>Get scored on technical accuracy, communication, and receive a model answer.</p>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col_a, col_b, col_c = st.columns([1, 2, 1])
    with col_b:
        if st.button("🚀 Start Mock Interview", use_container_width=True, type="primary"):
            st.session_state.page = "setup"
            st.rerun()


# ══════════════════════════════════════════════════════════════
# PAGE: SETUP — Role selection
# ══════════════════════════════════════════════════════════════
def page_setup():
    st.markdown("## 📋 Choose Your Role")
    st.markdown("Select the job role you want to practice for:")

    # Grid of role cards
    roles = list(JOB_ROLES.items())
    cols = st.columns(2)
    for i, (role_name, role_info) in enumerate(roles):
        with cols[i % 2]:
            selected = st.session_state.job_role == role_name
            card_class = "role-card selected" if selected else "role-card"
            skills_preview = ", ".join(role_info["skills"][:3]) + "..."
            if st.button(
                f"{role_info['icon']} {role_name}  \n`{skills_preview}`",
                key=f"role_{role_name}",
                use_container_width=True,
                type="primary" if selected else "secondary"
            ):
                st.session_state.job_role = role_name
                st.rerun()

    if st.session_state.job_role:
        st.markdown(f"---\n✅ Selected: **{st.session_state.job_role}**")
        role = JOB_ROLES[st.session_state.job_role]
        st.markdown(f"**Key skills:** {', '.join(role['skills'])}")

        col1, col2 = st.columns([3, 1])
        with col1:
            if st.button("🎤 Start Interview", use_container_width=True, type="primary"):
                _start_interview()
        with col2:
            if st.button("← Back", use_container_width=True):
                st.session_state.page = "home"
                st.rerun()


def _start_interview():
    """Initialize a new interview session."""
    with st.spinner("Generating interview questions..."):
        session_id = str(uuid.uuid4())[:8]
        st.session_state.session_id = session_id
        st.session_state.current_q = 0
        st.session_state.answers = []
        st.session_state.evaluations = []
        st.session_state.qa_pairs = []
        st.session_state.summary = None

        questions = generate_questions(
            st.session_state.job_role,
            num_questions=st.session_state.num_questions
        )
        st.session_state.questions = questions

        save_session(session_id, st.session_state.job_role)
        st.session_state.page = "interview"
        st.rerun()


# ══════════════════════════════════════════════════════════════
# PAGE: INTERVIEW
# ══════════════════════════════════════════════════════════════
def page_interview():
    questions = st.session_state.questions
    current_q = st.session_state.current_q

    if current_q >= len(questions):
        _finish_interview()
        return

    q_num = current_q + 1
    question = questions[current_q]

    st.markdown(f"## Interview — {st.session_state.job_role}")
    st.markdown(f"**Question {q_num} of {len(questions)}**")
    st.progress(current_q / len(questions))

    # ── Question display ──
    st.markdown(f'<div class="question-box">❓ {question}</div>', unsafe_allow_html=True)

    # ── TTS: Read question aloud ──
    with st.expander("🔊 Listen to question", expanded=True):
        col1, col2 = st.columns([3, 1])
        with col1:
            if st.button("▶ Play Question Aloud", key=f"tts_btn_{current_q}"):
                with st.spinner("Generating audio..."):
                    tts_path = text_to_speech(f"Question {q_num}. {question}")
                    if tts_path:
                        st.session_state.tts_path = tts_path
                        st.rerun()

        if st.session_state.tts_path:
            audio_html = get_audio_html(st.session_state.tts_path, autoplay=False)
            if audio_html:
                st.markdown(audio_html, unsafe_allow_html=True)

    st.markdown("---")

    # ── Answer input modes ──
    st.markdown("### 💬 Your Answer")
    answer_mode = st.radio(
        "How would you like to answer?",
        ["⌨️ Type your answer", "🎙️ Upload audio file"],
        horizontal=True,
        key=f"mode_{current_q}"
    )

    user_answer = ""

    if answer_mode == "⌨️ Type your answer":
        user_answer = st.text_area(
            "Type your answer here:",
            height=180,
            placeholder="Be specific. Use the STAR method for behavioral questions (Situation, Task, Action, Result)...",
            key=f"text_answer_{current_q}"
        )

    else:  # Upload audio
        st.info("💡 Record your answer using your phone's voice recorder or any recording app, then upload the file.")
        uploaded = st.file_uploader(
            "Upload audio file (WAV, MP3, M4A)",
            type=["wav", "mp3", "m4a", "ogg"],
            key=f"audio_upload_{current_q}"
        )
        if uploaded:
            with st.spinner("Transcribing your answer..."):
                audio_bytes = uploaded.read()
                transcribed = transcribe_audio(audio_bytes)
                if transcribed:
                    user_answer = transcribed
                    st.success(f"✅ Transcribed: *{transcribed}*")
                else:
                    st.error("Could not transcribe audio. Please type your answer instead.")

    # ── Submit button ──
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        submit_btn = st.button(
            "✅ Submit Answer & Get Feedback",
            use_container_width=True,
            type="primary",
            disabled=not user_answer.strip()
        )
    with col2:
        skip_btn = st.button("⏭️ Skip Question", use_container_width=True)
    with col3:
        st.markdown(f"<br><small style='color:#666'>Session: {st.session_state.session_id}</small>", unsafe_allow_html=True)

    if submit_btn and user_answer.strip():
        _process_answer(question, user_answer)

    if skip_btn:
        st.session_state.answers.append("[Skipped]")
        st.session_state.evaluations.append(None)
        st.session_state.qa_pairs.append({
            "question": question, "answer": "[Skipped]", "score": 0
        })
        st.session_state.current_q += 1
        st.session_state.tts_path = None
        st.rerun()

    # ── Show last evaluation if available ──
    if st.session_state.evaluations and current_q > 0:
        last_eval = st.session_state.evaluations[-1]
        if last_eval:
            with st.expander("📋 View Last Answer Feedback", expanded=False):
                _display_evaluation(last_eval, questions[current_q - 1])


def _process_answer(question: str, answer: str):
    """Evaluate answer and advance to next question."""
    with st.spinner("🤔 AI is evaluating your answer..."):
        evaluation = evaluate_answer(
            st.session_state.job_role, question, answer
        )

        st.session_state.answers.append(answer)
        st.session_state.evaluations.append(evaluation)
        st.session_state.qa_pairs.append({
            "question": question,
            "answer": answer,
            "score": evaluation.get("overall_score", 5)
        })

        save_answer(
            st.session_state.session_id,
            st.session_state.current_q + 1,
            question, answer, evaluation
        )

    # Move to next question or finish
    st.session_state.current_q += 1
    st.session_state.tts_path = None

    if st.session_state.current_q >= len(st.session_state.questions):
        _finish_interview()
    else:
        # Show feedback before advancing
        _show_answer_feedback(evaluation, question)


def _show_answer_feedback(evaluation: dict, question: str):
    """Display feedback for the just-submitted answer."""
    st.success("✅ Answer submitted! Here's your feedback:")
    _display_evaluation(evaluation, question)

    q_remaining = len(st.session_state.questions) - st.session_state.current_q
    if q_remaining > 0:
        if st.button(f"➡️ Next Question ({q_remaining} remaining)", type="primary", use_container_width=True):
            st.rerun()


def _display_evaluation(evaluation: dict, question: str):
    """Render a score card + feedback for a single answer."""
    if not evaluation:
        return

    # Scores row
    c1, c2, c3 = st.columns(3)
    score_colors = {
        range(1, 4): "#ff6b6b",
        range(4, 7): "#f9ca24",
        range(7, 11): "#52d696"
    }

    def score_color(s):
        if s <= 3: return "#ff6b6b"
        if s <= 6: return "#f9ca24"
        return "#52d696"

    with c1:
        s = evaluation.get("overall_score", 0)
        st.markdown(f"""
        <div class="score-card">
          <div class="score-value" style="color:{score_color(s)}">{s}/10</div>
          <div class="score-label">Overall Score</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        s = evaluation.get("technical_score", 0)
        st.markdown(f"""
        <div class="score-card">
          <div class="score-value" style="color:{score_color(s)}">{s}/10</div>
          <div class="score-label">Technical Score</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        s = evaluation.get("communication_score", 0)
        st.markdown(f"""
        <div class="score-card">
          <div class="score-value" style="color:{score_color(s)}">{s}/10</div>
          <div class="score-label">Communication</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Strengths
    strengths = evaluation.get("strengths", [])
    if strengths:
        st.markdown('<div class="feedback-section"><h4>✅ Strengths</h4>', unsafe_allow_html=True)
        for s in strengths:
            st.markdown(f"• {s}")
        st.markdown("</div>", unsafe_allow_html=True)

    # Improvements
    improvements = evaluation.get("improvements", [])
    if improvements:
        st.markdown('<div class="feedback-section"><h4>🔧 Areas for Improvement</h4>', unsafe_allow_html=True)
        for i in improvements:
            st.markdown(f"• {i}")
        st.markdown("</div>", unsafe_allow_html=True)

    # Communication
    comm = evaluation.get("communication_feedback", "")
    if comm:
        st.markdown(f'<div class="feedback-section"><h4>🗣️ Communication Feedback</h4><p style="color:#ccc">{comm}</p></div>', unsafe_allow_html=True)

    # Suggested answer
    suggested = evaluation.get("suggested_answer", "")
    if suggested:
        with st.expander("💡 See a Model Answer"):
            st.markdown(f"*{suggested}*")


def _finish_interview():
    """Move to results page."""
    st.session_state.page = "results"
    st.rerun()


# ══════════════════════════════════════════════════════════════
# PAGE: RESULTS
# ══════════════════════════════════════════════════════════════
def page_results():
    st.markdown("## 📊 Interview Results")

    if not st.session_state.qa_pairs:
        st.warning("No answers recorded. Start a new interview.")
        if st.button("Start New Interview"):
            st.session_state.page = "setup"
            st.rerun()
        return

    # Generate summary if not done
    if not st.session_state.summary:
        with st.spinner("Generating your interview summary..."):
            summary = generate_summary(
                st.session_state.job_role,
                st.session_state.qa_pairs
            )
            st.session_state.summary = summary
            save_summary(st.session_state.session_id, summary)

    summary = st.session_state.summary

    # ── Readiness badge ──
    readiness = summary.get("readiness_level", "Needs Work")
    badge_class = {
        "Interview Ready": "badge-ready",
        "Exceptional": "badge-ready",
        "Almost Ready": "badge-working",
        "Needs Work": "badge-needs",
        "Not Ready": "badge-needs"
    }.get(readiness, "badge-working")

    avg = summary.get("average_score", 0)
    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown(f"### {st.session_state.job_role} Interview")
        st.markdown(f'<span class="status-badge {badge_class}">{readiness}</span>', unsafe_allow_html=True)
    with col2:
        color = "#52d696" if avg >= 7 else "#f9ca24" if avg >= 5 else "#ff6b6b"
        st.markdown(f"""
        <div class="score-card">
          <div class="score-value" style="color:{color}">{avg:.1f}/10</div>
          <div class="score-label">Average Score</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")

    # ── Overall feedback ──
    overall = summary.get("overall_feedback", "")
    if overall:
        st.markdown(f'<div class="feedback-section"><h4>📝 Overall Feedback</h4><p style="color:#ccc">{overall}</p></div>', unsafe_allow_html=True)

    # ── Highlight boxes ──
    kol1, kol2 = st.columns(2)
    with kol1:
        st.markdown(f"""
        <div class="feedback-section">
          <h4>💪 Key Strength</h4>
          <p style='color:#ccc'>{summary.get("key_strength", "")}</p>
        </div>""", unsafe_allow_html=True)
    with kol2:
        st.markdown(f"""
        <div class="feedback-section">
          <h4>🎯 Top Priority</h4>
          <p style='color:#ccc'>{summary.get("priority_improvement", "")}</p>
        </div>""", unsafe_allow_html=True)

    # ── Topics to study ──
    topics = summary.get("topics_to_study", [])
    if topics:
        st.markdown("### 📚 Recommended Study Topics")
        cols = st.columns(3)
        for i, topic in enumerate(topics):
            with cols[i % 3]:
                st.markdown(f"""
                <div style='background:#1a1d2e;border:1px solid #2d3154;border-radius:8px;
                            padding:0.75rem;margin:0.25rem 0;font-size:0.9rem;color:#aaa'>
                  📖 {topic}
                </div>""", unsafe_allow_html=True)

    # ── Per-question breakdown ──
    st.markdown("---")
    st.markdown("### 🔍 Question-by-Question Breakdown")

    for i, (qa, eval_) in enumerate(zip(st.session_state.qa_pairs, st.session_state.evaluations)):
        score = qa.get("score", 0)
        color = "#52d696" if score >= 7 else "#f9ca24" if score >= 5 else "#ff6b6b"
        with st.expander(f"Q{i+1}: {qa['question'][:80]}... — Score: {score}/10"):
            st.markdown(f"**Your Answer:** {qa['answer']}")
            if eval_:
                _display_evaluation(eval_, qa["question"])

    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Start New Interview", use_container_width=True, type="primary"):
            # Reset state
            for key in ["session_id", "job_role", "questions", "current_q",
                       "answers", "evaluations", "qa_pairs", "summary", "tts_path"]:
                st.session_state[key] = None if key != "current_q" else 0
            st.session_state.questions = []
            st.session_state.answers = []
            st.session_state.evaluations = []
            st.session_state.qa_pairs = []
            st.session_state.page = "setup"
            st.rerun()
    with col2:
        if st.button("📊 View History", use_container_width=True):
            st.session_state.page = "history"
            st.rerun()


# ══════════════════════════════════════════════════════════════
# PAGE: HISTORY
# ══════════════════════════════════════════════════════════════
def page_history():
    st.markdown("## 📊 Interview History")

    sessions = get_recent_sessions(20)

    if not sessions:
        st.info("No interview sessions yet. Complete your first interview!")
        if st.button("Start Interview"):
            st.session_state.page = "setup"
            st.rerun()
        return

    for s in sessions:
        avg = s.get("avg_score") or 0
        readiness = s.get("readiness") or "—"
        role = s.get("job_role", "Unknown")
        started = s.get("started_at", "")[:16].replace("T", " ")
        color = "#52d696" if avg >= 7 else "#f9ca24" if avg >= 5 else "#ff6b6b"

        st.markdown(f"""
        <div class="feedback-section" style="display:flex;justify-content:space-between;align-items:center">
          <div>
            <strong style='color:#e0e0ff'>{role}</strong>
            <small style='color:#666;display:block'>{started} · Session {s.get("session_id","")[:8]}</small>
          </div>
          <div style='text-align:right'>
            <span style='font-size:1.4rem;font-weight:700;color:{color}'>{avg:.1f}/10</span>
            <small style='color:#666;display:block'>{readiness}</small>
          </div>
        </div>""", unsafe_allow_html=True)

    if st.button("← Back to Home"):
        st.session_state.page = "home"
        st.rerun()


# ══════════════════════════════════════════════════════════════
# ROUTER
# ══════════════════════════════════════════════════════════════
page = st.session_state.page

if page == "home":
    page_home()
elif page == "setup":
    page_setup()
elif page == "interview":
    page_interview()
elif page == "results":
    page_results()
elif page == "history":
    page_history()
else:
    page_home()
