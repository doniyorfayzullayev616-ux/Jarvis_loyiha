"""
O'zbek lotin alifbosidan kirill alifbosiga transliteratsiya moduli.

MMS-TTS (facebook/mms-tts-uzb-script_cyrillic) kabi faqat kirill matnini
qabul qiladigan modellar bilan ishlash uchun mo'ljallangan.

Ishlatilishi:
    from uz_transliterate import latin_to_cyrillic
    text = latin_to_cyrillic("Salom, Jarvis tizimi ishga tushdi.")
"""

import re


# --- 1. Apostrof turlarini normalizatsiya qilish ---
# STT/yozuvda "o'" harfi turlicha yoziladi: ', ʻ, ʼ, `, ’
_APOSTROPHE_VARIANTS = ["\u02BB", "\u2019", "\u02BC", "`", "\u2018"]


def _normalize_apostrophes(text: str) -> str:
    for ch in _APOSTROPHE_VARIANTS:
        text = text.replace(ch, "'")
    return text


# --- 2. Ko'p harfli (digraf) almashtirishlar ---
# Tartib MUHIM: uzunroq ketma-ketliklar avval tekshirilishi kerak
# (masalan "sh" dan oldin emas, lekin "sh" o'z-o'zidan yagona harf).
_MULTI_CHAR_MAP = [
    ("yo'", "йў"),   # kamdan-kam holat, ehtiyot chorasi
    ("o'", "ў"),
    ("g'", "ғ"),
    ("sh", "ш"),
    ("ch", "ч"),
    ("ng", "нг"),    # "ng" tovushi odatda "нг" deb yoziladi kirillda
    ("ya", "я"),
    ("yo", "ё"),
    ("yu", "ю"),
    ("ye", "е"),
]

# --- 3. Bitta harfli almashtirishlar ---
_SINGLE_CHAR_MAP = {
    "a": "а", "b": "б", "d": "д", "e": "е", "f": "ф", "g": "г",
    "h": "ҳ", "i": "и", "j": "ж", "k": "к", "l": "л", "m": "м",
    "n": "н", "o": "о", "p": "п", "q": "қ", "r": "р", "s": "с",
    "t": "т", "u": "у", "v": "в", "x": "х", "y": "й", "z": "з",
    "c": "ц",   # asosan chet so'zlarda uchraydi (masalan "sirk")
    "'": "ъ",   # tutuq belgisi, masalan "san'at" so'zidagi kabi
}


def _apply_case(original: str, converted: str) -> str:
    """Bosh harfni saqlab qolish uchun (masalan 'Salom' -> 'Салом')."""
    if original.isupper() and len(original) > 1:
        return converted.upper()
    if original[0].isupper():
        return converted[0].upper() + converted[1:]
    return converted


def latin_to_cyrillic(text: str) -> str:
    """
    O'zbek lotin matnini kirillga o'giradi.

    Eslatma: bu qat'iy lingvistik qoidalarga asoslangan yaqinlashtirilgan
    konverter — juda kam uchraydigan holatlarda (masalan xorijiy nomlar,
    qisqartmalar) 100% aniq bo'lmasligi mumkin, lekin TTS uchun yetarli.
    """
    if not text:
        return text

    text = _normalize_apostrophes(text)

    # So'zlarni ajratamiz, lekin apostrofni harf qatoridan AJRATMAYMIZ —
    # aks holda "o'chirishni" kabi so'zlar "o" + "'" + "chirishni" bo'lib
    # bo'linib ketadi va "o'" digrafi tanilmay qoladi.
    words = re.split(r"([^\w']+)", text)
    result_words = []

    for word in words:
        if not word or not any(c.isalpha() for c in word):
            result_words.append(word)
            continue

        w = word.lower()
        converted = ""
        i = 0
        while i < len(w):
            matched = False
            for latin, cyr in _MULTI_CHAR_MAP:
                latin_lower = latin.lower()
                if w[i:i + len(latin_lower)] == latin_lower:
                    converted += cyr
                    i += len(latin_lower)
                    matched = True
                    break
            if matched:
                continue

            ch = w[i]
            if ch in _SINGLE_CHAR_MAP:
                converted += _SINGLE_CHAR_MAP[ch]
            else:
                converted += ch  # raqam, tinish belgisi va h.k.
            i += 1

        result_words.append(_apply_case(word, converted))

    return "".join(result_words)


if __name__ == "__main__":
    # Tezkor tekshiruv
    tests = [
        "Salom, Jarvis tizimi ishga tushdi.",
        "Labbay, Janob?",
        "Kompyuterni o'chirishni xohlaysizmi?",
        "G'alati, ammo to'g'ri javob.",
        "Bugun soat o'n ikkida uchrashamiz.",
    ]
    for t in tests:
        print(f"{t}\n  -> {latin_to_cyrillic(t)}\n")
