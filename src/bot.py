import gc
import time
import random
from threading import Thread, Event, Lock
from src.driver import ADBDriver
from src.vision import Vision


class AFKBot:
    """
    Класс, отвечающий за игровую логику.
    """

    NAV_REGISTRY = {
        "ranhorn": {"img": "ranhorn_active.png", "x": 90, "y": 1835},
        "forest": {"img": "forest_active.png", "x": 270, "y": 1835},
        "campaign": {"img": "campaign_active.png", "x": 450, "y": 1835},
        "expedition": {"img": "expedition_active.png", "x": 630, "y": 1835},
        "heroes": {"img": "heroes_active.png", "x": 810, "y": 1835},
        "guild": {"img": "guild_active.png", "x": 990, "y": 1835},
    }

    COMBAT_REGISTRY = {
        "ui_banner_anchor": {"img": "ui_banner_anchor.png", "thresh": 0.90},
        "ui_button_gift": {"img": "ui_button_gift.png", "thresh": 0.95},
        "ui_button_start": {"img": "ui_button_start.png", "thresh": 0.72},
        "ui_button_battle": {"img": "ui_button_battle.png", "thresh": 0.85},
        "ui_button_battle_auto": {"img": "ui_button_battle_auto.png", "thresh": 0.85},
        "ui_button_confirm": {"img": "ui_button_confirm.png", "thresh": 0.85},
        "ui_button_confirm_auto": {"img": "ui_button_confirm_auto.png", "thresh": 0.85},
        "ui_button_next": {"img": "ui_button_next.png", "thresh": 0.85},
        "ui_button_retry": {"img": "ui_button_retry.png", "thresh": 0.85},
        "ui_prompt_continue": {"img": "ui_prompt_continue.png", "thresh": 0.75},
        "ui_prompt_continue_auto": {
            "img": "ui_prompt_continue_auto.png",
            "thresh": 0.75,
        },
        "ui_popup_infinite_close": {
            "img": "ui_popup_infinite_close.png",
            "thresh": 0.85,
        },
    }

    POS_REGISTRY = {
        "global_close_zone": {"x": 900, "y": 1700},
    }

    def __init__(self, log_callback, on_status_change):
        self.driver = ADBDriver()
        self.vision = Vision()
        self.log = log_callback
        self.on_status_change = on_status_change

        self.stop_event = Event()
        self.worker_thread = None
        self.device_lock = Lock()
        self.click_history = {}

        self.last_click_time = {}

        # ПЕРЕКЛЮЧИЛ НА НОВУЮ ТАСКУ ДЛЯ ТЕСТА
        self.current_task = self.task_auto_push

        Thread(target=self._connection_manager, daemon=True).start()

    # --- МЕНЕДЖЕР СВЯЗИ (без изменений) ---
    def _connection_manager(self):
        while True:
            is_running = self.worker_thread and self.worker_thread.is_alive()
            with self.device_lock:
                device_connected = self.driver.device is not None

            if not device_connected:
                if self.driver.connect():
                    self.log("ADB: Связь установлена", "SUCCESS")
                    self.on_status_change(True, is_running)
                else:
                    self.on_status_change(False, is_running)
            else:
                try:
                    with self.device_lock:
                        if self.driver.device:
                            self.driver.device.shell("echo 1")
                    self.on_status_change(True, is_running)
                except Exception:
                    self.log("ADB: Связь потеряна (Ping timeout)", "ERROR")
                    with self.device_lock:
                        self.driver.device = None
                    self.on_status_change(False, is_running)
            time.sleep(5)

    def start_loop(self):
        if self.worker_thread and self.worker_thread.is_alive():
            return
        self.stop_event.clear()
        self.worker_thread = Thread(target=self._main_loop, daemon=True)
        self.worker_thread.start()

        self.log("Бот запущен", "SUCCESS")

    def stop_loop(self):
        self.stop_event.set()
        self.log("Остановка...", "WARNING")

    def _main_loop(self):
        loop_count = 0  # СЧЕТЧИК ЦИКЛОВ

        try:
            self.log("Загрузка ассетов...", "INFO")
            if not self._load_assets():
                self.log("Критическая ошибка: не все ассеты загружены", "ERROR")
                return

            while not self.stop_event.is_set():
                # --- 1. ОЧИСТКА ПАМЯТИ (GC) ---
                # Каждые 200 кадров (примерно раз в 2-3 минуты) принудительно чистим RAM
                loop_count += 1
                if loop_count % 200 == 0:
                    gc.collect()
                    # self.log("System: Очистка памяти (GC)", "INFO") # Можно раскомментить для дебага

                # --- 2. ПОЛУЧЕНИЕ КАДРА ---
                with self.device_lock:
                    if not self.driver.device:
                        time.sleep(1)
                        continue
                    img = self.driver.get_screenshot()

                if img is None:
                    time.sleep(0.5)
                    continue

                # --- 3. ЛОГИКА ---
                # Магазин/Офферы (на случай если вылезут посреди ночи)
                if self.vision.find_template(img, "ui_banner_anchor"):
                    self.log("МАГАЗИН: Обнаружен оффер", "WARNING")
                    self._quick_collect_free_gifts(img)
                    # Обязательно удаляем ссылку на img, чтобы помочь сборщику мусора
                    del img
                    continue

                close_pos = self.vision.find_template(
                    img, "ui_popup_infinite_close", threshold=0.85
                )

                if close_pos:
                    # ПРОВЕРКА: Не находимся ли мы в меню подготовки к бою?
                    # Если мы видим кнопку "Start" (синюю), значит этот крестик закрывает окно боя.
                    # Его трогать НЕЛЬЗЯ, его должна нажать сама задача.
                    is_battle_prep = self.vision.find_template(
                        img, "ui_button_start", threshold=0.7
                    )

                    if not is_battle_prep:
                        self.log(
                            "INTERCEPT: Обнаружено всплывающее окно. Закрываю...",
                            "WARNING",
                        )
                        self.click(close_pos[0], close_pos[1], "CLOSE_POPUP")
                        time.sleep(1.5)
                        del img
                        continue
                    else:
                        self.log(
                            "DEBUG: Вижу крестик, но это окно боя. Пропускаю.", "INFO"
                        )
                        pass

                if self.current_task:
                    self.current_task(img)

                # --- 4. ОСВОБОЖДЕНИЕ РЕСУРСОВ ---
                # Явно удаляем картинку из памяти в конце цикла
                del img

                # Пауза, чтобы не грузить CPU на 100%
                if self.stop_event.wait(0.01):
                    break

        except Exception as e:
            self.log(f"Ошибка в главном цикле: {e}", "ERROR")
            import traceback

            traceback.print_exc()
        finally:
            self.log("Бот остановлен", "INFO")

    # --- ЗАДАЧИ ---

    def task_push_campaign(self, img):
        state = self._get_state(img)
        if state in self.NAV_REGISTRY and state != "campaign":
            self.log(f"Навигация: идем в CAMPAIGN", "TASK")
            self.navigate("campaign")
            return

        priority = [
            "ui_button_start",
            "ui_button_next",
            "ui_button_retry",
            "ui_prompt_continue",
            "ui_button_battle",
            "ui_button_confirm",
        ]
        self._execute_combat_sequence(img, priority)

    def task_auto_push(self, img):
        state = self._get_state(img)
        if state in self.NAV_REGISTRY and state != "campaign":
            self.log(f"Навигация: идем в CAMPAIGN", "TASK")
            self.navigate("campaign")
            return

        priority = [
            "ui_button_start",
            "ui_button_next",
            "ui_button_retry",
            "ui_prompt_continue",
            "ui_prompt_continue_auto",
            "ui_button_battle_auto",
            "ui_prompt_continue",
            "ui_button_confirm",
            "ui_button_confirm_auto",
        ]

        self._execute_combat_sequence(img, priority)

    # --- ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ (без изменений) ---

    def _execute_combat_sequence(self, img, priority_list):
        current_time = time.time()

        for name in priority_list:
            params = self.COMBAT_REGISTRY.get(name)
            if not params:
                continue

            # --- 1. ПРОВЕРКА КУЛДАУНА (ЖЕСТКИЕ 4 СЕКУНДЫ) ---
            last_click = self.last_click_time.get(name, 0)

            # Если с момента последнего клика прошло меньше 4 сек -> пропускаем
            if current_time - last_click < 4.0:
                continue

            # --- 2. ПОИСК И КЛИК ---
            pos = self.vision.find_template(img, name, threshold=params["thresh"])
            if pos:
                self.click(pos[0], pos[1], name.upper())
                # Запоминаем время клика
                self.last_click_time[name] = current_time
                return True
        return False

    def _quick_collect_free_gifts(self, img):
        gift_positions = self.vision.find_all_templates(
            img, "ui_button_gift", threshold=0.95
        )
        if gift_positions:
            for x, y in gift_positions:
                coord_key = (x // 20, y // 20)
                if self.click_history.get(coord_key, 0) < 1:
                    self.click(x, y, "GIFT")
                    self.click_history[coord_key] = 1
                    time.sleep(0.4)
        self.log("Закрываю окно оффера", "INFO")
        self.click_static("global_close_zone")
        self.click_history.clear()
        time.sleep(0.8)

    def navigate(self, target):
        btn = self.NAV_REGISTRY.get(target)
        if btn:
            self.click(btn["x"], btn["y"], target.upper())

    def click_static(self, pos_name):
        coords = self.POS_REGISTRY.get(pos_name)
        if coords:
            self.click(coords["x"], coords["y"], pos_name.upper())

    def click(self, x, y, label):
        fx, fy = x + random.randint(-5, 5), y + random.randint(-5, 5)
        duration = random.randint(40, 80)
        with self.device_lock:
            if not self.driver.device:
                return
            try:
                self.driver.device.shell(f"input swipe {fx} {fy} {fx} {fy} {duration}")
            except Exception as e:
                self.log(f"Ошибка клика: {e}", "ERROR")
                self.driver.device = None

    def _load_assets(self):
        all_assets = {**self.NAV_REGISTRY, **self.COMBAT_REGISTRY}
        missing = []
        for key, data in all_assets.items():
            if not self.vision.load_template(key, data["img"]):
                missing.append(data["img"])
        if missing:
            self.log(f"Отсутствуют файлы: {', '.join(missing)}", "ERROR")
            return False
        return True

    def _get_state(self, img):
        for key in self.NAV_REGISTRY.keys():
            if self.vision.find_template(img, key, threshold=0.93):
                return key
        return "unknown"
