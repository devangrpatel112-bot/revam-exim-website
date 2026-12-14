"""Shared paths and helpers for the REVAM EXIM site build.

Folder layout this code expects (all relative to this file):
    website code/                 <- this folder
    ../result website/            <- build output (upload this)
    ../../basic information/      <- Word files and logo (read only)
    ../../products photo/         <- product photos (read only)
"""
import json
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
FINAL_DIR = CODE_DIR.parent
PROJECT_DIR = FINAL_DIR.parent
OUT_DIR = FINAL_DIR / "result website"

INFO_DIR = PROJECT_DIR / "basic information"
PHOTO_DIR = PROJECT_DIR / "products photo"
COMPANY_DOCX = INFO_DIR / "company profile.docx"
SPECS_DOCX = INFO_DIR / "products catagory and products specifactions.docx"
LOGO_FILE = INFO_DIR / "logo .jpeg"          # the ONLY logo used. Never "logo 2 0.5x.jpeg".

DATA_FILE = CODE_DIR / "data" / "products.json"
SITE_FILE = CODE_DIR / "data" / "site.json"
SRC_DIR = CODE_DIR / "src"

PHOTO_WIDTHS = (480, 800, 1280)


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def norm(text):
    """Collapse whitespace and unify dashes/quotes for text comparison."""
    import re
    text = (text.replace("–", "-").replace("—", "-")
                .replace("‘", "'").replace("’", "'")
                .replace("“", '"').replace("”", '"').replace("\xa0", " "))
    return re.sub(r"\s+", " ", text).strip()
