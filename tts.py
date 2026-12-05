import io
import asyncio
import numpy as np
import sounddevice as sd
import soundfile as sf
import edge_tts
from transformers import VitsModel, AutoTokenizer

from config import ONLINE_TTS_VOICE, OFFLINE_TTS_MODEL, logger
from uz_transliterate import latin_to_cyrillic

# Offline zaxira modelni lazy (kerak bo'lganda) yuklaymiz, dastur tez yonishi uchun
_offline_model = None
_offline_tokenizer = None


def _load_offline_tts():
    global _offline_model, _offline_tokenizer
    if _offline_model is not None:
        return
    logger.info("Offline TTS modeli yuklanmoqda...")
    try:
        _offline_model = VitsModel.from_pretrained(OFFLINE_TTS_MODEL, local_files_only=True)
        _offline_tokenizer = AutoTokenizer.from_pretrained(OFFLINE_TTS_MODEL, local_files_only=True)
    except OSError:
        _offline_model = VitsModel.from_pretrained(OFFLINE_TTS_MODEL)
        _offline_tokenizer = AutoTokenizer.from_pretrained(OFFLINE_TTS_MODEL)
    logger.info("Offline TTS modeli tayyor.")


def _play_audio_array(audio: np.ndarray, sample_rate: int):
    """Audio oxiri yutilib ketmasligi uchun 0.35 soniya sukunat qo'shib ijro etadi."""
    silence = np.zeros(int(sample_rate * 0.35), dtype=np.float32)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    audio_padded = np.concatenate([audio.astype(np.float32), silence])
    sd.play(audio_padded, samplerate=sample_rate)
    sd.wait()


async def _speak_online(text: str):
    """Microsoft Edge Neural TTS orqali tabiiy o'zbekcha ovoz generatsiya qiladi."""
    communicate = edge_tts.Communicate(text, ONLINE_TTS_VOICE, rate="+5%")
    mp3_buffer = io.BytesIO()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            mp3_buffer.write(chunk["data"])

    mp3_buffer.seek(0)
    audio, sample_rate = sf.read(mp3_buffer, dtype="float32")
    await asyncio.to_thread(_play_audio_array, audio, sample_rate)


def _speak_offline_sync(text: str):
    """Internet bo'lmaganda mahalliy MMS-TTS modeli orqali gapiradi."""
    _load_offline_tts()
    cyrillic_text = latin_to_cyrillic(text)
    inputs = _offline_tokenizer(cyrillic_text, return_tensors="pt")
    output = _offline_model(**inputs).waveform
    audio = output.squeeze().detach().numpy().astype(np.float32)
    _play_audio_array(audio, _offline_model.config.sampling_rate)


async def speak(text: str):
    """Asosiy ovoz chiqarish funksiyasi (Online Neural TTS -> Offline Fallback)."""
    if not text:
        return
    logger.info(f"Jarvis javobi: {text}")
    try:
        await _speak_online(text)
    except Exception as e:
        logger.warning(f"Online TTS ishlamadi ({e}), offline zaxiraga o'tilmoqda...")
        await asyncio.to_thread(_speak_offline_sync, text)