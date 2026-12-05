import io
import re
import speech_recognition as sr
from groq import Groq

from config import (
    GROQ_API_KEY,
    MIC_INDEX,
    ENERGY_THRESHOLD,
    NON_SPEAKING_DURATION,
    sanitize_user_input,
    logger,
)

client = Groq(api_key=GROQ_API_KEY)
WAKE_WORDS = ("jarvis", "darvis", "jarbis", "servis", "aloqa", "salom", "janob")

# O'zbekcha talaffuzda Whisper/Google ko'p adashtiradigan texnik va umumiy so'zlar lug'ati
PHONETIC_CORRECTIONS = {
    r"\b(payton|aytin|paytin|paiton|fayton)\b": "Python",
    r"\b(daslari|darslar|daslar)\b": "darslari",
    r"\b(yutub|ютуб|yutubdan)\b": "YouTube",
    r"\b(gugl|гугл)\b": "Google",
    r"\b(gitxab|гитхаб|git hab)\b": "GitHub",
    r"\b(djangо|jango|jangov)\b": "Django",
    r"\b(skrin shot|skrenshot)\b": "skrinshot",
}


def _fix_uzbek_phonetics(text: str) -> str:
    """STT qaytargan matndagi texnik atamalar va talaffuz xatolarini to'g'rilaydi."""
    if not text:
        return ""
    fixed = text
    for pattern, replacement in PHONETIC_CORRECTIONS.items():
        fixed = re.sub(pattern, replacement, fixed, flags=re.IGNORECASE)
    return fixed


def _recognize_google_uz(recognizer: sr.Recognizer, audio: sr.AudioData) -> str:
    """Wake-word uchun tezkor Google uz-UZ."""
    try:
        raw_text = recognizer.recognize_google(audio, language="uz-UZ")
        return sanitize_user_input(raw_text)
    except (sr.UnknownValueError, sr.RequestError):
        return ""


def _recognize_groq_whisper(audio: sr.AudioData) -> str:
    """Asosiy buyruqlar uchun Whisper-large-v3-turbo."""
    try:
        wav_bytes = io.BytesIO(audio.get_wav_data())
        wav_bytes.name = "command.wav"

        transcription = client.audio.transcriptions.create(
            file=wav_bytes,
            model="whisper-large-v3-turbo",
            language="uz",
            prompt=(
                "Assalomu alaykum Jarvis. Python darslari, Django, YouTube, Google, "
                "GitHub, Telegram, kompyuter, soat necha bo'ldi, skrinshot ol."
            ),
        )
        cleaned = sanitize_user_input(transcription.text)
        return _fix_uzbek_phonetics(cleaned)
    except Exception as e:
        logger.error(f"Groq Whisper STT xatosi: {e}")
        return ""


def _create_recognizer(pause_threshold: float, non_speaking: float) -> sr.Recognizer:
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = ENERGY_THRESHOLD
    recognizer.dynamic_energy_threshold = False
    recognizer.pause_threshold = pause_threshold
    recognizer.non_speaking_duration = non_speaking
    return recognizer


def listen() -> str:
    """Foydalanuvchi buyrug'ini to'liq eshitadi (Groq Whisper + Google fallback)."""
    recognizer = _create_recognizer(
        pause_threshold=1.5,
        non_speaking=NON_SPEAKING_DURATION,
    )

    with sr.Microphone(device_index=MIC_INDEX) as source:
        logger.info("Buyruq eshitilmoqda...")
        try:
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=15)
            logger.info("Audio tahlil qilinmoqda...")

            text = _recognize_groq_whisper(audio)
            if not text:
                text = _fix_uzbek_phonetics(_recognize_google_uz(recognizer, audio))

            if text:
                logger.info(f"Foydalanuvchi buyrug'i: {text}")
            return text
        except sr.WaitTimeoutError:
            logger.info("Vaqt tugadi, ovoz eshitilmadi.")
            return ""
        except Exception as e:
            logger.error(f"STT listen xatosi: {e}")
            return ""


def listen_for_wake_word() -> bool:
    """Kutish rejimida 'Salom' yoki 'Jarvis' so'zini kutadi."""
    recognizer = _create_recognizer(pause_threshold=0.7, non_speaking=0.4)

    with sr.Microphone(device_index=MIC_INDEX) as source:
        try:
            audio = recognizer.listen(source, timeout=4, phrase_time_limit=4)
            text = _recognize_google_uz(recognizer, audio).lower()

            if text and any(word in text for word in WAKE_WORDS):
                logger.info(f"Wake-word aniqlandi: '{text}'")
                return True
        except sr.WaitTimeoutError:
            pass
        except Exception as e:
            logger.error(f"STT wake_word xatosi: {e}")
            return False

    return False