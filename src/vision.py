import cv2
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
