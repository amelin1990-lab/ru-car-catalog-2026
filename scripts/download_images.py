import glob
import json
import os
import time
from io import BytesIO
from pathlib import Path

import requests
from duckduckgo_search import DDGS
from PIL import Image

MAX_WIDTH = 1000
MIN_WIDTH = 500
QUALITY = 85
REQUEST_TIMEOUT = 10
REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0"}
REQUEST_DELAY_SECONDS = 2.5


def download_and_save(query: str, save_path: str) -> bool:
    """Search for an image and save the first suitable result as an optimized JPEG."""
    try:
        with DDGS() as ddgs:
            results = list(
                ddgs.images(
                    keywords=query,
                    max_results=5,
                    type_image="photo",
                    layout="Wide",
                )
            )

        for result in results:
            image_url = result.get("image")
            if not image_url:
                continue

            try:
                response = requests.get(
                    image_url,
                    timeout=REQUEST_TIMEOUT,
                    headers=REQUEST_HEADERS,
                )
                response.raise_for_status()

                with Image.open(BytesIO(response.content)) as source_image:
                    image = source_image.convert("RGB")

                if image.width < MIN_WIDTH:
                    continue

                if image.width > MAX_WIDTH:
                    new_height = int(image.height * MAX_WIDTH / image.width)
                    image = image.resize(
                        (MAX_WIDTH, new_height),
                        Image.Resampling.LANCZOS,
                    )

                destination = Path(save_path)
                destination.parent.mkdir(parents=True, exist_ok=True)
                image.save(destination, "JPEG", quality=QUALITY, optimize=True)
                return True
            except Exception:
                # Search results may be unavailable, invalid, or not decodable images.
                continue
    except Exception as error:
        print(f"  [Ошибка поиска] {query}: {error}")

    return False


def main() -> None:
    # Resolve paths relative to the repository root, not the caller's working directory.
    repository_root = Path(__file__).resolve().parent.parent
    brand_files = sorted(glob.glob(str(repository_root / "data" / "brands" / "*.json")))

    if not brand_files:
        print("Файлы марок в data/brands/ не найдены.")
        return

    for file_path in brand_files:
        with open(file_path, "r", encoding="utf-8") as brand_file:
            cars = json.load(brand_file)

        for car in cars:
            relative_path = car["image_path"].lstrip("/")
            save_path = repository_root / relative_path

            if save_path.exists():
                print(f"[Пропуск] Уже есть: {relative_path}")
                continue

            print(
                f"[Скачивание] {car['brand']} {car['model']} "
                f"-> {relative_path}..."
            )
            success = download_and_save(car["image_search_query"], str(save_path))

            if success:
                print("  -> Успешно сохранено!")
            else:
                print("  -> Не удалось скачать подходящее фото.")

            # Pause between searches to reduce the chance of search throttling.
            time.sleep(REQUEST_DELAY_SECONDS)


if __name__ == "__main__":
    main()
