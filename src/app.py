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

        self.bot = AFKBot(
            log_callback=self.log, on_status_change=self.update_buttons_state
        )

        self.modes_map = {
            "Бой": self.bot.task_push_campaign,
            "Авто-бой": self.bot.task_auto_push,
        }

        self._build_ui()
        self.log("Интерфейс готов. Ожидание Engine...", "SUCCESS")

    def _build_ui(self):
        self.main_container = tb.Frame(self.master, padding=10)
        self.main_container.pack(fill=BOTH, expand=True)

        # --- SIDEBAR (ЛЕВАЯ ПАНЕЛЬ) ---
        self.sidebar = tb.Frame(self.main_container, width=200)
        self.sidebar.pack(side=LEFT, fill=Y, padx=(0, 10))

        # === Секция управления ===
        tb.Label(
            self.sidebar, text="АВТОМАТИЗАЦИЯ", font=("Helvetica", 10, "bold")
        ).pack(pady=(0, 5))

        default_mode = list(self.modes_map.keys())[1]
        self.mode_var = tb.StringVar(value=default_mode)
        self.bot.current_task = self.modes_map[default_mode]

        self.combo_mode = tb.Combobox(
            self.sidebar,
            textvariable=self.mode_var,
            values=list(self.modes_map.keys()),
            state="readonly",
            bootstyle="primary",
        )
        self.combo_mode.pack(pady=(0, 10), fill=X)
        self.combo_mode.bind("<<ComboboxSelected>>", self.on_mode_change)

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

        # === Секция навигации ===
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

        # --- LOGS (ПРАВАЯ ПАНЕЛЬ) ---
        self.console_frame = tb.Labelframe(self.main_container, text="Логи")
        self.console_frame.pack(side=RIGHT, fill=BOTH, expand=True)

        self.log_widget = ScrolledText(self.console_frame, autohide=True, height=20)
        self.log_widget.pack(fill=BOTH, expand=True)
        self._setup_log_tags()

        self.btn_clear = tb.Button(
            self.console_frame,
            text="Очистить",
            bootstyle="secondary-outline",
            command=self.clear_log,
            padding=(5, 0),
        )

        self.btn_clear.place(relx=1.0, rely=1.0, x=-2, y=-2, anchor="se")

    def _setup_log_tags(self):
        t = self.log_widget.text
        t.configure(state=DISABLED, bg="#1e1e1e", fg="#d4d4d4", font=("Consolas", 10))

        t.tag_config("TIMESTAMP", foreground="#505050")
        t.tag_config("SUCCESS", foreground="#4ec9b0")
        t.tag_config("ERROR", foreground="#f44747")
        t.tag_config("WARNING", foreground="#ce9178")
        t.tag_config("INFO", foreground="#569cd6")
        t.tag_config("TASK", foreground="#c586c0")
        t.tag_config("INTERCEPT", foreground="#d7ba7d")
        t.tag_config("DEBUG", foreground="#808080")

    # --- ЛОГИКА UI ---

    def clear_log(self):
        """Очистка текстового поля"""
        t = self.log_widget.text
        t.configure(state=NORMAL)
        t.delete("1.0", END)
        t.configure(state=DISABLED)

    def on_mode_change(self):
        selected_text = self.mode_var.get()
        task_function = self.modes_map.get(selected_text)

        if task_function:
            self.bot.current_task = task_function
            self.log(f"Режим изменен: {selected_text}", "TASK")
        else:
            self.log("Ошибка: выбран несуществующий режим", "ERROR")

    def on_start(self):
        self.btn_start.configure(state=DISABLED)
        self.btn_stop.configure(state=NORMAL)
        self.combo_mode.configure(state=DISABLED)
        self.bot.start_loop()

    def on_stop(self):
        self.btn_start.configure(state=NORMAL)
        self.btn_stop.configure(state=DISABLED)
        self.combo_mode.configure(state="readonly")
        self.bot.stop_loop()

    def update_buttons_state(self, is_connected, is_running):
        def _update():
            state = NORMAL if is_connected else DISABLED
            self.btn_camp.configure(state=state)
            self.btn_heroes.configure(state=state)

            if is_connected and not is_running:
                self.btn_start.configure(state=NORMAL)
                self.combo_mode.configure(state="readonly")
            else:
                self.btn_start.configure(state=DISABLED)
                if is_running:
                    self.combo_mode.configure(state=DISABLED)

            self.btn_stop.configure(state=NORMAL if is_running else DISABLED)

        self.master.after(0, _update)

    def log(self, message, level="INFO"):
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
        try:
            if self.bot.driver.device:
                img = self.bot.driver.get_screenshot()
                if img is not None:
                    if not os.path.exists("debug_screens"):
                        os.makedirs("debug_screens")
                    fn = f"debug_screens/{get_timestamp().replace(':','-')}.png"
                    cv2.imwrite(fn, img)
                    self.log(f"Скрин сохранен: {fn}", "SUCCESS")
        except Exception as e:
            self.log(f"Ошибка скриншота: {e}", "ERROR")
