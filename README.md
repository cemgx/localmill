<h1><img src="static/icon.svg" width="36" height="36" align="absmiddle" alt="Localmill" />&nbsp; Localmill</h1>

Localmill is an offline desktop toolbox for everyday PDF, video, audio, image, and privacy tasks. Everything runs directly on your machine - no file uploads, no size caps, no accounts, and no network requests.

**[Download for Windows (.exe)](https://github.com/cemgx/localmill/releases/download/v1.0.0/Localmill-v1.0.0-win-x64.exe)** · **[All Releases](https://github.com/cemgx/localmill/releases/latest)**

![Localmill Home (Dark Mode)](docs/screenshots/home-dark.png)

| Light Mode | Tool Workspace |
| :---: | :---: |
| ![Localmill Home (Light Mode)](docs/screenshots/home-light.png) | ![Localmill Tool Workspace](docs/screenshots/workspace-dark.png) |

---

## Installation and Running

### Option 1: Standalone Windows App (Recommended)

No Python installation or setup wizard is required.

1. Download **[Localmill-v1.0.0-win-x64.exe](https://github.com/cemgx/localmill/releases/download/v1.0.0/Localmill-v1.0.0-win-x64.exe)** from the [Releases page](https://github.com/cemgx/localmill/releases/latest).
2. Double-click `Localmill-v1.0.0-win-x64.exe` to launch the app.
   - Because this is an unsigned open-source build, Windows SmartScreen may show a warning on first run. Click **More info**, then **Run anyway**.
3. *(Optional, for Video & Audio tools only)* Install FFmpeg once in PowerShell:

```powershell
winget install Gyan.FFmpeg
```

   All PDF, Image, and Privacy tools work immediately without FFmpeg.

---

### Option 2: Run or Build from Source (Windows, macOS, Linux)

#### Prerequisites

- **Python 3.10+**
- **FFmpeg** *(optional, required only for Video and Audio tools)*
- **Windows:** Edge WebView2 Runtime (pre-installed on Windows 10/11)

#### Windows

```powershell
git clone https://github.com/cemgx/localmill.git
cd localmill
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

*(You can also double-click `Localmill.vbs` to launch without a console window, or run `pip install pyinstaller` followed by `python build_exe.py` to build your own standalone `.exe`.)*

#### macOS and Linux

```bash
git clone https://github.com/cemgx/localmill.git
cd localmill
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Install FFmpeg if you need the video and audio tools (`brew install ffmpeg` on macOS, `sudo apt install ffmpeg` on Ubuntu/Debian).

> **Tip:** To open Localmill in your regular web browser instead of the desktop window, start it with `LV_BROWSER_ONLY=1 python app.py` (or `$env:LV_BROWSER_ONLY="1"; python app.py` in PowerShell).

---

## What's Included (34 Offline Tools)

- **PDF (10 tools):** Merge, split & extract page ranges, delete/reorder/reverse pages, compress, AES-256 encrypt & unlock, rotate pages, images to PDF (auto portrait/landscape A4 or fit), PDF to PNG/JPG/WebP (up to 300 DPI), extract text, and diagonal/horizontal text watermarking.
- **Video (7 tools):** Lossless & frame-accurate trim with live preview, lossless & resolution-normalized merge, H.264 compression, palette-optimized video-to-GIF, extract MP3/WAV or lossless mute, format converter (MP4, MKV, MOV, WebM), and speed adjustment (0.25x–4x) with rotate/flip.
- **Audio & MP3 (5 tools):** Built-in player trim, multi-format merge (auto-resampled), batch convert (MP3, WAV, FLAC, M4A, OGG), volume gain (dB) & speed control, and EBU R128 loudness normalization with optional silence trimming.
- **Images (6 tools):** Batch convert (WebP, PNG, JPG, BMP, multi-size ICO), compress & resize while preserving PNG transparency, full EXIF/GPS/metadata scrubbing with removal report, rotate & mirror, text watermark & quick filters, and aspect-ratio or custom crop with a live preview guide.
- **Privacy & Utilities (6 tools):** Streaming AES-256-GCM file vault (`.lmill`, also decrypts legacy `.lvault` files), offline QR code generator with URL/Wi-Fi/IBAN presets, cryptographic password generator with entropy readout, MD5/SHA-1/SHA-256/SHA-512 checksum verifier, ZIP archive creator & Zip-Slip-safe extractor, and an offline JSON / Base64 / URL / UUID / Unix timestamp text studio.

### Interface Highlights

- **One-click language switch:** Toggle instantly between **English (`EN`)** and **Turkish (`TR`)** from the top bar.
- **Dark & Light themes:** Automatically saved between sessions, including native dark title bar matching on Windows.
- **Keyboard shortcuts:** `Ctrl+K` to search tools, `Ctrl+Enter` to run the active tool, `Esc` to close.
- **Favorites:** Star any tool to pin it to the top of your workspace.

---

## Architecture and Privacy

Localmill uses a lightweight **PyWebView** desktop shell backed by a local **Flask** server bound exclusively to `127.0.0.1` on an ephemeral port.

- **Local-only access:** Every API and media stream request requires a per-session random token, and file streaming is strictly limited to files you explicitly select or output.
- **Native processing speed:** Heavy lifting is handled directly by **PyMuPDF** (PDF), **Pillow** (images), **FFmpeg** (video & audio), and **cryptography** (PBKDF2-HMAC-SHA256 + chunked AES-256-GCM for multi-GB files without high memory usage).
- **Zero telemetry:** No analytics, no external font CDNs, and no outbound connections of any kind.

---

## License

Localmill is open-source software licensed under the [MIT License](LICENSE).
