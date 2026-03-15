# 🎤 AI Mock Interviewer

A complete AI-powered mock interview system that conducts voice interviews, evaluates answers, and provides detailed feedback with scores.

---

## 🏗️ Project Structure

```
ai_mock_interviewer/
├── app.py              ← Main Streamlit application (UI + routing)
├── ai_engine.py        ← Question generation + answer evaluation (Gemini/OpenAI)
├── voice.py            ← Text-to-Speech + Speech-to-Text
├── database.py         ← SQLite storage for sessions and results
├── requirements.txt    ← Python dependencies
├── .env.example        ← Environment variables template
├── .env                ← Your actual API keys (create from .env.example)
└── setup.sh            ← One-click setup script
```

---

## ⚡ Quick Start

### Step 1 — Clone / download the project
```bash
cd ai_mock_interviewer
```

### Step 2 — Run setup (creates venv and installs packages)
```bash
bash setup.sh
```

Or manually:
```bash
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 3 — Get a free Gemini API key
1. Go to https://aistudio.google.com/app/apikey
2. Click "Create API Key"
3. Copy the key

### Step 4 — Configure your .env file
```bash
cp .env.example .env
```
Edit `.env`:
```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your-key-here
TTS_PROVIDER=gtts
STT_PROVIDER=google
```

### Step 5 — Run the app
```bash
source venv/bin/activate
streamlit run app.py
```

Open http://localhost:8501 in your browser.

---

## 🔑 API Keys — Where to Get Them

| Service | URL | Free Tier |
|---------|-----|-----------|
| Google Gemini | https://aistudio.google.com/app/apikey | ✅ Yes (generous) |
| OpenAI | https://platform.openai.com/api-keys | ❌ Paid |
| ElevenLabs TTS | https://elevenlabs.io | ✅ Limited free |

**Recommended for beginners:** Use Gemini (free) + gTTS (free) = $0 cost.

---

## 📦 Package Installation Reference

```bash
# Core app
pip install streamlit python-dotenv

# AI providers (install at least one)
pip install google-generativeai          # Gemini (recommended)
pip install openai                        # OpenAI

# Text-to-speech
pip install gtts pygame                   # Free option
pip install elevenlabs                    # Premium option

# Speech-to-text
pip install SpeechRecognition             # Google STT (free)
pip install pydub                         # Audio processing

# System audio (required for microphone)
# Ubuntu/Debian:
sudo apt-get install portaudio19-dev ffmpeg
pip install pyaudio

# macOS:
brew install portaudio ffmpeg
pip install pyaudio

# Windows:
pip install pipwin
pipwin install pyaudio

# Database + visualization
pip install sqlalchemy pandas plotly

# Audio recorder in browser (optional)
pip install streamlit-mic-recorder
```

---

## 🎯 How to Use (Step-by-Step)

### 1. Home Page
- Click **"Start Mock Interview"** to begin

### 2. Select Job Role
- Choose from: Java Developer, Python Developer, Data Analyst, Data Scientist, Frontend Developer, DevOps Engineer, HR Coordinator, Product Manager

### 3. Interview Session
- **Listen**: Click "▶ Play Question Aloud" to hear the question via TTS
- **Answer (Option A)**: Type your answer in the text box
- **Answer (Option B)**: Upload an audio file of your spoken answer
- Click **"Submit Answer & Get Feedback"**

### 4. Get Instant Feedback
After each answer you see:
- Overall Score (1-10)
- Technical Score (1-10)
- Communication Score (1-10)
- Strengths (bullet points)
- Areas for Improvement
- Model Answer (example of a great response)

### 5. Final Summary
After all questions:
- Average score across all answers
- Readiness level (Not Ready → Exceptional)
- Recommended study topics
- Question-by-question breakdown

### 6. History
- View all past sessions with scores in the History page

---

## 🔧 Configuration Options (.env)

```env
# AI Provider
AI_PROVIDER=gemini          # or: openai

# API Keys
GEMINI_API_KEY=xxx          # Google Gemini key
OPENAI_API_KEY=xxx          # OpenAI key (if using openai)

# Text-to-Speech
TTS_PROVIDER=gtts           # or: elevenlabs
ELEVENLABS_API_KEY=xxx      # Only if TTS_PROVIDER=elevenlabs

# Speech-to-Text
STT_PROVIDER=google         # or: whisper (OpenAI)

# Interview Settings
MAX_QUESTIONS=5             # Default questions per session
```

---

## 🎙️ Voice Recording — Two Options

### Option A: Upload Audio File (Works everywhere)
1. Record your answer on your phone using the built-in voice recorder
2. Transfer to your computer (AirDrop, email, USB)
3. Upload in the app — it auto-transcribes

### Option B: Browser Microphone (Requires setup)
Add to requirements.txt: `streamlit-mic-recorder`

Then in app.py, replace the upload section with:
```python
from streamlit_mic_recorder import mic_recorder

audio = mic_recorder(
    start_prompt="🎙️ Click to start recording",
    stop_prompt="⏹️ Stop recording",
    key=f"recorder_{current_q}"
)
if audio:
    user_answer = transcribe_audio(audio["bytes"])
```

### Option C: Microphone (local machine only)
```python
from voice import record_microphone
audio_bytes = record_microphone(duration=60)
user_answer = transcribe_audio(audio_bytes)
```

---

## 📊 Example Interview Session

```
Role: Python Developer

Q1: Explain the difference between a list and a tuple in Python.
    When would you choose one over the other?

Answer: "A list is mutable, meaning you can change its contents after creation.
         A tuple is immutable. I'd use a tuple for fixed data like coordinates
         or config values, and a list when the data changes. Tuples are also
         slightly faster and can be used as dictionary keys..."

Feedback:
  ✅ Overall Score: 8/10
  ✅ Technical Score: 9/10
  ✅ Communication Score: 7/10
  Strengths:
    - Correctly identified mutability as the core difference
    - Gave practical use case examples
    - Mentioned dictionary key use (advanced point)
  Improvements:
    - Could mention memory efficiency (tuples use less memory)
    - Discuss namedtuples for readability
  Model Answer: "Lists are mutable, ordered collections..."
```

---

## 🚀 Future Improvements

| Feature | Description | Difficulty |
|---------|-------------|------------|
| Real-time mic recording | WebRTC browser recording | Medium |
| Video interview mode | Webcam + body language analysis | Hard |
| Interview difficulty levels | Junior / Mid / Senior modes | Easy |
| Custom question upload | Users upload their own question banks | Easy |
| LangChain conversation memory | Multi-turn follow-up questions | Medium |
| Export PDF report | Download full interview report | Easy |
| Interview streaks | Gamification, daily practice goals | Medium |
| Peer comparison | Anonymous benchmark vs other users | Hard |
| LinkedIn Job Import | Paste job description, auto-tailor questions | Medium |
| GPT-4o voice mode | Real-time voice conversation | Hard |

---

## 🐛 Troubleshooting

**"ModuleNotFoundError: No module named 'pyaudio'"**
→ Install system deps first: `sudo apt-get install portaudio19-dev`

**"gTTS Error: Failed to connect"**
→ Check your internet connection (gTTS needs internet)

**"API quota exceeded"**
→ You've hit the free tier limit. Wait or upgrade the API plan.

**"Could not transcribe audio"**
→ Try typing your answer, or use a clearer recording

**App won't start on Windows**
→ Use `venv\Scripts\activate` instead of `source venv/bin/activate`

---

## 📄 License
MIT License — free to use, modify, and distribute.
