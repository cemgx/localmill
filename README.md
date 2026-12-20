# Localmill

Localmill is an offline desktop toolbox for everyday PDF, video, audio, image, and privacy tasks. Everything runs directly on your machine-no file uploads, no size caps, no accounts, and no network requests.

![Localmill Home (Dark Mode)](docs/screenshots/home-dark.png)

| Light Mode | Tool Workspace |
| :---: | :---: |
| ![Localmill Home (Light Mode)](docs/screenshots/home-light.png) | ![Localmill Tool Workspace](docs/screenshots/workspace-dark.png) |

---

## Getting Started

### Prerequisites

- **Python 3.10+**
- **FFmpeg** *(optional, required only for Video and Audio tools-all PDF, Image, and Privacy tools work without it)*
- **Windows:** Edge WebView2 Runtime (pre-installed on Windows 10/11)

### Windows

1. Clone the repository and create a virtual environment:

```powershell
git clone https://github.com/cemgx/localmill.git
cd localmill
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Install FFmpeg for video and audio tools (one-time setup):

```powershell
winget install Gyan.FFmpeg
```

   *(Restart your terminal after installing so `ffmpeg` is available on `PATH`, or place it in `C:\ffmpeg\bin\`.)*

3. Launch Localmill:
   - **Windowed (no console):** double-click `Localmill.vbs` (you can also pin a shortcut to your Desktop or Start menu).
   - **From terminal:**

```powershell
python app.py
```

### macOS and Linux

1. Clone the repository and install dependencies:

```bash
git clone https://github.com/cemgx/localmill.git
cd localmill
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Install FFmpeg (for video and audio tools):

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt install ffmpeg
```

3. Run the app:

```bash
python3 app.py
```

> **Tip:** If you prefer opening Localmill in your regular browser instead of the desktop window, start it with `LV_BROWSER_ONLY=1 python app.py` (or `$env:LV_BROWSER_ONLY="1"; python app.py` in PowerShell).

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
