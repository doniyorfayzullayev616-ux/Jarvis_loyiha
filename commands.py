import datetime
import subprocess
import webbrowser
from urllib.parse import quote
import pyautogui

from config import BASE_DIR, ALLOWED_SITES, logger

SCREENSHOT_DIR = BASE_DIR / "screenshots"
SCREENSHOT_DIR.mkdir(exist_ok=True)

_pending_power_action: str | None = None


def _extract_search_query(text: str, trigger_words: tuple[str, ...]) -> str:
    """Matndan qidiruv so'rovini ajratib oladi."""
    cleaned = text
    for word in trigger_words:
        cleaned = cleaned.replace(word, "")
    for filler in ("dan", "da", "ni", "qidir", "top", "och", "ochib ber", "izla", "haqida", "bo'yicha"):
        cleaned = cleaned.replace(f" {filler}", " ").replace(f"{filler} ", " ")
    return " ".join(cleaned.strip().split())


def execute_command(text: str) -> str | None:
    """
    Buyruqni xavfsiz tahlil qiladi va bajaradi.
    Agar buyruq bajarilsa — Jarvis aytishi kerak bo'lgan javob matnini (str) qaytaradi.
    Agar bu oddiy suhbat savoli bo'lsa — None qaytaradi (LLM ga o'tadi).
    """
    global _pending_power_action
    cmd = text.lower().strip()
    if not cmd:
        return None

    # --- 0. Xavfli tizim buyruqlarini tasdiqlash (2-bosqichli himoya) ---
    if _pending_power_action:
        if any(w in cmd for w in ("ha", "tasdiqlayman", "albatta", "bajar", "o'chir", "yoq")):
            action = _pending_power_action
            _pending_power_action = None
            if action == "shutdown":
                logger.warning("Foydalanuvchi tasdig'i bilan kompyuter o'chirilmoqda (30s).")
                subprocess.Popen(["shutdown", "/s", "/t", "30"], shell=False)
                return "Tasdiqlandi. Kompyuter 30 soniyadan so'ng o'chiriladi. Bekor qilish uchun bekor qil deb ayting."
            elif action == "restart":
                logger.warning("Foydalanuvchi tasdig'i bilan kompyuter qayta yoqilmoqda (15s).")
                subprocess.Popen(["shutdown", "/r", "/t", "15"], shell=False)
                return "Tasdiqlandi. Kompyuter 15 soniyadan so'ng qayta yoqiladi."
        else:
            _pending_power_action = None
            return "Tushunarli, tizim amalini bekor qildim."

    if "bekor qil" in cmd and ("o'chirish" in cmd or "qayta" in cmd or "tizim" in cmd):
        subprocess.Popen(["shutdown", "/a"], shell=False)
        logger.info("Shutdown bekor qilindi.")
        return "Kompyuterni o'chirish bekor qilindi, janob."

    # --- 1. YouTube va Google Qidiruv + Whitelist saytlar ---
    if any(w in cmd for w in ("youtube", "yutub", "ютуб")):
        query = _extract_search_query(cmd, ("youtube", "yutub", "ютуб"))
        if query:
            url = f"https://www.youtube.com/results?search_query={quote(query)}"
            webbrowser.open(url)
            logger.info(f"YouTube qidiruv: {query}")
            return f"YouTube'dan {query} bo'yicha natijalarni ochdim."
        webbrowser.open(ALLOWED_SITES["youtube"])
        return "YouTube ochildi, janob."

    if any(w in cmd for w in ("google", "gugl", "гугл", "qidir", "izla")):
        query = _extract_search_query(cmd, ("google", "gugl", "гугл"))
        if query:
            url = f"https://www.google.com/search?q={quote(query)}"
            webbrowser.open(url)
            logger.info(f"Google qidiruv: {query}")
            return f"Google'dan {query} haqida ma'lumot qidiryapman."
        webbrowser.open(ALLOWED_SITES["google"])
        return "Google qidiruv tizimi ochildi."

    if any(w in cmd for w in ("github", "gitxab", "гитхаб")):
        webbrowser.open(ALLOWED_SITES["github"])
        return "GitHub sahifangizni ochdim."

    if any(w in cmd for w in ("telegram", "телеграм")):
        webbrowser.open(ALLOWED_SITES["telegram"])
        return "Telegram veb-versiyasini ochdim."

    # --- 2. Mahalliy dasturlar ---
    if any(w in cmd for w in ("kalkulyator", "calculator", "калькулятор")):
        subprocess.Popen(["calc.exe"], shell=False)
        return "Kalkulyator ochildi."

    if any(w in cmd for w in ("bloknot", "notepad", "блокнот")):
        subprocess.Popen(["notepad.exe"], shell=False)
        return "Bloknot ochildi."

    # --- 3. Ovoz va Skrinshot ---
    if any(w in cmd for w in ("ovozni ko'tar", "ovozni balandlat", "balandroq")):
        pyautogui.press("volumeup", presses=5)
        return "Ovoz balandlatildi."

    if any(w in cmd for w in ("ovozni pasaytir", "ovozni tushir", "pastroq")):
        pyautogui.press("volumedown", presses=5)
        return "Ovoz pasaytirildi."

    if any(w in cmd for w in ("ovozni o'chir", "tovushni o'chir")):
        pyautogui.press("volumemute")
        return "Tizim ovozi o'chirildi."

    if any(w in cmd for w in ("skrinshot", "rasmga ol", "ekranni ol")):
        now = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filepath = SCREENSHOT_DIR / f"screenshot_{now}.png"
        pyautogui.screenshot(str(filepath))
        logger.info(f"Skrinshot saqlandi: {filepath}")
        return "Ekran rasmi saqlandi, janob."

    # --- 4. Vaqt va Sana ---
    if any(w in cmd for w in ("soat necha", "vaqtni ayt", "hozir soat")):
        current_time = datetime.datetime.now().strftime("%H:%M")
        return f"Hozir soat {current_time}, janob."

    if any(w in cmd for w in ("bugun qaysi kun", "sana", "bugungi sana")):
        today = datetime.datetime.now().strftime("%Y-yil %d-%m")
        return f"Bugungi sana: {today}."

    # --- 5. Xavfli tizim buyruqlari (Tasdiqlash so'raydi) ---
    if "kompyuterni o'chir" in cmd or "tizimni o'chir" in cmd:
        _pending_power_action = "shutdown"
        return "Kompyuterni o'chirishni tasdiqlaysizmi? Ha yoki yo'q deb javob bering."

    if "qayta yoq" in cmd or "restart" in cmd:
        _pending_power_action = "restart"
        return "Kompyuterni qayta yoqishni tasdiqlaysizmi? Ha yoki yo'q deb javob bering."

    return None