import sys
from tkinter import messagebox
import ttkbootstrap as tb

# Импортируем наше приложение (проверь путь, если переносил файлы)
from src.app import BotApp  # Импортируем ИНТЕРФЕЙС
from src.utils import resource_path


def on_closing():
    """Безопасно завершаем работу всех модулей"""
    if messagebox.askokcancel("Выход", "Вы действительно хотите закрыть бота?"):
        # Если объект bot_ui создан, пробуем остановить его циклы
        try:
            if hasattr(bot_ui, "bot"):
                bot_ui.bot.stop_loop()
        except:
            pass

        # Полное уничтожение окна и выход из процесса
        root.destroy()
        sys.exit(0)


if __name__ == "__main__":
    # 1. Создаем главное окно
    root = tb.Window(
        title="AFK Arena: Auto-Push Pro",
        themename="cyborg",
        resizable=(False, False),
    )

    # 2. Устанавливаем иконку
    try:
        root.iconbitmap(resource_path("icon.ico"))
    except:
        pass

    # 3. Инициализируем UI слой (он сам создаст внутри себя AFKBot)
    bot_ui = BotApp(root)

    # 4. Привязываем обработчик закрытия к крестику окна
    root.protocol("WM_DELETE_WINDOW", on_closing)

    # 5. Запуск
    root.mainloop()
