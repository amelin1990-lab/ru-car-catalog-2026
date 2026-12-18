import os
from pathlib import Path
from rembg import remove
from PIL import Image

# Папки для исходных и готовых фото
INPUT_DIR = Path("raw_images")
OUTPUT_DIR = Path("images")

# Создаем папки, если они еще не созданы
INPUT_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# Поддерживаемые форматы исходников
VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

def process_images():
    files = [f for f in INPUT_DIR.iterdir() if f.suffix.lower() in VALID_EXTENSIONS]
    
    if not files:
        print(f"В папке '{INPUT_DIR}' нет изображений для обработки.")
        return

    print(f"Найдено файлов: {len(files)}. Начинаю удаление фона...")

    for file_path in files:
        # Итоговое имя файла с расширением .png
        output_path = OUTPUT_DIR / f"{file_path.stem}.png"
        
        try:
            print(f"Обработка: {file_path.name} -> {output_path.name}")
            with Image.open(file_path) as img:
                # Удаляем фон
                result = remove(img)
                # Сохраняем в PNG с прозрачностью
                result.save(output_path, "PNG")
                
            # Удаляем исходник из raw_images после успешной обработки
            # (закомментируйте строку ниже, если хотите сохранять оригиналы)
            file_path.unlink()
            
        except Exception as e:
            print(f"Ошибка при обработке {file_path.name}: {e}")

    print("Готово! Все изображения сохранены в папку 'images'.")

if __name__ == "__main__":
    process_images()
