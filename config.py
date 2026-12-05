import os
import logging
from pathlib import Path
from dotenv import load_dotenv

# Loyiha bazaviy papkasi
BASE_DIR = Path(__file__).resolve().parent

# .env faylini xavfsiz yuklash
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR.parent / ".env")

# --- LOGGING TIZIMI (Production standart) ---
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler(LOG_DIR / "jarvis.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("JarvisCore")

# --- XAVFSIZLIK VA API SOZLAMALARI ---
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY or not GROQ_API_KEY.startswith("gsk_"):
    logger.critical("GROQ_API_KEY topilmadi yoki noto'g'ri formatda!")
    raise RuntimeError("Xavfsizlik xatosi: Yaroqli GROQ_API_KEY .env faylida ko'rsatilishi shart.")

# LLM sozlamalari
LLM_MODEL = "llama-3.3-70b-versatile"
LLM_TIMEOUT = 12.0           # Tarmoq osilib qolmasligi uchun maksimal kutish vaqti
MAX_INPUT_LENGTH = 500       # Prompt injection va token ortiqcha sarfini cheklash
MAX_HISTORY_MESSAGES = 10

# Audio va Mikrofon sozlamalari
MIC_INDEX = 1
ENERGY_THRESHOLD = 150
PAUSE_THRESHOLD = 1.3
NON_SPEAKING_DURATION = 0.6

# TTS sozlamalari
ONLINE_TTS_VOICE = "uz-UZ-SardorNeural"
OFFLINE_TTS_MODEL = "facebook/mms-tts-uzb-script_cyrillic"

# Ruxsat etilgan xavfsiz veb-saytlar (Whitelist - Prompt injection himoyasi)
ALLOWED_SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "telegram": "https://web.telegram.org",
}


def sanitize_user_input(text: str) -> str:
    """Kiruvchi matnni tozalaydi va uzunligini xavfsiz chegaralaydi."""
    if not text or not isinstance(text, str):
        return ""
    cleaned = " ".join(text.strip().split())
    return cleaned[:MAX_INPUT_LENGTH]