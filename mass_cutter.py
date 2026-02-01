import cv2
import os


def mass_extract_assets():
    # Точные настройки для 1080x1920
    screen_height = 1920
    menu_height = 161
    bottom_offset = 4

    # Центр меню по вертикали (~1836)
    crop_center_y = screen_height - bottom_offset - (menu_height // 2)

    # Делаем ассет уже, чтобы не цеплять восклицательный знак в углу
    crop_width = 100  # Сузили со 140 до 100
    crop_height = 140  # Высоту оставили для захвата градиента свечения

    # Координаты для нарезки
    y1 = int(crop_center_y - (crop_height // 2))
    y2 = int(crop_center_y + (crop_height // 2))

    mapping = {
        "screen_ranhorn.png": 0,
        "screen_forest.png": 1,
        "screen_campaign.png": 2,
        "screen_expedition.png": 3,
        "screen_heroes.png": 4,
        "screen_guild.png": 5,
    }

    if not os.path.exists("assets"):
        os.makedirs("assets")

    for filename, index in mapping.items():
        path = f"debug_screens/{filename}"
        img = cv2.imread(path)

        if img is None:
            print(f"Файл не найден: {path}")
            continue

        # Центр X для каждой из 6 кнопок (шаг 180)
        center_x = (index * 180) + 90

        x1 = int(center_x - (crop_width // 2))
        x2 = int(center_x + (crop_width // 2))

        # Нарезка [y_start:y_end, x_start:x_end]
        crop = img[y1:y2, x1:x2]

        asset_name = filename.replace("screen_", "").replace(".png", "_active.png")
        cv2.imwrite(f"assets/{asset_name}", crop)
        print(
            f"Обновлен узкий ассет: assets/{asset_name} (размер: {crop_width}x{crop_height})"
        )


if __name__ == "__main__":
    mass_extract_assets()
