import os
import sys
import shutil
import json
import subprocess
import requests
from pathlib import Path
from PIL import Image
from tqdm import tqdm
from InquirerPy import inquirer
import imagehash

# Try YOLO
import torch
from ultralytics import YOLO

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "configs" / "config.json"
DATASET_DIR = BASE_DIR / "dataset"
MODEL_DIR = BASE_DIR / "models"

# Load config
if CONFIG_PATH.exists():
    with open(CONFIG_PATH, "r") as f:
        CONFIG = json.load(f)
else:
    print("❌ Missing configs/config.json")
    sys.exit(1)

# Load YOLO face detector
try:
    FACE_MODEL = YOLO(str(MODEL_DIR / "face_yolov9c.pt"))
except Exception as e:
    print(f"⚠️ Could not load YOLO model: {e}")
    FACE_MODEL = None

# Google Images Search
try:
    from google_images_search import GoogleImagesSearch
    GIS = GoogleImagesSearch(CONFIG["google_api_key"], CONFIG["google_cx"])
except Exception as e:
    print(f"⚠️ Google Images Search unavailable: {e}")
    GIS = None

def safe_print(msg):
    print(msg, flush=True)

def download_google_images(query, limit=10, out_dir=None):
    if GIS is None:
        safe_print("❌ Google Images Search not configured.")
        return 0

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    search_params = {
        "q": query,
        "num": min(limit, 10),
        "fileType": "jpg|png",
        "safe": "medium",
        "imgType": "photo",
    }

    total_downloaded = 0
    try:
        for start in range(1, limit + 1, 10):
            search_params["start"] = start
            GIS.search(search_params=search_params, path_to_dir=str(out_dir))
            total_downloaded += len(os.listdir(out_dir))
    except Exception as e:
        safe_print(f"⚠️ Error during image search: {e}")
    return total_downloaded

def deduplicate_images(image_dir):
    safe_print("🔍 Running deduplication and quality check...")
    seen = set()
    removed = 0
    for fname in os.listdir(image_dir):
        fpath = Path(image_dir) / fname
        if not fpath.is_file() or fname.startswith("."):
            continue
        try:
            with Image.open(fpath) as img:
                if img.width < CONFIG["dedup_min_width"] or img.height < CONFIG["dedup_min_height"]:
                    fpath.unlink()
                    removed += 1
                    continue
                h = str(imagehash.average_hash(img))
            if h in seen:
                fpath.unlink()
                removed += 1
            else:
                seen.add(h)
        except Exception:
            safe_print(f"⚠️ Skipped unreadable/corrupted image: {fname}")
            try:
                fpath.unlink()
            except:
                pass
            removed += 1
    safe_print(f"✅ Deduplication complete. {removed} files removed.")

def show_image(filepath):
    """Opens image with Preview silently in the background."""
    try:
        subprocess.Popen(
            ["open", "-g", filepath],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception as e:
        safe_print(f"⚠️ Could not preview image: {e}")

def manual_review(image_dir):
    safe_print("🖼️ Starting manual review...")
    keep_dir = DATASET_DIR / "reviewed"
    keep_dir.mkdir(parents=True, exist_ok=True)

    for fname in os.listdir(image_dir):
        fpath = Path(image_dir) / fname
        if not fpath.is_file():
            continue
        show_image(str(fpath))
        ans = input(f"Keep {fname}? [y/N]: ").strip().lower()
        if ans == "y":
            shutil.move(str(fpath), keep_dir / fname)
        else:
            fpath.unlink(missing_ok=True)
    safe_print("✅ Manual review complete.")

def main():
    answers = {
        "source": inquirer.select(
            message="Select image source:",
            choices=["google", "folder"],
            default="google"
        ).execute(),
        "character": inquirer.text(message="Enter character name to search:").execute(),
        "limit": int(inquirer.text(message="How many images to fetch?").execute()),
        "mode": inquirer.select(
            message="Choose processing mode:",
            choices=["manual", "auto"],
            default="manual"
        ).execute(),
        "dedup": inquirer.confirm(message="Enable deduplication?", default=True).execute(),
    }

    temp_dir = DATASET_DIR / "temp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    if answers["source"] == "google":
        count = download_google_images(answers["character"], answers["limit"], out_dir=temp_dir)
        if count == 0:
            safe_print("❌ No images downloaded. Please check your API key/CX or network.")
            sys.exit(1)
    else:
        folder_path = inquirer.text(message="Enter folder path:").execute()
        folder_path = Path(folder_path).expanduser()
        if not folder_path.exists():
            safe_print("❌ Folder not found.")
            sys.exit(1)
        for file in folder_path.iterdir():
            if file.is_file():
                shutil.copy(file, temp_dir)

    if answers["dedup"]:
        deduplicate_images(str(temp_dir))

    if answers["mode"] == "manual":
        manual_review(str(temp_dir))

    safe_print("\n✅ Dataset ready for Kohya training!")

if __name__ == "__main__":
    main()
