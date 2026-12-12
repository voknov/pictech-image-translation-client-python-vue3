"""本地凭据仅由后端读取，部署环境变量优先。"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

PICOTECH_BASE_URL = os.getenv("PICOTECH_BASE_URL", "https://pictech.top/pictech/commonapi").strip().rstrip("/")
PICOTECH_API_KEY = os.getenv("PICOTECH_API_KEY", "").strip()
PICOTECH_SECRET = os.getenv("PICOTECH_SECRET", "").strip()
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "uploads")
