"""
voice.py - Speech-to-Text (STT) and Text-to-Speech (TTS) utilities
"""

import os
import io
import tempfile
import time
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TTS_PROVIDER = os.getenv("TTS_PROVIDER", "gtts").lower()
STT_PROVIDER = os.getenv("STT_PROVIDER", "google").lower()


# ══════════════════════════════════════════════════════════════
# TEXT-TO-SPEECH
# ══════════════════════════════════════════════════════════════

def text_to_speech(text: str, output_path: str = None) -> str:
    """
    Convert text to an MP3 audio file.
    Returns the path to the generated audio file.
    """
    if output_path is None:
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        output_path = tmp.name
        tmp.close()

    if TTS_PROVIDER == "gtts":
        return _tts_gtts(text, output_path)
    elif TTS_PROVIDER == "elevenlabs":
        return _tts_elevenlabs(text, output_path)
    else:
        return _tts_gtts(text, output_path)


def _tts_gtts(text: str, output_path: str) -> str:
    """Google Text-to-Speech (free)."""
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang="en", slow=False)
        tts.save(output_path)
        return output_path
    except Exception as e:
        print(f"[TTS Error - gTTS] {e}")
        return None


def _tts_elevenlabs(text: str, output_path: str) -> str:
    """ElevenLabs TTS (high quality)."""
    try:
        import requests
        api_key = os.getenv("ELEVENLABS_API_KEY")
        voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": api_key
        }
        payload = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {"stability": 0.5, "similarity_boost": 0.75}
        }
        resp = requests.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        with open(output_path, "wb") as f:
            f.write(resp.content)
        return output_path
    except Exception as e:
        print(f"[TTS Error - ElevenLabs] {e} — falling back to gTTS")
        return _tts_gtts(text, output_path)


def get_audio_html(audio_path: str, autoplay: bool = False) -> str:
    """Return an HTML audio player string for Streamlit st.markdown()."""
    if not audio_path or not os.path.exists(audio_path):
        return ""
    with open(audio_path, "rb") as f:
        audio_bytes = f.read()
    import base64
    b64 = base64.b64encode(audio_bytes).decode()
    autoplay_attr = "autoplay" if autoplay else ""
    return f"""
    <audio {autoplay_attr} controls style="width:100%; margin: 0.5rem 0;">
      <source src="data:audio/mp3;base64,{b64}" type="audio/mpeg">
    </audio>
    """


# ══════════════════════════════════════════════════════════════
# SPEECH-TO-TEXT
# ══════════════════════════════════════════════════════════════

def transcribe_audio(audio_data) -> str:
    """
    Convert audio bytes or file path to text.
    audio_data: bytes or str (file path)
    Returns transcribed text string.
    """
    if STT_PROVIDER == "whisper":
        return _stt_whisper(audio_data)
    else:
        return _stt_google(audio_data)


def _stt_google(audio_data) -> str:
    """Google Speech Recognition (free, requires internet)."""
    try:
        import speech_recognition as sr

        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 300
        recognizer.dynamic_energy_threshold = True

        # Handle bytes input
        if isinstance(audio_data, bytes):
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_data)
                tmp_path = tmp.name
            with sr.AudioFile(tmp_path) as source:
                audio = recognizer.record(source)
            os.unlink(tmp_path)
        elif isinstance(audio_data, str) and os.path.exists(audio_data):
            with sr.AudioFile(audio_data) as source:
                audio = recognizer.record(source)
        else:
            return ""

        text = recognizer.recognize_google(audio)
        return text

    except Exception as e:
        print(f"[STT Error - Google SR] {e}")
        return ""


def _stt_whisper(audio_data) -> str:
    """OpenAI Whisper API (paid, very accurate)."""
    try:
        from openai import OpenAI
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

        if isinstance(audio_data, bytes):
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp.write(audio_data)
                tmp_path = tmp.name
        else:
            tmp_path = audio_data

        with open(tmp_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="text"
            )
        if isinstance(audio_data, bytes):
            os.unlink(tmp_path)
        return transcript

    except Exception as e:
        print(f"[STT Error - Whisper] {e} — falling back to Google SR")
        return _stt_google(audio_data)


def record_microphone(duration: int = 30) -> bytes:
    """
    Record audio from microphone for up to `duration` seconds.
    Returns raw WAV bytes.
    NOTE: This requires PyAudio and a microphone.
    In Streamlit Cloud, use streamlit-mic-recorder instead.
    """
    try:
        import speech_recognition as sr
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=duration, phrase_time_limit=duration)
        return audio.get_wav_data()
    except Exception as e:
        print(f"[Microphone Error] {e}")
        return b""
