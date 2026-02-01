import os
import sys
from datetime import datetime


def resource_path(relative_path):
    """Получает абсолютный путь к ресурсам, работает для dev и для PyInstaller (.exe)"""
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def get_timestamp():
    return datetime.now().strftime("%H:%M:%S")
