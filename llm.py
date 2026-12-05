from groq import Groq, APIConnectionError, RateLimitError, APIStatusError
import memory
from config import (
    GROQ_API_KEY,
    LLM_MODEL,
    LLM_TIMEOUT,
    MAX_HISTORY_MESSAGES,
    sanitize_user_input,
    logger,
)

client = Groq(api_key=GROQ_API_KEY, timeout=LLM_TIMEOUT)

SYSTEM_PROMPT = """Sening isming Jarvis. Sen aqlli, bosiq, ziyrak va madaniyatli shaxsiy yordamchisan.

Qat'iy qoidalar:
1. Faqat sof, tabiiy va adabiy o'zbek tilida javob ber. So'zma-so'z inglizcha tarjima va g'aliz jumlalar ishlatma.
2. O'zbek harflarini (o', g', sh, ch) to'g'ri yoz.
3. Javoblaring ovozli yordamchiga mos — lo'nda, aniq va 2-3 gapdan oshmasin (faqat batafsil tushuntirish so'ralmasa).
4. Matnda Markdown belgilari (*, **, #, ```) yoki emoji ishlatma, chunki javobing ovozga aylantirib o'qiladi.
5. Foydalanuvchiga hurmat bilan, samimiy va tabiiy ohangda murojaat qil.

Uslub namunalari:
Foydalanuvchi: Bugun biroz charchadim, nima maslahat berasan?
Jarvis: Charchoq to'planib qolgan ko'rinadi. Hozir kompyuterdan o'n besh daqiqa uzoqlashib, bir piyola issiq choy iching va ko'zlaringizga dam bering.

Foydalanuvchi: Python dasturlash tilini o'rganishda nimalarga e'tibor beray?
Jarvis: Avvalo sintaksis va ma'lumotlar tuzilmasini puxta o'zlashtiring, so'ng kichik amaliy loyihalar yozishga o'ting. Har kuni kamida bir soat kod yozish eng yaxshi natija beradi."""

messages_history = [{"role": "system", "content": SYSTEM_PROMPT}]


def _raw_llm_call(prompt: str) -> str:
    """Xotira va profilni tahlil qilish uchun yordamchi LLM chaqiruvi."""
    response = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model=LLM_MODEL,
        temperature=0.2,
    )
    return response.choices[0].message.content or ""


def get_groq_response(user_input: str) -> str:
    clean_input = sanitize_user_input(user_input)
    if not clean_input:
        return "Kechirasiz, gapingizni yaxshi tushunmadim."

    context_block = memory.build_context_block(clean_input, k=3)

    if context_block:
        prompt_for_llm = (
            "[Ichki kontekst — foydalanuvchiga bu qismni ovoz chiqarib aytma, "
            "faqat javobni shakllantirishda foydalan]\n"
            f"{context_block}\n\n"
            "[Foydalanuvchi savoli]\n"
            f"{clean_input}"
        )
    else:
        prompt_for_llm = clean_input

    recent_history = messages_history[-MAX_HISTORY_MESSAGES:]
    request_messages = (
        [messages_history[0]]
        + recent_history[1:]
        + [{"role": "user", "content": prompt_for_llm}]
    )

    try:
        response = client.chat.completions.create(
            messages=request_messages,
            model=LLM_MODEL,
            temperature=0.6,
            max_tokens=300,
        )
        bot_reply = (response.choices[0].message.content or "").strip()
    except APIConnectionError:
        logger.error("Groq API bilan aloqa uzildi.")
        return "Internet aloqasida uzilish bor ko'rinadi, tarmoqni tekshirib ko'ring."
    except RateLimitError:
        logger.warning("Groq API so'rovlar limiti (Rate Limit) oshdi.")
        return "Hozir so'rovlar biroz ko'payib ketdi, bir necha soniyadan so'ng qayta urinib ko'ring."
    except APIStatusError as e:
        logger.error(f"Groq API status xatosi: {e.status_code}")
        return "Tizim serverida vaqtinchalik xatolik yuz berdi."
    except Exception as e:
        logger.error(f"Kutilmagan LLM xatosi: {e}")
        return "Javob tayyorlashda kutilmagan xatolik yuz berdi."

    messages_history.append({"role": "user", "content": clean_input})
    messages_history.append({"role": "assistant", "content": bot_reply})

    memory.add_memory(clean_input, bot_reply)
    memory.update_profile_from_conversation(clean_input, bot_reply, _raw_llm_call)

    return bot_reply