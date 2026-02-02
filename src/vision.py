import cv2
import numpy as np
from src.utils import resource_path


class Vision:
    def __init__(self):
        self.templates = {}

    def load_template(self, name, filename):
        path = resource_path(f"assets/{filename}")
        img = cv2.imread(path)
        if img is not None:
            self.templates[name] = img
            return True
        return False

    def find_template(self, screen, template_name, threshold=0.9):
        if template_name not in self.templates:
            return None

        template = self.templates[template_name]
        res = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)

        if max_val >= threshold:
            h, w = template.shape[:2]
            return (max_loc[0] + w // 2, max_loc[1] + h // 2)
        return None

    def find_all_templates(self, screen, template_name, threshold=0.9):
        """Находит ВСЕ вхождения шаблона на экране"""
        if template_name not in self.templates:
            return []

        template = self.templates[template_name]
        h, w = template.shape[:2]

        res = cv2.matchTemplate(screen, template, cv2.TM_CCOEFF_NORMED)

        # Находим все места, где совпадение выше порога
        loc = np.where(res >= threshold)

        points = []
        # loc возвращает (y, x), поэтому инвертируем для получения (x, y)
        for pt in zip(*loc[::-1]):
            # Добавляем центр найденного объекта
            center = (pt[0] + w // 2, pt[1] + h // 2)

            # Важно: OpenCV находит много точек рядом для одной кнопки.
            # Фильтруем слишком близкие точки, чтобы не кликать 100 раз в одно место.
            if not any(
                abs(center[0] - p[0]) < 20 and abs(center[1] - p[1]) < 20
                for p in points
            ):
                points.append(center)

        return points
