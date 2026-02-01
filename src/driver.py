import adbutils
import cv2
import numpy as np


class ADBDriver:
    def __init__(self):
        self.device = None

    def connect(self):
        """Поиск и подключение к эмулятору через adbutils"""
        try:
            devices = adbutils.adb.device_list()
            if not devices:
                return False

            # Берем первое доступное устройство
            self.device = devices[0]
            return True
        except Exception as e:
            print(f"Ошибка подключения ADB: {e}")
            return False

    def get_screenshot(self):
        """Быстрый захват экрана в формат OpenCV"""
        if not self.device:
            return None

        # adbutils позволяет получить PIL Image напрямую
        pil_img = self.device.screenshot()
        # Конвертируем PIL (RGB) в OpenCV (BGR)
        open_cv_image = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        return open_cv_image

    def tap(self, x, y):
        """Нажатие по координатам"""
        if self.device:
            self.device.click(x, y)
