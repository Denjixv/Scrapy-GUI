import os
import sys
import requests
from pathlib import Path

def download_model():
    print("="*60)
    print("AI Agent - Local Model Downloader")
    print("="*60)
    
    ROOT = Path(__file__).resolve().parent.parent.parent
    MODEL_NAME = "Phi-3-mini-4k-instruct.Q4_0.gguf"
    MODEL_DIR = ROOT / "backend" / "models"
    MODEL_PATH = MODEL_DIR / MODEL_NAME
    URL = f"https://gpt4all.io/models/gguf/{MODEL_NAME}"
    
    print(f"Target: {MODEL_PATH}")
    
    if MODEL_PATH.exists():
        print(f"Model already exists at {MODEL_PATH}")
        return

    print(f"Downloading {MODEL_NAME} ...")
    print("This file is ~2.2GB. Please stay connected to the internet.")
    
    try:
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(URL, stream=True, headers=headers)
        response.raise_for_status()
        
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0
        
        with open(MODEL_PATH, 'wb') as f:
            for chunk in response.iter_content(chunk_size=1024*1024):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    percent = int(100 * downloaded / total_size)
                    bar = "=" * (percent // 2) + " " * (50 - (percent // 2))
                    sys.stdout.write(f"\r[{bar}] {percent}% ({downloaded/(1024*1024):.1f}/{total_size/(1024*1024):.1f} MB)")
                    sys.stdout.flush()
        
        print("\n\nSUCCESS! Model downloaded successfully.")
        
        # Update config
        import json
        CONFIG_FILE = ROOT / "backend" / "config" / "model_config.json"
        config = {
            "active_model": MODEL_NAME,
            "model_name": "Phi-3",
            "enabled": True
        }
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"Config updated: {CONFIG_FILE}")
        
    except Exception as e:
        print(f"\n\nERROR: {e}")
        if MODEL_PATH.exists():
            os.remove(MODEL_PATH)
        sys.exit(1)

if __name__ == "__main__":
    download_model()
    print("\nYou can now restart the main app (START.cmd).")
    input("\nPress Enter to exit...")
