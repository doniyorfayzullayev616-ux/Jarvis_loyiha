import sys
import asyncio
from PySide6.QtWidgets import QApplication
from qasync import QEventLoop

from config import logger
from stt import listen, listen_for_wake_word
from tts import speak
from llm import get_groq_response
from commands import execute_command
from gui import JarvisWindow


async def jarvis_logic(window: JarvisWindow):
    logger.info("Jarvis asosiy mantiqiy sikli ishga tushdi.")
    window.update_status("Kutish rejimi...")
    await speak("Tizim tayyor, janob. Xizmatingizdaman.")

    while True:
        try:
            # 1. Wake word kutish
            window.update_status("Salom yoki Jarvis deb chaqiring...")
            is_wakeword = await asyncio.to_thread(listen_for_wake_word)

            if is_wakeword:
                window.update_status("LABBAY, JANOB?")
                await speak("Labbay, janob?")

                # 2. Buyruqni eshitish
                window.update_status("ESHITYAPMAN...")
                user_text = await asyncio.to_thread(listen)

                if not user_text:
                    window.update_status("Kutish rejimi...")
                    continue

                if any(word in user_text.lower() for word in ("to'xta", "chiqish", "xayr", "uxla")):
                    logger.info("Foydalanuvchi buyrug'i bilan tizim to'xtatilmoqda.")
                    window.update_status("TIZIM O'CHIRILMOQDA...")
                    await speak("Tizim o'chirilmoqda. Salomat bo'ling, janob.")
                    QApplication.quit()
                    break

                # 3. Buyruq bajarish yoki AI bilan muloqot
                window.update_status("BAJARILMOQDA...")
                command_reply = await asyncio.to_thread(execute_command, user_text)

                if command_reply:
                    window.update_status("JAVOB BERILMOQDA...")
                    await speak(command_reply)
                else:
                    window.update_status("O'YLANMOQDA...")
                    ai_response = await asyncio.to_thread(get_groq_response, user_text)

                    window.update_status("JAVOB BERILMOQDA...")
                    await speak(ai_response)

                window.update_status("Kutish rejimi...")

        except Exception as e:
            logger.exception(f"Asosiy siklda kutilmagan xato: {e}")
            window.update_status("Xatolik yuz berdi, tiklanmoqda...")
            await asyncio.sleep(1)


def main():
    app = QApplication(sys.argv)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    window = JarvisWindow()
    window.show()

    with loop:
        loop.create_task(jarvis_logic(window))
        loop.run_forever()


if __name__ == "__main__":
    main()