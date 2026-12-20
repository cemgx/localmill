import os
import sys
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def build():
    icon_path = BASE_DIR / "assets" / "localmill.ico"
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name", "Localmill",
        "--add-data", f"{BASE_DIR / 'templates'};templates",
        "--add-data", f"{BASE_DIR / 'static'};static",
        "--add-data", f"{BASE_DIR / 'assets'};assets",
        "--collect-all", "webview",
        "--collect-all", "clr_loader",
        "--collect-all", "pythonnet",
        "--collect-binaries", "pymupdf",
        "--collect-submodules", "cryptography",
        "--hidden-import", "pymupdf",
        "--hidden-import", "PIL",
        "--hidden-import", "PIL.Image",
        "--hidden-import", "PIL.ImageOps",
        "--hidden-import", "PIL.ImageDraw",
        "--hidden-import", "PIL.ImageFont",
        "--hidden-import", "PIL.ImageEnhance",
        "--hidden-import", "PIL.ImageFilter",
        "--hidden-import", "PIL.ExifTags",
        "--hidden-import", "qrcode",
        "--hidden-import", "qrcode.image.pil",
        "--hidden-import", "cryptography.hazmat.primitives.ciphers.aead",
        "--hidden-import", "cryptography.hazmat.primitives.kdf.pbkdf2",
        # Exclude heavy unrelated packages that may exist in the dev venv
        "--exclude-module", "onnxruntime",
        "--exclude-module", "numpy",
        "--exclude-module", "pymupdf_layout",
        "--exclude-module", "pymupdf4llm",
        "--exclude-module", "rich",
        "--exclude-module", "pygments",
        "--exclude-module", "typer",
        "--exclude-module", "pydantic",
        "--exclude-module", "psutil",
        "--exclude-module", "tkinter",
        "--exclude-module", "pytest",
        "--exclude-module", "matplotlib",
        "--exclude-module", "scipy",
    ]
    if icon_path.is_file():
        cmd += ["--icon", str(icon_path)]
    cmd.append(str(BASE_DIR / "app.py"))

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=str(BASE_DIR), check=True)
    exe = BASE_DIR / "dist" / "Localmill.exe"
    print(f"\nBuilt: {exe} ({exe.stat().st_size / (1024 * 1024):.1f} MB)")


if __name__ == "__main__":
    build()
