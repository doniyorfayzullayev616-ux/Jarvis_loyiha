"""
Jarvis uchun uzoq muddatli xotira tizimi.

Ikki qism ishlaydi:

1. SEMANTIK XOTIRA (ChromaDB)
   Har bir suhbat almashinuvi (foydalanuvchi so'zi + Jarvis javobi) vektor
   ko'rinishida saqlanadi. Keyinchalik yangi savol kelganda, ma'no jihatdan
   eng yaqin bo'lgan eski suhbatlar avtomatik topib olinadi va LLM'ga
   kontekst sifatida beriladi.

2. FOYDALANUVCHI PROFILI (JSON fayl)
   Har suhbatdan so'ng LLM orqali "bu yerda foydalanuvchi haqida doimiy
   fakt bormi?" deb tekshiriladi (ism, kasb, yosh, sevimli narsa, odat,
   maqsad va h.k.). Agar topilsa, profilga qo'shiladi va har safar
   Jarvis javob berishdan oldin shu profil kontekstga qo'shiladi.

Ishlatilishi (main.py yoki llm.py ichida):

    import memory

    # Har bir foydalanuvchi so'rovidan OLDIN:
    relevant = memory.retrieve_relevant(user_text, k=3)
    profile_text = memory.get_profile_summary()

    # Bularni LLM promptiga context sifatida qo'shasiz, keyin javob olasiz.

    # Javob OLINGANDAN KEYIN:
    memory.add_memory(user_text, ai_response)
    memory.update_profile_from_conversation(user_text, ai_response, llm_extract_fn)
"""

import os
import json
import uuid
import datetime

import chromadb
from chromadb.utils import embedding_functions

# --- Fayl yo'llari ---
MEMORY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jarvis_memory")
PROFILE_PATH = os.path.join(MEMORY_DIR, "profile.json")
CHROMA_PATH = os.path.join(MEMORY_DIR, "chroma_db")

os.makedirs(MEMORY_DIR, exist_ok=True)

# --- Ko'p tilli embedding modeli (o'zbekcha matnlar uchun ham ishlaydi) ---
# Birinchi ishga tushirishda bu model avtomatik yuklab olinadi (~470MB).
print("[Xotira]: Embedding modeli yuklanmoqda...")
_embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)

_client = chromadb.PersistentClient(path=CHROMA_PATH)
_collection = _client.get_or_create_collection(
    name="jarvis_conversations",
    embedding_function=_embedding_fn,
)
print("[Xotira]: Tizim tayyor.")


# ============================================================
# SEMANTIK XOTIRA
# ============================================================

def add_memory(user_text: str, assistant_text: str):
    """Har bir suhbat almashinuvini vektor xotiraga saqlaydi."""
    if not user_text and not assistant_text:
        return

    doc = f"Foydalanuvchi: {user_text}\nJarvis: {assistant_text}"
    _collection.add(
        documents=[doc],
        metadatas=[{
            "timestamp": datetime.datetime.now().isoformat(),
            "user_text": user_text,
            "assistant_text": assistant_text,
        }],
        ids=[str(uuid.uuid4())],
    )


def retrieve_relevant(query: str, k: int = 3) -> list[str]:
    """
    Berilgan so'rovga ma'no jihatdan eng mos keladigan eski suhbatlarni
    qidirib topadi. Xotira bo'sh bo'lsa, bo'sh ro'yxat qaytaradi.
    """
    count = _collection.count()
    if count == 0:
        return []

    k = min(k, count)
    results = _collection.query(query_texts=[query], n_results=k)
    docs = results.get("documents", [[]])[0]
    return docs


def build_context_block(user_text: str, k: int = 3) -> str:
    """
    LLM promptiga qo'shish uchun tayyor kontekst matni yasaydi:
    profil faktlari + mos keladigan eski suhbatlar.
    """
    parts = []

    profile_summary = get_profile_summary()
    if profile_summary:
        parts.append(profile_summary)

    relevant = retrieve_relevant(user_text, k=k)
    if relevant:
        parts.append("Tegishli oldingi suhbatlar:\n" + "\n---\n".join(relevant))

    return "\n\n".join(parts)


# ============================================================
# FOYDALANUVCHI PROFILI
# ============================================================

def _load_profile() -> dict:
    if not os.path.exists(PROFILE_PATH):
        return {"facts": []}
    try:
        with open(PROFILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return {"facts": []}


def _save_profile(profile: dict):
    with open(PROFILE_PATH, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)


def get_profile_summary() -> str:
    """Profildagi faktlarni LLM uchun matn shaklida qaytaradi."""
    profile = _load_profile()
    facts = profile.get("facts", [])
    if not facts:
        return ""
    return "Foydalanuvchi haqida ma'lum faktlar:\n" + "\n".join(f"- {f}" for f in facts)


def update_profile_from_conversation(user_text: str, assistant_text: str, llm_extract_fn):
    """
    LLM yordamida suhbatdan doimiy faktlarni ajratib oladi va profilga qo'shadi.

    llm_extract_fn: tashqaridan uzatiladigan funksiya, imzosi shunday bo'lishi kerak:
        llm_extract_fn(prompt: str) -> str
    (masalan llm.py dagi Groq chaqiruvining o'zi yoki uning kichik wrapperi)
    """
    profile = _load_profile()
    existing_facts = profile.get("facts", [])

    extraction_prompt = f"""Quyidagi suhbatni tahlil qil. Agar foydalanuvchi haqida doimiy,
foydali fakt (ism, kasb, yosh, sevimli narsa, odat, maqsad va hokazo) aytilgan
bo'lsa, ularni qisqa jumlalar ro'yxati sifatida chiqar. Agar hech qanday yangi
fakt bo'lmasa, faqat "YOQ" deb yoz. Boshqa hech narsa yozma, izoh berma.

Mavjud faktlar:
{chr(10).join(existing_facts) if existing_facts else "(hali yo'q)"}

Yangi suhbat:
Foydalanuvchi: {user_text}
Jarvis: {assistant_text}

Yangi faktlar (har biri alohida qatorda, agar yo'q bo'lsa faqat "YOQ" yoz):"""

    try:
        response = llm_extract_fn(extraction_prompt)
    except Exception as e:
        print(f"[Xotira xatosi]: Fakt ajratishda xato - {e}")
        return

    if not response:
        return

    response = response.strip()
    if response.upper().startswith("YOQ") or response.upper().startswith("YO'Q"):
        return

    new_facts = [line.strip("- ").strip() for line in response.split("\n") if line.strip()]
    added_count = 0
    for fact in new_facts:
        if fact and fact not in existing_facts:
            existing_facts.append(fact)
            added_count += 1

    if added_count:
        profile["facts"] = existing_facts
        _save_profile(profile)
        print(f"[Xotira]: Profilga {added_count} ta yangi fakt qo'shildi: {new_facts}")


if __name__ == "__main__":
    # Tezkor tekshiruv
    add_memory("Mening ismim Aziz, men dasturchiman.", "Tanishganimdan xursandman, Aziz!")
    add_memory("Men Python va sun'iy intellekt bilan qiziqaman.", "Zo'r soha tanlagansiz!")

    print("\n--- Qidiruv natijasi ---")
    for doc in retrieve_relevant("dasturlash haqida nima bilasiz?"):
        print(doc)
