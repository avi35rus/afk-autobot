import os
import cv2
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from ttkbootstrap.scrolled import ScrolledText
from threading import Thread

from src.utils import get_timestamp
from src.bot import AFKBot


class BotApp:
    def __init__(self, master):
        self.master = master
        self._build_ui()

        # Инициализируем бота и передаем ему методы UI для обратной связи
        self.bot = AFKBot(
            log_callback=self.log, on_status_change=self.update_buttons_state
        )

        self.log("Интерфейс готов. Ожидание Engine...", "SUCCESS")

    def _build_ui(self):
        self.main_container = tb.Frame(self.master, padding=10)
        self.main_container.pack(fill=BOTH, expand=True)

        # --- SIDEBAR ---
        self.sidebar = tb.Frame(self.main_container, width=200)
        self.sidebar.pack(side=LEFT, fill=Y, padx=(0, 10))

        # Секция управления
        tb.Label(
            self.sidebar, text="АВТОМАТИЗАЦИЯ", font=("Helvetica", 10, "bold")
        ).pack(pady=(0, 10))

        self.btn_start = tb.Button(
            self.sidebar,
            text="СТАРТ",
            bootstyle=SUCCESS,
            command=self.on_start,
            width=18,
            state=DISABLED,
        )
        self.btn_start.pack(pady=5)

        self.btn_stop = tb.Button(
            self.sidebar,
            text="СТОП",
            bootstyle=DANGER,
            command=self.on_stop,
            width=18,
            state=DISABLED,
        )
        self.btn_stop.pack(pady=5)

        tb.Separator(self.sidebar).pack(fill=X, pady=15)

        # Секция навигации
        tb.Label(
            self.sidebar, text="РУЧНОЙ РЕЖИМ", font=("Helvetica", 10, "bold")
        ).pack(pady=(0, 10))

        self.btn_camp = tb.Button(
            self.sidebar,
            text="КАМПАНИЯ",
            bootstyle=INFO,
            width=18,
            state=DISABLED,
            command=lambda: Thread(
                target=self.bot.navigate, args=("campaign",)
            ).start(),
        )
        self.btn_camp.pack(pady=5)

        self.btn_heroes = tb.Button(
            self.sidebar,
            text="ГЕРОИ",
            bootstyle=INFO,
            width=18,
            state=DISABLED,
            command=lambda: Thread(target=self.bot.navigate, args=("heroes",)).start(),
        )
        self.btn_heroes.pack(pady=5)

        tb.Separator(self.sidebar).pack(fill=X, pady=15)
        tb.Button(
            self.sidebar,
            text="СКРИНШОТ",
            bootstyle=SECONDARY,
            width=18,
            command=self.take_screenshot,
        ).pack(pady=5)

        # --- LOGS ---
        self.console = tb.Labelframe(self.main_container, text=" Логи ", padding=10)
        self.console.pack(side=RIGHT, fill=BOTH, expand=True)
        self.log_widget = ScrolledText(self.console, autohide=True, height=20)
        self.log_widget.pack(fill=BOTH, expand=True)
        self._setup_log_tags()

    def _setup_log_tags(self):
        t = self.log_widget.text
        t.configure(state=DISABLED, bg="#1e1e1e", fg="#d4d4d4", font=("Consolas", 10))
        t.tag_config("TIMESTAMP", foreground="#666666")
        t.tag_config("SUCCESS", foreground="#4ec9b0")
        t.tag_config("ERROR", foreground="#f44747")
        t.tag_config("WARNING", foreground="#ce9178")
        t.tag_config("INFO", foreground="#569cd6")

    # --- СВЯЗУЮЩИЕ МЕТОДЫ ---

    def on_start(self):
        self.btn_start.configure(state=DISABLED)
        self.btn_stop.configure(state=NORMAL)
        self.bot.start_loop()

    def on_stop(self):
        self.btn_start.configure(state=NORMAL)
        self.btn_stop.configure(state=DISABLED)
        self.bot.stop_loop()

    def update_buttons_state(self, is_connected, is_running):
        """Этот метод вызывает БОТ из другого потока, поэтому используем .after"""

        def _update():
            state = NORMAL if is_connected else DISABLED

            # Навигация доступна, если есть связь
            self.btn_camp.configure(state=state)
            self.btn_heroes.configure(state=state)

            # Старт доступен, если есть связь И бот не запущен
            if is_connected and not is_running:
                self.btn_start.configure(state=NORMAL)
            else:
                self.btn_start.configure(state=DISABLED)

            # Стоп доступен только если бот бежит
            self.btn_stop.configure(state=NORMAL if is_running else DISABLED)

        self.master.after(0, _update)

    def log(self, message, level="INFO"):
        """Этот метод передается внутрь бота"""
        ts = get_timestamp()
        self.master.after(0, lambda: self._write_log(ts, level, message))

    def _write_log(self, ts, level, message):
        t = self.log_widget.text
        t.configure(state=NORMAL)
        t.insert(END, f"[{ts}] ", "TIMESTAMP")
        t.insert(END, f"[{level}] ", level)
        t.insert(END, f"{message}\n")
        t.see(END)
        t.configure(state=DISABLED)

    def take_screenshot(self):
        # Простая реализация скриншота через драйвер бота
        if self.bot.driver.device:
            img = self.bot.driver.get_screenshot()
            if img is not None:
                if not os.path.exists("debug_screens"):
                    os.makedirs("debug_screens")
                fn = f"debug_screens/{get_timestamp().replace(':','-')}.png"
                cv2.imwrite(fn, img)
                self.log(f"Скрин сохранен: {fn}", "SUCCESS")
