import time
import random
from threading import Thread, Event
from src.driver import ADBDriver
from src.vision import Vision


class AFKBot:
    """Класс, отвечающий за игровую логику и управление устройством"""

    NAV_Y = 1835
    NAV_BUTTONS = {
        "ranhorn": 90,
        "forest": 270,
        "campaign": 450,
        "expedition": 630,
        "heroes": 810,
        "guild": 990,
    }

    def __init__(self, log_callback, on_status_change):
        self.driver = ADBDriver()
        self.vision = Vision()
        self.log = log_callback  # Функция для отправки логов в UI
        self.on_status_change = on_status_change  # Функция для управления кнопками UI

        self.stop_event = Event()
        self.worker_thread = None

        # Запускаем фоновый менеджер связи сразу при создании
        Thread(target=self._connection_manager, daemon=True).start()

    # --- МЕНЕДЖЕР СВЯЗИ ---
    def _connection_manager(self):
        while True:
            is_running = self.worker_thread and self.worker_thread.is_alive()

            if not self.driver.device:
                if self.driver.connect():
                    self.log("ADB: Связь установлена", "SUCCESS")
                    self.on_status_change(True, is_running)
                else:
                    self.on_status_change(False, is_running)
            else:
                try:
                    self.driver.device.shell("echo 1")
                    self.on_status_change(True, is_running)
                except:
                    self.log("ADB: Связь потеряна", "ERROR")
                    self.driver.device = None
                    self.on_status_change(False, is_running)
            time.sleep(5)

    # --- УПРАВЛЕНИЕ ---
    def start_loop(self):
        self.stop_event.clear()
        self.worker_thread = Thread(target=self._main_loop, daemon=True)
        self.worker_thread.start()
        self.log("Бот запущен", "SUCCESS")

    def stop_loop(self):
        self.stop_event.set()
        self.log("Остановка...", "WARNING")

    # --- ЛОГИКА (ГЛАВНЫЙ ЦИКЛ) ---
    def _main_loop(self):
        try:
            self.log("Загрузка ассетов...", "INFO")
            self._load_assets()

            while not self.stop_event.is_set():
                img = self.driver.get_screenshot()
                if img is None:
                    time.sleep(2)
                    continue

                state = self._get_state(img)
                self.log(f"ЭКРАН: {state.upper()}", "INFO")

                if state == "campaign":
                    self.push_campaign(img)
                elif state != "unknown":
                    self.navigate("campaign")

                if self.stop_event.wait(random.uniform(2.0, 3.0)):
                    break

        except Exception as e:
            self.log(f"Ошибка в цикле: {e}", "ERROR")

    # --- ДЕЙСТВИЯ ---
    def push_campaign(self, img):
        # 1. Битва
        if pos := self.vision.find_template(img, "battle_btn", threshold=0.85):
            self.click(pos[0], pos[1], "BATTLE")
            return

        # 2. Вызов
        if pos := self.vision.find_template(img, "challenge_btn", threshold=0.85):
            self.click(pos[0], pos[1], "CHALLENGE")
            return

        # 3. Старт (анимированная кнопка)
        if pos := self.vision.find_template(img, "start_battle", threshold=0.75):
            self.click(pos[0], pos[1], "START")
            return

    def navigate(self, target):
        if target in self.NAV_BUTTONS:
            self.click(self.NAV_BUTTONS[target], self.NAV_Y, target.upper())

    def click(self, x, y, label):
        if not self.driver.device:
            return

        fx = x + random.randint(-10, 10)
        fy = y + random.randint(-10, 10)

        self.log(f"TAP [{label}]: {fx},{fy}", "INFO")
        try:
            self.driver.device.shell(
                f"input swipe {fx} {fy} {fx} {fy} {random.randint(50, 150)}"
            )
            time.sleep(random.uniform(0.6, 1.0))
        except:
            self.driver.device = None

    # --- ВСПОМОГАТЕЛЬНЫЕ ---
    def _load_assets(self):
        for s in self.NAV_BUTTONS.keys():
            self.vision.load_template(s, f"{s}_active.png")

        # Загрузка боевых кнопок
        for name in ["battle_btn", "challenge_btn", "start_battle"]:
            self.vision.load_template(name, f"{name}.png")

    def _get_state(self, img):
        for s in self.NAV_BUTTONS.keys():
            if self.vision.find_template(img, s, threshold=0.93):
                return s
        return "unknown"
