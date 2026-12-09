import json
import glob
import os
import time
import random
from io import BytesIO
import requests
from PIL import Image
from ddgs import DDGS
from rembg import remove

MAX_WIDTH = 1000

def has_transparency(img: Image.Image) -> bool:
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        alpha = img.convert("RGBA").getchannel("A")
        # Проверяем, есть ли реально прозрачные пиксели (альфа < 250)
        return alpha.getextrema()[0] < 250
    return False

def download_and_save(query: str, save_path: str) -> bool:
    # Меняем расширение сохранения на .png для поддержки прозрачности
    png_path = os.path.splitext(save_path)[0] + ".png"
    
    # Пробуем 2 стратегии: сначала ищем готовый PNG без фона, затем студийное фото на белом фоне
    search_variants = [
        (f"{query} png transparent background", "transparent"),
        (f"{query} studio white background", "photo")
    ]
    
    for search_q, img_type in search_variants:
        for attempt in range(2):
            try:
                with DDGS() as ddgs:
                    results = list(ddgs.images(
                        search_q,
                        max_results=5,
                        type_image=img_type,
                        layout="Wide"
                    ))
                    
                for res in results:
                    img_url = res.get("image")
                    if not img_url:
                        continue
                    try:
                        resp = requests.get(
                            img_url,
                            timeout=12,
                            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
                        )
                        resp.raise_for_status()
                        
                        img = Image.open(BytesIO(resp.content)).convert("RGBA")
                        if img.width < 500:
                            continue
                        
                        # Если картинка не прозрачная — вырезаем фон нейросетью
                        if not has_transparency(img):
                            print("  -> Вырезаем фон через rembg...")
                            img = remove(img)
                        else:
                            print("  -> Найдено готовое фото без фона!")
                        
                        # Обрезаем лишние прозрачные поля вокруг машины
                        bbox = img.getbbox()
                        if bbox:
                            img = img.crop(bbox)
                        
                        # Масштабируем по ширине
                        if img.width > MAX_WIDTH:
                            ratio = MAX_WIDTH / float(img.width)
                            new_height = int(float(img.height) * ratio)
                            img = img.resize((MAX_WIDTH, new_height), Image.Resampling.LANCZOS)
                        
                        os.makedirs(os.path.dirname(png_path), exist_ok=True)
                        img.save(png_path, "PNG", optimize=True)
                        return True
                    except Exception:
                        continue
                break
            except Exception as e:
                if "Ratelimit" in str(e) or "202" in str(e):
                    wait_time = (attempt + 1) * 15
                    print(f"  [Пауза {wait_time} сек. из-за лимита поисковика...]")
                    time.sleep(wait_time)
                else:
                    break
    return False

def main():
    brand_files = sorted(glob.glob("data/brands/*.json"))
    for file_path in brand_files:
        with open(file_path, "r", encoding="utf-8") as f:
            cars = json.load(f)
            
        updated = False
        for car in cars:
            # Переводим путь в .png
            png_rel_path = os.path.splitext(car["image_path"].lstrip("/"))[0] + ".png"
            if car["image_path"] != "/" + png_rel_path:
                car["image_path"] = "/" + png_rel_path
                updated = True
                
            if os.path.exists(png_rel_path):
                print(f"[Пропуск] Уже есть: {png_rel_path}")
                continue
                
            print(f"[Скачивание] {car['brand']} {car['model']} -> {png_rel_path}...")
            if download_and_save(car["image_search_query"], png_rel_path):
                print("  -> Успешно сохранено без фона!")
            else:
                print("  -> Не удалось скачать подходящее фото.")
                
            time.sleep(random.uniform(5.0, 8.0))
            
        # Автоматически обновляем пути с .jpg на .png в JSON-файле
        if updated:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(cars, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
