"""Rebuild the whole site from scratch and verify it.

    python make.py              images + pages + both verification scripts
    python make.py --extract    also re-read the specifications Word file into data/products.json first
                                (proofread the diff of products.json afterwards)

The output folder "../result website" is deleted and recreated, so it only ever holds the finished site.
"""
import shutil
import subprocess
import sys
from pathlib import Path

from common import CODE_DIR, OUT_DIR, FINAL_DIR


def run(*args):
    print("\n>", " ".join(str(a) for a in args))
    r = subprocess.run([sys.executable, *args], cwd=CODE_DIR)
    if r.returncode:
        sys.exit(f"FAILED: {' '.join(str(a) for a in args)}")


def main():
    if "--extract" in sys.argv:
        run("scripts/extract_specs.py")
    # safety: only ever delete the result folder inside "final website"
    assert OUT_DIR.parent == FINAL_DIR and OUT_DIR.name == "result website"
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    run("scripts/process_images.py")
    run("build.py")
    run("tests/verify_products.py")
    run("tests/verify_content.py")
    print("\nAll done. Open:", Path(OUT_DIR, "index.html"))


if __name__ == "__main__":
    main()
