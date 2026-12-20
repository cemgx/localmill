import os
import re
import io
import math
import time
import base64
import struct
import shutil
import hashlib
import secrets
import string
import zipfile
import tempfile
import subprocess
from pathlib import Path

NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0

# Lazy module & binary caches (keeps startup fast & avoids blocking UI thread)
_FITZ = None
_PIL_MODS = None
_QRCODE = None
_CRYPTO_MODS = None
_FFMPEG_BIN = None
_FFPROBE_BIN = None


def _t(lang: str, tr: str, en: str) -> str:
    return en if (lang or "tr").lower().startswith("en") else tr


def _fitz():
    global _FITZ
    if _FITZ is None:
        try:
            import pymupdf as fitz_mod
        except ImportError:
            import fitz as fitz_mod
        _FITZ = fitz_mod
    return _FITZ


def _pil():
    global _PIL_MODS
    if _PIL_MODS is None:
        from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageEnhance, ImageFilter, ExifTags
        _PIL_MODS = (Image, ImageOps, ImageDraw, ImageFont, ImageEnhance, ImageFilter, ExifTags)
    return _PIL_MODS


def _qrcode():
    global _QRCODE
    if _QRCODE is None:
        import qrcode as qr_mod
        _QRCODE = qr_mod
    return _QRCODE


def _crypto():
    global _CRYPTO_MODS
    if _CRYPTO_MODS is None:
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        _CRYPTO_MODS = (hashes, PBKDF2HMAC, AESGCM)
    return _CRYPTO_MODS


def _find_binary(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    if os.name == "nt":
        exe = f"{name}.exe"
        candidates = [
            rf"C:\ffmpeg\bin\{exe}",
            rf"C:\ffmpeg\{exe}",
            os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Links", exe),
            os.path.join(os.environ.get("USERPROFILE", ""), "scoop", "shims", exe),
            rf"C:\ProgramData\chocolatey\bin\{exe}",
        ]
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        if os.path.isdir(r"C:\ffmpeg"):
            for p in Path(r"C:\ffmpeg").rglob(exe):
                return str(p)
    if name == "ffmpeg":
        try:
            import imageio_ffmpeg
            return imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError:
            pass
    return None


def get_ffmpeg() -> str | None:
    global _FFMPEG_BIN
    if _FFMPEG_BIN is None:
        _FFMPEG_BIN = _find_binary("ffmpeg") or ""
    return _FFMPEG_BIN or None


def get_ffprobe() -> str | None:
    global _FFPROBE_BIN
    if _FFPROBE_BIN is None:
        ff = get_ffmpeg()
        if ff:
            sibling = os.path.join(os.path.dirname(ff), "ffprobe.exe" if os.name == "nt" else "ffprobe")
            if os.path.isfile(sibling):
                _FFPROBE_BIN = sibling
        if not _FFPROBE_BIN:
            _FFPROBE_BIN = _find_binary("ffprobe") or ""
    return _FFPROBE_BIN or None


def has_ffmpeg() -> bool:
    return bool(get_ffmpeg())


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def unique_out(out_dir: str, stem: str, ext: str) -> str:
    ensure_dir(out_dir)
    safe_stem = re.sub(r'[\\/:*?"<>|\x00-\x1f]+', "_", stem).strip(" .") or "output"
    ext = ext.lstrip(".")
    candidate = os.path.join(out_dir, f"{safe_stem}.{ext}")
    if not os.path.exists(candidate):
        return candidate
    idx = 2
    while True:
        candidate = os.path.join(out_dir, f"{safe_stem}_{idx}.{ext}")
        if not os.path.exists(candidate):
            return candidate
        idx += 1


def total_size(paths) -> int:
    total = 0
    for p in paths:
        if p and os.path.isfile(p):
            total += os.path.getsize(p)
    return total


def opt_int(options: dict, key: str, default: int, lo: int | None = None, hi: int | None = None) -> int:
    raw = options.get(key, default)
    if raw is None or str(raw).strip() == "":
        val = default
    else:
        try:
            val = int(float(str(raw).strip().replace(",", ".")))
        except (ValueError, TypeError):
            val = default
    if lo is not None:
        val = max(lo, val)
    if hi is not None:
        val = min(hi, val)
    return val


def opt_float(options: dict, key: str, default: float, lo: float | None = None, hi: float | None = None) -> float:
    raw = options.get(key, default)
    if raw is None or str(raw).strip() == "":
        val = default
    else:
        try:
            val = float(str(raw).strip().replace(",", "."))
        except (ValueError, TypeError):
            val = default
    if lo is not None:
        val = max(lo, val)
    if hi is not None:
        val = min(hi, val)
    return val


def opt_bool(options: dict, key: str, default: bool = False) -> bool:
    raw = options.get(key, default)
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        return raw.strip().lower() in ("1", "true", "yes", "on")
    return bool(raw)


def _check_files_exist(files: list[str], lang: str):
    for f in files:
        if not f or not os.path.isfile(f):
            raise ValueError(_t(
                lang,
                f"Dosya bulunamadı: {os.path.basename(f or '')}",
                f"File not found: {os.path.basename(f or '')}",
            ))


def parse_page_ranges(spec: str, max_pages: int, lang: str = "tr") -> list[int]:
    if max_pages <= 0:
        raise ValueError(_t(lang, "PDF dosyasında sayfa bulunamadı.", "PDF has no pages."))
    if not spec or not spec.strip():
        return list(range(max_pages))
    pages = []
    seen = set()
    for raw_part in spec.split(","):
        part = raw_part.strip()
        if not part:
            continue
        if "-" in part:
            pieces = part.split("-")
            if len(pieces) != 2:
                raise ValueError(_t(
                    lang,
                    f"Geçersiz sayfa aralığı: '{part}'. Örnek: 1-3, 5",
                    f"Invalid page range: '{part}'. Example: 1-3, 5",
                ))
            a_str, b_str = pieces[0].strip(), pieces[1].strip()
            try:
                a = 1 if a_str == "" else int(a_str)
                b = max_pages if b_str == "" else int(b_str)
            except ValueError:
                raise ValueError(_t(
                    lang,
                    f"Geçersiz sayfa numarası: '{part}'. Örnek: 1-3, 5",
                    f"Invalid page number: '{part}'. Example: 1-3, 5",
                ))
            if a < 1 or b < 1:
                raise ValueError(_t(
                    lang,
                    "Sayfa numaraları 1 veya daha büyük olmalıdır.",
                    "Page numbers must be 1 or greater.",
                ))
            if a > max_pages and b > max_pages:
                continue
            step = 1 if a <= b else -1
            for p in range(a, b + step, step):
                idx = p - 1
                if 0 <= idx < max_pages and idx not in seen:
                    seen.add(idx)
                    pages.append(idx)
        else:
            try:
                p = int(part)
            except ValueError:
                raise ValueError(_t(
                    lang,
                    f"Geçersiz sayfa numarası: '{part}'. Örnek: 1-3, 5",
                    f"Invalid page number: '{part}'. Example: 1-3, 5",
                ))
            idx = p - 1
            if 0 <= idx < max_pages and idx not in seen:
                seen.add(idx)
                pages.append(idx)
    if not pages:
        raise ValueError(_t(
            lang,
            f"Geçerli sayfa bulunamadı (Bu PDF {max_pages} sayfa). Örnek: 1-3, 5",
            f"No valid pages matched (this PDF has {max_pages} pages). Example: 1-3, 5",
        ))
    return pages


def parse_timestamp(ts: str, lang: str = "tr") -> str:
    if ts is None:
        return ""
    ts = str(ts).strip().replace(",", ".")
    if not ts:
        return ""
    if re.match(r"^\d+(\.\d+)?$", ts):
        return ts
    if re.match(r"^\d{1,2}:\d{1,2}(\.\d+)?$", ts):
        parts = ts.split(":")
        if float(parts[1]) >= 60:
            raise ValueError(_t(
                lang,
                f"Geçersiz saniye değeri: {ts} (Saniye 60'tan küçük olmalıdır)",
                f"Invalid seconds value: {ts} (seconds must be under 60)",
            ))
        return f"00:{ts}"
    if re.match(r"^\d{1,2}:\d{1,2}:\d{1,2}(\.\d+)?$", ts):
        parts = ts.split(":")
        if int(parts[1]) >= 60 or float(parts[2]) >= 60:
            raise ValueError(_t(
                lang,
                f"Geçersiz zaman değeri: {ts} (Dakika ve saniye 60'tan küçük olmalıdır)",
                f"Invalid timestamp: {ts} (minutes and seconds must be under 60)",
            ))
        return ts
    raise ValueError(_t(
        lang,
        f"Geçersiz zaman formatı: {ts} (Örnek: 00:01:25 veya 85)",
        f"Invalid timestamp format: {ts} (Example: 00:01:25 or 85)",
    ))


def timestamp_to_seconds(ts: str) -> float:
    if not ts:
        return 0.0
    if ":" not in ts:
        return float(ts)
    parts = ts.split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])


def run_ffmpeg(args: list[str], lang: str = "tr"):
    ff = get_ffmpeg()
    if not ff:
        raise RuntimeError(_t(
            lang,
            "FFmpeg sistemde bulunamadı. Video ve ses araçları için FFmpeg kurulu olmalıdır.",
            "FFmpeg was not found on your system. Please install FFmpeg to use video and audio tools.",
        ))
    cmd = [ff, "-y", "-hide_banner", "-loglevel", "error"] + args
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=NO_WINDOW,
        )
    except FileNotFoundError:
        raise RuntimeError(_t(
            lang,
            "FFmpeg çalıştırılamadı. Lütfen FFmpeg'in PATH veya C:\\ffmpeg\\bin içinde olduğundan emin olun.",
            "Could not run FFmpeg. Please ensure FFmpeg is in your PATH.",
        ))
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", errors="ignore").strip()
        # Trim overly verbose FFmpeg output to last meaningful lines
        err_lines = [ln.strip() for ln in err.splitlines() if ln.strip()]
        short_err = " | ".join(err_lines[-3:]) if err_lines else _t(lang, "İşlem tamamlanamadı.", "Operation failed.")
        raise RuntimeError(f"FFmpeg: {short_err}")


def probe_media(path: str) -> dict:
    """Return basic media metadata using ffprobe if available."""
    fp = get_ffprobe()
    if not fp or not os.path.isfile(path):
        return {}
    try:
        import json
        cmd = [
            fp, "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,width,height",
            "-of", "json", path,
        ]
        proc = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            creationflags=NO_WINDOW, timeout=8,
        )
        if proc.returncode != 0:
            return {}
        info = json.loads(proc.stdout.decode("utf-8", errors="ignore") or "{}")
        streams = info.get("streams", [])
        fmt = info.get("format", {})
        res = {
            "has_video": False,
            "has_audio": False,
            "width": 0,
            "height": 0,
            "duration": float(fmt.get("duration") or 0),
        }
        for s in streams:
            ct = s.get("codec_type")
            if ct == "video" and not res["has_video"]:
                res["has_video"] = True
                res["width"] = int(s.get("width") or 0)
                res["height"] = int(s.get("height") or 0)
            elif ct == "audio":
                res["has_audio"] = True
        return res
    except Exception:
        return {}


def inspect_file(path: str) -> dict:
    """Lightweight local metadata for UI display (PDF page count, image dimensions, media duration)."""
    if not path or not os.path.isfile(path):
        return {}
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        try:
            fitz = _fitz()
            with fitz.open(path) as doc:
                return {"type": "pdf", "pages": len(doc), "encrypted": bool(doc.needs_pass)}
        except Exception:
            return {}
    if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif", ".gif"):
        try:
            Image, ImageOps = _pil()[:2]
            with Image.open(path) as im:
                im = ImageOps.exif_transpose(im)
                return {"type": "image", "width": im.width, "height": im.height}
        except Exception:
            return {}
    if ext in (".mp4", ".mkv", ".mov", ".webm", ".avi", ".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"):
        info = probe_media(path)
        if info:
            return {"type": "media", **info}
    return {}


def pick_system_font() -> str | None:
    candidates = []
    if os.name == "nt":
        candidates = [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
            r"C:\Windows\Fonts\tahoma.ttf",
        ]
    else:
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
        ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


def _ensure_pdf_unlocked(doc, src_path: str, lang: str):
    if doc.needs_pass:
        raise ValueError(_t(
            lang,
            f"'{os.path.basename(src_path)}' parola ile korunuyor. Önce 'PDF Şifre Kaldır' aracını kullanın.",
            f"'{os.path.basename(src_path)}' is password-protected. Unlock it first with the PDF Security tool.",
        ))


def _normalize_image_rgb(im, bg_color=(255, 255, 255)):
    """Safely convert any Pillow image mode (including 16-bit, CMYK, palette, RGBA) to RGB."""
    Image = _pil()[0]
    if im.mode in ("I;16", "I;16L", "I;16B", "I"):
        im = im.point(lambda x: x >> 8 if x > 255 else x).convert("L")
    if im.mode == "P":
        im = im.convert("RGBA" if "transparency" in im.info else "RGB")
    if im.mode in ("RGBA", "LA", "PA"):
        bg = Image.new("RGB", im.size, bg_color)
        im_rgba = im.convert("RGBA")
        bg.paste(im_rgba, mask=im_rgba.split()[-1])
        return bg
    if im.mode != "RGB":
        return im.convert("RGB")
    return im


def _normalize_image_rgba(im):
    """Safely convert any Pillow image mode to RGBA without losing palette/alpha."""
    if im.mode in ("I;16", "I;16L", "I;16B", "I"):
        im = im.point(lambda x: x >> 8 if x > 255 else x).convert("L")
    if im.mode != "RGBA":
        return im.convert("RGBA")
    return im


def _audio_codec_args(ext: str, bitrate: str = "192k") -> list[str]:
    ext = ext.lower().lstrip(".")
    return {
        "mp3": ["-c:a", "libmp3lame", "-b:a", bitrate],
        "wav": ["-c:a", "pcm_s16le"],
        "flac": ["-c:a", "flac"],
        "ogg": ["-c:a", "libvorbis", "-b:a", bitrate],
        "m4a": ["-c:a", "aac", "-b:a", bitrate],
        "aac": ["-c:a", "aac", "-b:a", bitrate],
    }.get(ext, ["-c:a", "libmp3lame", "-b:a", bitrate])


def _build_atempo_chain(speed: float) -> str:
    """Build valid FFmpeg atempo filter chain for any speed in [0.25, 4.0]."""
    speed = max(0.25, min(4.0, speed))
    filters = []
    cur = speed
    while cur > 2.0:
        filters.append("atempo=2.0")
        cur /= 2.0
    while cur < 0.5:
        filters.append("atempo=0.5")
        cur /= 0.5
    filters.append(f"atempo={cur:.4f}")
    return ",".join(filters)


# ==========================================
# PDF ENGINE (PyMuPDF - Native C Speed)
# ==========================================

def pdf_merge(files, options, out_dir, lang="tr"):
    if len(files) < 2:
        raise ValueError(_t(lang, "Birleştirmek için en az 2 PDF seçmelisiniz.", "Select at least 2 PDF files to merge."))
    _check_files_exist(files, lang)
    fitz = _fitz()
    name = (options.get("output_name") or "").strip() or _t(lang, "birlesmis_pdf", "merged_pdf")
    out_path = unique_out(out_dir, name, "pdf")
    merged = fitz.open()
    try:
        for f in files:
            with fitz.open(f) as src:
                _ensure_pdf_unlocked(src, f, lang)
                merged.insert_pdf(src)
        merged.save(out_path, garbage=3, deflate=True)
    finally:
        merged.close()
    return {
        "message": _t(lang, f"{len(files)} PDF başarıyla birleştirildi.", f"Merged {len(files)} PDF files successfully."),
        "output_files": [out_path],
        "stats": {"before_size": total_size(files), "after_size": total_size([out_path])},
    }


def pdf_split(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir PDF dosyası seçin.", "Please select a PDF file."))
    _check_files_exist(files[:1], lang)
    fitz = _fitz()
    src_path = files[0]
    mode = options.get("mode", "range")
    pages_spec = options.get("pages", "")
    stem = Path(src_path).stem
    outputs = []

    with fitz.open(src_path) as doc:
        _ensure_pdf_unlocked(doc, src_path, lang)
        total = len(doc)
        if mode == "all":
            sub_dir = ensure_dir(os.path.join(out_dir, f"{stem}_{_t(lang, 'sayfalar', 'pages')}"))
            for i in range(total):
                out_p = unique_out(sub_dir, f"{stem}_{_t(lang, 'sayfa', 'page')}_{i+1}", "pdf")
                new_doc = fitz.open()
                try:
                    new_doc.insert_pdf(doc, from_page=i, to_page=i)
                    new_doc.save(out_p, garbage=3, deflate=True)
                finally:
                    new_doc.close()
                outputs.append(out_p)
            msg = _t(lang, f"PDF toplam {total} ayrı sayfaya bölündü.", f"Split PDF into {total} individual pages.")
        else:
            idxs = parse_page_ranges(pages_spec, total, lang)
            out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'secili_sayfalar', 'extracted')}", "pdf")
            new_doc = fitz.open()
            try:
                for idx in idxs:
                    new_doc.insert_pdf(doc, from_page=idx, to_page=idx)
                new_doc.save(out_p, garbage=3, deflate=True)
            finally:
                new_doc.close()
            outputs.append(out_p)
            msg = _t(lang, f"{len(idxs)} sayfa yeni PDF olarak çıkarıldı.", f"Extracted {len(idxs)} pages into a new PDF.")

    return {
        "message": msg,
        "output_files": outputs,
        "stats": {"before_size": total_size([src_path]), "after_size": total_size(outputs)},
    }


def pdf_organize(files, options, out_dir, lang="tr"):
    """Delete specific pages, keep/reorder pages, or reverse page order."""
    if not files:
        raise ValueError(_t(lang, "Bir PDF dosyası seçin.", "Please select a PDF file."))
    _check_files_exist(files[:1], lang)
    fitz = _fitz()
    src_path = files[0]
    action = options.get("action", "delete")
    pages_spec = (options.get("pages") or "").strip()
    stem = Path(src_path).stem

    with fitz.open(src_path) as doc:
        _ensure_pdf_unlocked(doc, src_path, lang)
        total = len(doc)
        if action == "reverse":
            keep_idxs = list(range(total - 1, -1, -1))
            suffix = _t(lang, "ters", "reversed")
            msg = _t(lang, f"{total} sayfanın sırası ters çevrildi.", f"Reversed order of {total} pages.")
        elif action == "reorder":
            if not pages_spec:
                raise ValueError(_t(lang, "Yeni sayfa sırasını girin (örn: 3, 1-2, 4).", "Enter the new page order (e.g. 3, 1-2, 4)."))
            keep_idxs = parse_page_ranges(pages_spec, total, lang)
            suffix = _t(lang, "sirali", "reordered")
            msg = _t(lang, f"PDF {len(keep_idxs)} sayfa ile yeniden sıralandı.", f"Reordered PDF with {len(keep_idxs)} pages.")
        else:  # delete
            if not pages_spec:
                raise ValueError(_t(lang, "Silinecek sayfaları girin (örn: 2, 4-5).", "Enter pages to remove (e.g. 2, 4-5)."))
            to_delete = set(parse_page_ranges(pages_spec, total, lang))
            keep_idxs = [i for i in range(total) if i not in to_delete]
            if not keep_idxs:
                raise ValueError(_t(lang, "PDF'deki tüm sayfalar silinemez.", "Cannot remove every page from the PDF."))
            suffix = _t(lang, "duzenli", "edited")
            msg = _t(
                lang,
                f"{len(to_delete)} sayfa silindi ({len(keep_idxs)} sayfa kaldı).",
                f"Removed {len(to_delete)} pages ({len(keep_idxs)} remaining).",
            )

        out_p = unique_out(out_dir, f"{stem}_{suffix}", "pdf")
        new_doc = fitz.open()
        try:
            for idx in keep_idxs:
                new_doc.insert_pdf(doc, from_page=idx, to_page=idx)
            new_doc.save(out_p, garbage=3, deflate=True)
        finally:
            new_doc.close()

    return {
        "message": msg,
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def pdf_compress(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Sıkıştırmak için en az 1 PDF seçin.", "Select at least 1 PDF to compress."))
    _check_files_exist(files, lang)
    fitz = _fitz()
    Image = _pil()[0]
    level = options.get("level", "medium")
    outputs = []

    img_cfg = {
        "low": None,
        "medium": (1400, 72),
        "high": (1000, 50),
    }.get(level, (1400, 72))

    for src_path in files:
        stem = Path(src_path).stem
        out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'sikistirilmis', 'compressed')}", "pdf")
        with fitz.open(src_path) as doc:
            _ensure_pdf_unlocked(doc, src_path, lang)
            if img_cfg is not None:
                max_dim, quality = img_cfg
                seen_xrefs = set()
                for page in doc:
                    for info in page.get_images(full=True):
                        xref = info[0]
                        smask = info[1]
                        if xref in seen_xrefs or smask != 0:
                            # Skip already processed or alpha-masked images (preserves stamps/signatures)
                            continue
                        seen_xrefs.add(xref)
                        try:
                            base = doc.extract_image(xref)
                            img_bytes = base.get("image")
                            if not img_bytes or len(img_bytes) < 25_000:
                                continue
                            with Image.open(io.BytesIO(img_bytes)) as im:
                                im = _normalize_image_rgb(im)
                                if max(im.size) > max_dim:
                                    im.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
                                buf = io.BytesIO()
                                im.save(buf, format="JPEG", quality=quality, optimize=True)
                                new_bytes = buf.getvalue()
                                if len(new_bytes) < len(img_bytes):
                                    page.replace_image(xref, stream=new_bytes)
                        except Exception:
                            continue
            doc.save(out_p, garbage=4, deflate=True, clean=True)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} PDF sıkıştırıldı.", f"Compressed {len(outputs)} PDF file(s)."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def pdf_security(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir PDF dosyası seçin.", "Please select a PDF file."))
    _check_files_exist(files[:1], lang)
    fitz = _fitz()
    action = options.get("action", "encrypt")
    password = options.get("password", "")
    if not password:
        raise ValueError(_t(lang, "Lütfen bir parola girin.", "Please enter a password."))

    src_path = files[0]
    stem = Path(src_path).stem

    if action == "encrypt":
        out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'sifreli', 'protected')}", "pdf")
        with fitz.open(src_path) as doc:
            if doc.needs_pass:
                raise ValueError(_t(lang, "Bu PDF zaten parola ile şifrelenmiş.", "This PDF is already password-protected."))
            perm = (
                fitz.PDF_PERM_ACCESSIBILITY
                | fitz.PDF_PERM_PRINT
                | fitz.PDF_PERM_COPY
            )
            doc.save(
                out_p,
                encryption=fitz.PDF_ENCRYPT_AES_256,
                user_pw=password,
                owner_pw=password,
                permissions=perm,
                garbage=3,
                deflate=True,
            )
        msg = _t(lang, "PDF AES-256 ile şifrelendi.", "PDF encrypted with AES-256.")
    else:
        out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'sifresiz', 'unlocked')}", "pdf")
        with fitz.open(src_path) as doc:
            if doc.is_encrypted:
                if doc.needs_pass and not doc.authenticate(password):
                    raise ValueError(_t(lang, "Girilen PDF parolası hatalı.", "Incorrect PDF password."))
            doc.save(out_p, encryption=fitz.PDF_ENCRYPT_NONE, garbage=3, deflate=True)
        msg = _t(lang, "PDF şifresi başarıyla kaldırıldı.", "PDF password removed successfully.")

    return {
        "message": msg,
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def pdf_rotate(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 PDF seçin.", "Select at least 1 PDF file."))
    _check_files_exist(files, lang)
    fitz = _fitz()
    angle = opt_int(options, "angle", 90)
    if angle not in (90, 180, 270):
        angle = 90
    pages_spec = options.get("pages", "")
    outputs = []

    for src_path in files:
        stem = Path(src_path).stem
        out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'dondurulmus', 'rotated')}", "pdf")
        with fitz.open(src_path) as doc:
            _ensure_pdf_unlocked(doc, src_path, lang)
            idxs = parse_page_ranges(pages_spec, len(doc), lang)
            for idx in idxs:
                page = doc[idx]
                page.set_rotation((page.rotation + angle) % 360)
            doc.save(out_p, garbage=3, deflate=True)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} PDF {angle}° döndürüldü.", f"Rotated {len(outputs)} PDF file(s) by {angle}°."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def pdf_from_images(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "PDF oluşturmak için en az 1 görsel seçin.", "Select at least 1 image to build a PDF."))
    _check_files_exist(files, lang)
    fitz = _fitz()
    Image, ImageOps = _pil()[:2]
    page_size = options.get("page_size", "fit")
    name = (options.get("output_name") or "").strip() or _t(lang, "gorsellerden_pdf", "images_to_pdf")
    out_p = unique_out(out_dir, name, "pdf")

    doc = fitz.open()
    try:
        for img_path in files:
            with Image.open(img_path) as im:
                im = ImageOps.exif_transpose(im)
                im = _normalize_image_rgb(im)
                w, h = im.size
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=92, optimize=True)
                img_bytes = buf.getvalue()

            if page_size in ("a4", "a4_auto"):
                if page_size == "a4_auto" and w > h:
                    pw, ph = 842.0, 595.0
                else:
                    pw, ph = 595.0, 842.0
                margin = 24.0
                page = doc.new_page(width=pw, height=ph)
                avail_w, avail_h = pw - 2 * margin, ph - 2 * margin
                scale = min(avail_w / w, avail_h / h)
                dw, dh = w * scale, h * scale
                x0 = (pw - dw) / 2
                y0 = (ph - dh) / 2
                page.insert_image(fitz.Rect(x0, y0, x0 + dw, y0 + dh), stream=img_bytes)
            else:
                page = doc.new_page(width=w, height=h)
                page.insert_image(fitz.Rect(0, 0, w, h), stream=img_bytes)

        doc.save(out_p, garbage=3, deflate=True)
    finally:
        doc.close()

    return {
        "message": _t(lang, f"{len(files)} görsel tek PDF haline getirildi.", f"Combined {len(files)} image(s) into a single PDF."),
        "output_files": [out_p],
        "stats": {"before_size": total_size(files), "after_size": total_size([out_p])},
    }


def pdf_to_images(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir PDF dosyası seçin.", "Please select a PDF file."))
    _check_files_exist(files[:1], lang)
    fitz = _fitz()
    src_path = files[0]
    fmt = (options.get("fmt") or "png").lower()
    if fmt not in ("png", "jpg", "webp"):
        fmt = "png"
    dpi = opt_int(options, "dpi", 200, 72, 400)
    pages_spec = options.get("pages", "")
    stem = Path(src_path).stem
    sub_dir = ensure_dir(os.path.join(out_dir, f"{stem}_{_t(lang, 'gorseller', 'images')}"))
    outputs = []

    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    with fitz.open(src_path) as doc:
        _ensure_pdf_unlocked(doc, src_path, lang)
        idxs = parse_page_ranges(pages_spec, len(doc), lang)
        for idx in idxs:
            page = doc[idx]
            pix = page.get_pixmap(matrix=mat, alpha=False)
            out_p = unique_out(sub_dir, f"{stem}_{_t(lang, 'sayfa', 'page')}_{idx+1}", fmt)
            if fmt == "jpg":
                pix.pil_save(out_p, format="JPEG", quality=92)
            elif fmt == "webp":
                pix.pil_save(out_p, format="WEBP", quality=92)
            else:
                pix.save(out_p)
            outputs.append(out_p)

    return {
        "message": _t(
            lang,
            f"PDF'in {len(outputs)} sayfası {fmt.upper()} olarak dışa aktarıldı.",
            f"Exported {len(outputs)} PDF page(s) as {fmt.upper()}.",
        ),
        "output_files": outputs,
        "stats": {"before_size": total_size([src_path]), "after_size": total_size(outputs)},
    }


def pdf_extract_text(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir PDF dosyası seçin.", "Please select a PDF file."))
    _check_files_exist(files[:1], lang)
    fitz = _fitz()
    src_path = files[0]
    save_txt = opt_bool(options, "save_txt", True)
    chunks = []
    page_lbl = _t(lang, "Sayfa", "Page")
    with fitz.open(src_path) as doc:
        _ensure_pdf_unlocked(doc, src_path, lang)
        for i, page in enumerate(doc):
            t = page.get_text("text").strip()
            if t:
                chunks.append(f"--- {page_lbl} {i+1} ---\n{t}")
    full_text = "\n\n".join(chunks).strip()
    outputs = []
    if save_txt:
        out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'metin', 'text')}", "txt")
        with open(out_p, "w", encoding="utf-8") as f:
            f.write(full_text)
        outputs.append(out_p)

    empty_hint = _t(
        lang,
        "(Bu PDF'de seçilebilir metin bulunamadı; taranmış görsel olabilir.)",
        "(No selectable text found in this PDF; it may be a scanned image.)",
    )
    return {
        "message": _t(lang, "PDF metni başarıyla çıkarıldı.", "PDF text extracted successfully."),
        "output_files": outputs,
        "data": {"text": full_text or empty_hint},
    }


def pdf_watermark(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 PDF seçin.", "Select at least 1 PDF file."))
    _check_files_exist(files, lang)
    fitz = _fitz()
    text = (options.get("text") or "").strip()
    if not text:
        raise ValueError(_t(lang, "Filigran metni boş olamaz.", "Watermark text cannot be empty."))
    opacity = opt_float(options, "opacity", 0.25, 0.05, 0.85)
    font_size = opt_int(options, "font_size", 36, 10, 120)
    angle = opt_float(options, "angle", 45.0, -180.0, 180.0)

    font_path = pick_system_font()
    font = fitz.Font(fontfile=font_path) if font_path else fitz.Font("helv")
    outputs = []

    for src_path in files:
        stem = Path(src_path).stem
        out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'filigranli', 'watermarked')}", "pdf")
        with fitz.open(src_path) as doc:
            _ensure_pdf_unlocked(doc, src_path, lang)
            for page in doc:
                page.wrap_contents()
                pw, ph = page.rect.width, page.rect.height
                cx, cy = pw / 2.0, ph / 2.0
                max_span = math.hypot(pw, ph) * 0.82 if abs(angle) % 180 != 0 else pw * 0.88
                cur_size = float(font_size)
                tw = font.text_length(text, fontsize=cur_size)
                if tw > max_span and tw > 0:
                    cur_size = max(10.0, cur_size * (max_span / tw))
                    tw = font.text_length(text, fontsize=cur_size)
                writer = fitz.TextWriter(page.rect, opacity=opacity, color=(0.45, 0.45, 0.45))
                writer.append(
                    fitz.Point(cx - tw / 2.0, cy + cur_size / 3.0),
                    text,
                    font=font,
                    fontsize=cur_size,
                )
                writer.write_text(page, morph=(fitz.Point(cx, cy), fitz.Matrix(-angle)))
            doc.save(out_p, garbage=3, deflate=True)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} PDF'e filigran eklendi.", f"Added watermark to {len(outputs)} PDF file(s)."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


# ==========================================
# VIDEO ENGINE (FFmpeg)
# ==========================================

def video_trim(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir video dosyası seçin.", "Please select a video file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    start = parse_timestamp(options.get("start", ""), lang)
    end = parse_timestamp(options.get("end", ""), lang)
    mode = options.get("mode", "lossless")
    if not start and not end:
        raise ValueError(_t(lang, "En az bir başlangıç veya bitiş zamanı girin.", "Enter at least a start or end timestamp."))

    start_sec = timestamp_to_seconds(start) if start else 0.0
    end_sec = timestamp_to_seconds(end) if end else None
    if end_sec is not None and end_sec <= start_sec:
        raise ValueError(_t(lang, "Bitiş zamanı başlangıç zamanından büyük olmalıdır.", "End time must be greater than start time."))

    ext = Path(src_path).suffix.lstrip(".").lower() or "mp4"
    out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'kirpilmis', 'trimmed')}", ext)

    args = []
    if start:
        args += ["-ss", start]
    args += ["-i", src_path]
    if end_sec is not None:
        dur = end_sec - start_sec
        args += ["-t", f"{dur:.3f}"]

    if mode == "lossless":
        args += ["-c", "copy", "-avoid_negative_ts", "make_zero", out_p]
    else:
        vf = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
        if ext == "webm":
            args += ["-vf", vf, "-c:v", "libvpx-vp9", "-crf", "28", "-b:v", "0", "-c:a", "libopus", out_p]
        else:
            args += [
                "-vf", vf, "-c:v", "libx264", "-crf", "18", "-preset", "fast",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            ]
            if ext in ("mp4", "mov"):
                args += ["-movflags", "+faststart"]
            args.append(out_p)

    run_ffmpeg(args, lang)
    suffix = _t(lang, " (Kayıpsız)", " (Lossless)") if mode == "lossless" else _t(lang, " (Hassas kesim)", " (Frame-accurate)")
    return {
        "message": _t(lang, "Video başarıyla kırpıldı.", "Video trimmed successfully.") + suffix,
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def video_merge(files, options, out_dir, lang="tr"):
    if len(files) < 2:
        raise ValueError(_t(lang, "Birleştirmek için en az 2 video seçin.", "Select at least 2 videos to merge."))
    _check_files_exist(files, lang)
    mode = options.get("mode", "lossless")
    name = (options.get("output_name") or "").strip() or _t(lang, "birlesmis_video", "merged_video")
    ext = Path(files[0]).suffix.lstrip(".").lower() or "mp4"
    out_p = unique_out(out_dir, name, "mp4" if mode == "reencode" else ext)

    if mode == "lossless":
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as tf:
            list_path = tf.name
            for f in files:
                norm = os.path.abspath(f).replace("\\", "/").replace("'", "'\\''")
                tf.write(f"file '{norm}'\n")
        try:
            run_ffmpeg(["-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", out_p], lang)
        finally:
            if os.path.exists(list_path):
                os.remove(list_path)
    else:
        # Compatible merge: normalize every clip's resolution, fps, pixel format, and audio stream
        probes = [probe_media(f) for f in files]
        first = probes[0] if probes else {}
        tw = first.get("width") or 1280
        th = first.get("height") or 720
        tw = max(2, tw - (tw % 2))
        th = max(2, th - (th % 2))
        any_audio = any(p.get("has_audio", True) for p in probes)

        args = []
        for f in files:
            args += ["-i", f]

        filter_parts = []
        concat_inputs = []
        for i, p in enumerate(probes):
            filter_parts.append(
                f"[{i}:v]scale={tw}:{th}:force_original_aspect_ratio=decrease,"
                f"pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p[v{i}]"
            )
            if any_audio:
                if p.get("has_audio", True):
                    filter_parts.append(
                        f"[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]"
                    )
                else:
                    dur = max(0.1, p.get("duration") or 1.0)
                    filter_parts.append(
                        f"anullsrc=r=44100:cl=stereo:d={dur:.3f}[a{i}]"
                    )
                concat_inputs.append(f"[v{i}][a{i}]")
            else:
                concat_inputs.append(f"[v{i}]")

        n = len(files)
        if any_audio:
            filter_parts.append("".join(concat_inputs) + f"concat=n={n}:v=1:a=1[outv][outa]")
            args += [
                "-filter_complex", ";".join(filter_parts),
                "-map", "[outv]", "-map", "[outa]",
                "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out_p,
            ]
        else:
            filter_parts.append("".join(concat_inputs) + f"concat=n={n}:v=1:a=0[outv]")
            args += [
                "-filter_complex", ";".join(filter_parts),
                "-map", "[outv]",
                "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", out_p,
            ]
        run_ffmpeg(args, lang)

    return {
        "message": _t(lang, f"{len(files)} video birleştirildi.", f"Merged {len(files)} videos successfully."),
        "output_files": [out_p],
        "stats": {"before_size": total_size(files), "after_size": total_size([out_p])},
    }


def video_compress(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir video seçin.", "Please select a video file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    preset = options.get("preset", "balanced")
    res = options.get("resolution", "keep")
    crf = {"high": "20", "balanced": "25", "small": "30"}.get(preset, "25")
    out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'sikistirilmis', 'compressed')}", "mp4")

    args = ["-i", src_path, "-map", "0:v:0", "-map", "0:a?"]
    if res in ("1080", "720", "480"):
        args += ["-vf", f"scale=-2:min({res}\\,ih)"]
    else:
        args += ["-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2"]
    args += [
        "-c:v", "libx264", "-crf", crf, "-preset", "medium", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out_p,
    ]
    run_ffmpeg(args, lang)
    return {
        "message": _t(lang, "Video başarıyla sıkıştırıldı.", "Video compressed successfully."),
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def video_to_gif(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir video seçin.", "Please select a video file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    start = parse_timestamp(options.get("start", ""), lang)
    end = parse_timestamp(options.get("end", ""), lang)
    fps = opt_int(options, "fps", 15, 5, 30)
    width = opt_int(options, "width", 480, 120, 1280)
    out_p = unique_out(out_dir, f"{Path(src_path).stem}_gif", "gif")

    start_sec = timestamp_to_seconds(start) if start else 0.0
    end_sec = timestamp_to_seconds(end) if end else None
    if end_sec is not None and end_sec <= start_sec:
        raise ValueError(_t(lang, "Bitiş zamanı başlangıç zamanından büyük olmalıdır.", "End time must be greater than start time."))

    args = []
    if start:
        args += ["-ss", start]
    args += ["-i", src_path]
    if end_sec is not None:
        args += ["-t", f"{(end_sec - start_sec):.3f}"]
    vf = f"fps={fps},scale={width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3"
    args += ["-vf", vf, "-loop", "0", out_p]
    run_ffmpeg(args, lang)
    return {
        "message": _t(lang, "Video yüksek kaliteli GIF'e dönüştürüldü.", "Converted video to high-quality GIF."),
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def video_audio_ops(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir video seçin.", "Please select a video file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    action = options.get("action", "extract_mp3")
    stem = Path(src_path).stem

    if action == "mute":
        ext = Path(src_path).suffix.lstrip(".").lower() or "mp4"
        out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'sessiz', 'muted')}", ext)
        run_ffmpeg(["-i", src_path, "-map", "0:v:0", "-c:v", "copy", "-an", out_p], lang)
        msg = _t(lang, "Videonun sesi kayıpsız olarak kaldırıldı.", "Removed audio from video losslessly.")
    else:
        info = probe_media(src_path)
        if info and not info.get("has_audio", True):
            raise ValueError(_t(lang, "Bu videoda ses kanalı bulunmuyor.", "This video has no audio track."))
        if action == "extract_wav":
            out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'ses', 'audio')}", "wav")
            run_ffmpeg(["-i", src_path, "-vn", "-acodec", "pcm_s16le", out_p], lang)
            msg = _t(lang, "Videodan WAV ses çıkarıldı.", "Extracted WAV audio from video.")
        else:
            out_p = unique_out(out_dir, f"{stem}_{_t(lang, 'ses', 'audio')}", "mp3")
            run_ffmpeg(["-i", src_path, "-vn", "-c:a", "libmp3lame", "-b:a", "192k", out_p], lang)
            msg = _t(lang, "Videodan MP3 ses çıkarıldı.", "Extracted MP3 audio from video.")

    return {
        "message": msg,
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def video_convert(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir video seçin.", "Please select a video file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    fmt = (options.get("fmt") or "mp4").lower()
    if fmt not in ("mp4", "mkv", "mov", "webm"):
        fmt = "mp4"
    out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'donusmus', 'converted')}", fmt)
    vf = "scale=trunc(iw/2)*2:trunc(ih/2)*2"

    if fmt == "webm":
        args = [
            "-i", src_path, "-map", "0:v:0", "-map", "0:a?",
            "-vf", vf, "-c:v", "libvpx-vp9", "-crf", "30", "-b:v", "0",
            "-pix_fmt", "yuv420p", "-c:a", "libopus", out_p,
        ]
    else:
        args = [
            "-i", src_path, "-map", "0:v:0", "-map", "0:a?",
            "-vf", vf, "-c:v", "libx264", "-crf", "20", "-preset", "fast",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        ]
        if fmt in ("mp4", "mov"):
            args += ["-movflags", "+faststart"]
        args.append(out_p)

    run_ffmpeg(args, lang)
    return {
        "message": _t(lang, f"Video {fmt.upper()} formatına dönüştürüldü.", f"Converted video to {fmt.upper()}."),
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def video_speed(files, options, out_dir, lang="tr"):
    """Adjust video playback speed (0.25x-4x) and/or rotate/flip."""
    if not files:
        raise ValueError(_t(lang, "Bir video seçin.", "Please select a video file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    speed = opt_float(options, "speed", 1.0, 0.25, 4.0)
    transform = options.get("transform", "none")

    if abs(speed - 1.0) < 0.001 and transform == "none":
        raise ValueError(_t(lang, "Lütfen bir hız veya döndürme ayarı seçin.", "Please choose a speed or rotation/flip setting."))

    out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'duzenli', 'edited')}", "mp4")
    vfilters = []
    if abs(speed - 1.0) >= 0.001:
        vfilters.append(f"setpts={1.0 / speed:.5f}*PTS")
    if transform == "rot90":
        vfilters.append("transpose=1")
    elif transform == "rot270":
        vfilters.append("transpose=2")
    elif transform == "rot180":
        vfilters.append("transpose=1,transpose=1")
    elif transform == "flip_h":
        vfilters.append("hflip")
    elif transform == "flip_v":
        vfilters.append("vflip")
    vfilters.append("scale=trunc(iw/2)*2:trunc(ih/2)*2")

    info = probe_media(src_path)
    has_audio = info.get("has_audio", True) if info else True

    args = ["-i", src_path, "-map", "0:v:0"]
    if has_audio:
        args += ["-map", "0:a?"]
    args += ["-vf", ",".join(vfilters)]
    if has_audio and abs(speed - 1.0) >= 0.001:
        args += ["-af", _build_atempo_chain(speed)]
    args += [
        "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-pix_fmt", "yuv420p",
    ]
    if has_audio:
        args += ["-c:a", "aac", "-b:a", "192k"]
    else:
        args += ["-an"]
    args += ["-movflags", "+faststart", out_p]

    run_ffmpeg(args, lang)
    return {
        "message": _t(lang, f"Video düzenlendi (Hız: {speed}x).", f"Video updated (Speed: {speed}x)."),
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


# ==========================================
# AUDIO / MP3 ENGINE (FFmpeg)
# ==========================================

def audio_trim(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir ses dosyası seçin.", "Please select an audio file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    start = parse_timestamp(options.get("start", ""), lang)
    end = parse_timestamp(options.get("end", ""), lang)
    mode = options.get("mode", "lossless")
    if not start and not end:
        raise ValueError(_t(lang, "Başlangıç veya bitiş zamanı girin.", "Enter a start or end timestamp."))

    start_sec = timestamp_to_seconds(start) if start else 0.0
    end_sec = timestamp_to_seconds(end) if end else None
    if end_sec is not None and end_sec <= start_sec:
        raise ValueError(_t(lang, "Bitiş zamanı başlangıç zamanından büyük olmalıdır.", "End time must be greater than start time."))

    ext = Path(src_path).suffix.lstrip(".").lower() or "mp3"
    if ext not in ("mp3", "wav", "m4a", "ogg", "flac", "aac"):
        ext = "mp3"
    out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'kirpilmis', 'trimmed')}", ext)

    args = []
    if start:
        args += ["-ss", start]
    args += ["-i", src_path, "-vn"]
    if end_sec is not None:
        args += ["-t", f"{(end_sec - start_sec):.3f}"]
    if mode == "lossless":
        args += ["-c:a", "copy", out_p]
    else:
        args += _audio_codec_args(ext, "192k") + [out_p]
    run_ffmpeg(args, lang)

    return {
        "message": _t(lang, "Ses dosyası kırpıldı.", "Audio file trimmed successfully."),
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def audio_merge(files, options, out_dir, lang="tr"):
    if len(files) < 2:
        raise ValueError(_t(lang, "Birleştirmek için en az 2 ses dosyası seçin.", "Select at least 2 audio files to merge."))
    _check_files_exist(files, lang)
    fmt = (options.get("fmt") or "mp3").lower()
    if fmt not in ("mp3", "wav", "m4a", "flac", "ogg"):
        fmt = "mp3"
    name = (options.get("output_name") or "").strip() or _t(lang, "birlesmis_ses", "merged_audio")
    out_p = unique_out(out_dir, name, fmt)

    args = []
    for f in files:
        args += ["-i", f]
    n = len(files)
    # Resample & normalize channels so mismatched mono/stereo or sample rates never fail
    prep = [f"[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]" for i in range(n)]
    concat = "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[outa]"
    args += ["-filter_complex", ";".join(prep + [concat]), "-map", "[outa]"]
    args += _audio_codec_args(fmt, "192k")
    args.append(out_p)
    run_ffmpeg(args, lang)

    return {
        "message": _t(lang, f"{len(files)} ses dosyası birleştirildi.", f"Merged {len(files)} audio files."),
        "output_files": [out_p],
        "stats": {"before_size": total_size(files), "after_size": total_size([out_p])},
    }


def audio_convert(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 ses dosyası seçin.", "Select at least 1 audio file."))
    _check_files_exist(files, lang)
    fmt = (options.get("fmt") or "mp3").lower()
    if fmt not in ("mp3", "wav", "flac", "ogg", "m4a"):
        fmt = "mp3"
    bitrate = options.get("bitrate", "192k")
    if bitrate not in ("128k", "192k", "256k", "320k"):
        bitrate = "192k"
    outputs = []

    codec_args = _audio_codec_args(fmt, bitrate)
    for src_path in files:
        out_p = unique_out(out_dir, Path(src_path).stem, fmt)
        run_ffmpeg(["-i", src_path, "-vn"] + codec_args + [out_p], lang)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} ses dosyası {fmt.upper()} formatına çevrildi.", f"Converted {len(outputs)} audio file(s) to {fmt.upper()}."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def audio_adjust(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Bir ses dosyası seçin.", "Please select an audio file."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    vol_db = opt_float(options, "volume_db", 0.0, -30.0, 30.0)
    speed = opt_float(options, "speed", 1.0, 0.25, 4.0)

    ext = Path(src_path).suffix.lstrip(".").lower()
    out_ext = ext if ext in ("mp3", "wav", "m4a", "ogg", "flac") else "mp3"
    out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'duzenlenmis', 'adjusted')}", out_ext)

    af = f"volume={vol_db}dB,{_build_atempo_chain(speed)}"
    args = ["-i", src_path, "-vn", "-af", af] + _audio_codec_args(out_ext, "192k") + [out_p]
    run_ffmpeg(args, lang)

    return {
        "message": _t(
            lang,
            f"Ses ayarlandı (Ses: {vol_db:+.1f} dB, Hız: {speed}x).",
            f"Audio adjusted (Volume: {vol_db:+.1f} dB, Speed: {speed}x).",
        ),
        "output_files": [out_p],
        "stats": {"before_size": total_size([src_path]), "after_size": total_size([out_p])},
    }


def audio_normalize(files, options, out_dir, lang="tr"):
    """EBU R128 loudness normalization + optional leading/trailing silence removal."""
    if not files:
        raise ValueError(_t(lang, "En az 1 ses dosyası seçin.", "Select at least 1 audio file."))
    _check_files_exist(files, lang)
    target_lufs = opt_float(options, "target_lufs", -16.0, -24.0, -9.0)
    trim_silence = opt_bool(options, "trim_silence", False)
    outputs = []

    for src_path in files:
        ext = Path(src_path).suffix.lstrip(".").lower()
        out_ext = ext if ext in ("mp3", "wav", "m4a", "ogg", "flac") else "mp3"
        out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'normal', 'normalized')}", out_ext)
        filters = [f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11"]
        if trim_silence:
            filters.append("silenceremove=start_periods=1:start_silence=0.25:start_threshold=-45dB:detection=peak")
            filters.append("areverse,silenceremove=start_periods=1:start_silence=0.25:start_threshold=-45dB:detection=peak,areverse")
        args = ["-i", src_path, "-vn", "-af", ",".join(filters)] + _audio_codec_args(out_ext, "192k") + [out_p]
        run_ffmpeg(args, lang)
        outputs.append(out_p)

    return {
        "message": _t(
            lang,
            f"{len(outputs)} ses dosyası {target_lufs:.0f} LUFS seviyesine dengelendi.",
            f"Normalized {len(outputs)} audio file(s) to {target_lufs:.0f} LUFS.",
        ),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


# ==========================================
# IMAGE ENGINE (Pillow - Native C Speed)
# ==========================================

def img_convert(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 görsel seçin.", "Select at least 1 image."))
    _check_files_exist(files, lang)
    Image, ImageOps = _pil()[:2]
    fmt = (options.get("fmt") or "webp").lower()
    quality = opt_int(options, "quality", 90, 20, 100)
    outputs = []

    pil_fmt = {
        "jpg": "JPEG",
        "jpeg": "JPEG",
        "png": "PNG",
        "webp": "WEBP",
        "bmp": "BMP",
        "ico": "ICO",
    }.get(fmt, "PNG")
    save_ext = "jpg" if pil_fmt == "JPEG" else pil_fmt.lower()

    for src_path in files:
        out_p = unique_out(out_dir, Path(src_path).stem, save_ext)
        with Image.open(src_path) as im:
            im = ImageOps.exif_transpose(im)
            if pil_fmt == "JPEG":
                im = _normalize_image_rgb(im)
                im.save(out_p, format="JPEG", quality=quality, optimize=True)
            elif pil_fmt == "BMP":
                im = _normalize_image_rgb(im)
                im.save(out_p, format="BMP")
            elif pil_fmt == "ICO":
                im = _normalize_image_rgba(im)
                # Pad into a clean square canvas so non-square logos don't stretch
                side = max(im.width, im.height, 256)
                canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
                canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
                canvas.save(out_p, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
            elif pil_fmt == "WEBP":
                im = _normalize_image_rgba(im) if im.mode in ("RGBA", "LA", "P") else _normalize_image_rgb(im)
                im.save(out_p, format="WEBP", quality=quality, method=6)
            else:
                im = _normalize_image_rgba(im) if im.mode in ("RGBA", "LA", "PA", "P") else _normalize_image_rgb(im)
                im.save(out_p, format="PNG", optimize=True)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} görsel {save_ext.upper()} formatına dönüştürüldü.", f"Converted {len(outputs)} image(s) to {save_ext.upper()}."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def img_compress(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 görsel seçin.", "Select at least 1 image."))
    _check_files_exist(files, lang)
    Image, ImageOps = _pil()[:2]
    quality = opt_int(options, "quality", 75, 15, 98)
    max_width = opt_int(options, "max_width", 0, 0, 12000)
    out_format = (options.get("out_format") or "keep").lower()
    outputs = []

    for src_path in files:
        ext = Path(src_path).suffix.lstrip(".").lower()
        if out_format == "webp":
            save_ext = "webp"
        elif out_format == "jpg":
            save_ext = "jpg"
        else:
            save_ext = "png" if ext == "png" else ("webp" if ext == "webp" else "jpg")

        out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'sikistirilmis', 'compressed')}", save_ext)
        with Image.open(src_path) as im:
            im = ImageOps.exif_transpose(im)
            if max_width > 0 and im.width > max_width:
                ratio = max_width / float(im.width)
                new_h = max(1, int(im.height * ratio))
                im = im.resize((max_width, new_h), Image.Resampling.LANCZOS)

            if save_ext == "jpg":
                im = _normalize_image_rgb(im)
                im.save(out_p, format="JPEG", quality=quality, optimize=True)
            elif save_ext == "webp":
                im = _normalize_image_rgba(im) if im.mode in ("RGBA", "LA", "P") else _normalize_image_rgb(im)
                im.save(out_p, format="WEBP", quality=quality, method=6)
            else:
                # Preserve PNG transparency while optimizing file size
                has_alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
                im_work = _normalize_image_rgba(im) if has_alpha else _normalize_image_rgb(im)
                if quality <= 80:
                    # Adaptive palette quantization dramatically reduces PNG size while preserving alpha
                    colors = max(32, min(256, int(quality * 3)))
                    im_q = im_work.quantize(colors=colors, method=Image.Quantize.FASTOCTREE if has_alpha else Image.Quantize.MEDIANCUT)
                    im_q.save(out_p, format="PNG", optimize=True, compress_level=9)
                else:
                    im_work.save(out_p, format="PNG", optimize=True, compress_level=9)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} görsel optimize edildi.", f"Optimized {len(outputs)} image(s)."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def img_strip_exif(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 görsel seçin.", "Select at least 1 image."))
    _check_files_exist(files, lang)
    Image, ImageOps, _, _, _, _, ExifTags = _pil()
    outputs = []
    report = []

    for src_path in files:
        ext = Path(src_path).suffix.lstrip(".").lower()
        out_ext = ext if ext in ("jpg", "jpeg", "png", "webp") else "png"
        out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'temiz', 'clean')}", out_ext)

        found_tags = []
        with Image.open(src_path) as im:
            exif = im.getexif()
            if exif:
                for tag_id, val in exif.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    found_tags.append(f"{tag_name}: {str(val)[:60]}")
                # Also inspect GPS and Exif sub-IFDs
                for ifd_enum, prefix in ((ExifTags.IFD.GPSInfo, "GPS"), (ExifTags.IFD.Exif, "EXIF")):
                    try:
                        sub = exif.get_ifd(ifd_enum)
                        if sub:
                            tag_map = ExifTags.GPSTAGS if prefix == "GPS" else ExifTags.TAGS
                            for k, v in sub.items():
                                found_tags.append(f"{prefix}.{tag_map.get(k, k)}: {str(v)[:50]}")
                    except Exception:
                        pass
            # Also capture PNG text / metadata info keys
            for k, v in (im.info or {}).items():
                if k not in ("transparency", "gamma", "dpi", "icc_profile", "jfif", "jfif_version", "jfif_unit", "jfif_density"):
                    found_tags.append(f"Meta.{k}: {str(v)[:50]}")

            im = ImageOps.exif_transpose(im)
            # Safely convert palette/16-bit modes BEFORE rebuilding clean pixel buffer
            if out_ext in ("jpg", "jpeg"):
                base_im = _normalize_image_rgb(im)
                clean = Image.frombytes("RGB", base_im.size, base_im.tobytes())
                clean.save(out_p, format="JPEG", quality=94, optimize=True)
            else:
                has_alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
                base_im = _normalize_image_rgba(im) if has_alpha else _normalize_image_rgb(im)
                clean = Image.frombytes(base_im.mode, base_im.size, base_im.tobytes())
                if out_ext == "webp":
                    clean.save(out_p, format="WEBP", quality=94, method=6)
                else:
                    clean.save(out_p, format="PNG", optimize=True)

        outputs.append(out_p)
        report.append({
            "file": os.path.basename(src_path),
            "removed_count": len(found_tags),
            "tags": found_tags[:24],
        })

    return {
        "message": _t(
            lang,
            f"{len(outputs)} görselin tüm EXIF / GPS gizli verileri temizlendi.",
            f"Stripped all EXIF / GPS metadata from {len(outputs)} image(s).",
        ),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
        "data": {"exif_report": report},
    }


def img_transform(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 görsel seçin.", "Select at least 1 image."))
    _check_files_exist(files, lang)
    Image, ImageOps = _pil()[:2]
    action = options.get("action", "rot90")
    outputs = []

    for src_path in files:
        ext = Path(src_path).suffix.lstrip(".").lower()
        out_ext = ext if ext in ("jpg", "jpeg", "png", "webp") else "png"
        out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'duzenli', 'transformed')}", out_ext)
        with Image.open(src_path) as im:
            im = ImageOps.exif_transpose(im)
            if action == "rot90":
                im = im.rotate(-90, expand=True)
            elif action == "rot180":
                im = im.rotate(180, expand=True)
            elif action == "rot270":
                im = im.rotate(90, expand=True)
            elif action == "flip_h":
                im = ImageOps.mirror(im)
            elif action == "flip_v":
                im = ImageOps.flip(im)

            if out_ext in ("jpg", "jpeg"):
                im = _normalize_image_rgb(im)
                im.save(out_p, format="JPEG", quality=95, optimize=True)
            elif out_ext == "webp":
                im = _normalize_image_rgba(im) if im.mode in ("RGBA", "LA", "P") else _normalize_image_rgb(im)
                im.save(out_p, format="WEBP", quality=95, method=6)
            else:
                im = _normalize_image_rgba(im) if im.mode in ("RGBA", "LA", "P") else _normalize_image_rgb(im)
                im.save(out_p, format="PNG", optimize=True)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} görsel dönüştürüldü.", f"Transformed {len(outputs)} image(s)."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def img_watermark(files, options, out_dir, lang="tr"):
    """Add text watermark and/or quick filters (grayscale, auto-contrast, sharpen) to images."""
    if not files:
        raise ValueError(_t(lang, "En az 1 görsel seçin.", "Select at least 1 image."))
    _check_files_exist(files, lang)
    Image, ImageOps, ImageDraw, ImageFont, ImageEnhance, ImageFilter = _pil()[:6]

    text = (options.get("text") or "").strip()
    position = options.get("position", "diagonal")
    opacity = opt_float(options, "opacity", 0.35, 0.08, 0.95)
    color_choice = options.get("color", "white")
    effect = options.get("effect", "none")

    if not text and effect == "none":
        raise ValueError(_t(lang, "Bir filigran metni girin veya görsel efekti seçin.", "Enter watermark text or select an image filter."))

    rgb_map = {
        "white": (255, 255, 255),
        "black": (15, 23, 42),
        "red": (239, 68, 68),
    }
    base_rgb = rgb_map.get(color_choice, (255, 255, 255))
    font_path = pick_system_font()
    outputs = []

    for src_path in files:
        ext = Path(src_path).suffix.lstrip(".").lower()
        out_ext = ext if ext in ("jpg", "jpeg", "png", "webp") else "png"
        out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'filigranli', 'watermarked')}", out_ext)

        with Image.open(src_path) as im:
            im = ImageOps.exif_transpose(im)
            has_alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
            work = _normalize_image_rgba(im)

            if effect == "grayscale":
                alpha = work.split()[-1]
                work = ImageOps.grayscale(work.convert("RGB")).convert("RGBA")
                work.putalpha(alpha)
            elif effect == "autocontrast":
                alpha = work.split()[-1]
                work = ImageOps.autocontrast(work.convert("RGB"), cutoff=1).convert("RGBA")
                work.putalpha(alpha)
            elif effect == "sharpen":
                work = work.filter(ImageFilter.UnsharpMask(radius=1.5, percent=135, threshold=2))

            if text:
                w, h = work.size
                font_px = max(18, int(min(w, h) * (0.065 if position in ("diagonal", "center") else 0.045)))
                try:
                    font = ImageFont.truetype(font_path, font_px) if font_path else ImageFont.load_default()
                except Exception:
                    font = ImageFont.load_default()

                overlay = Image.new("RGBA", work.size, (0, 0, 0, 0))
                draw = ImageDraw.Draw(overlay)
                bbox = draw.textbbox((0, 0), text, font=font)
                tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                # Shrink if wider than image
                if tw > w * 0.86 and font_path and tw > 0:
                    font_px = max(14, int(font_px * (w * 0.86 / tw)))
                    font = ImageFont.truetype(font_path, font_px)
                    bbox = draw.textbbox((0, 0), text, font=font)
                    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

                alpha_val = int(round(opacity * 255))
                fill = (*base_rgb, alpha_val)
                shadow = (0, 0, 0, int(alpha_val * 0.45)) if color_choice == "white" else (255, 255, 255, int(alpha_val * 0.35))

                if position == "diagonal":
                    diag_layer = Image.new("RGBA", (int(math.hypot(w, h)) + 40, int(math.hypot(w, h)) + 40), (0, 0, 0, 0))
                    dd = ImageDraw.Draw(diag_layer)
                    cx, cy = diag_layer.width // 2, diag_layer.height // 2
                    dd.text((cx - tw // 2 + 2, cy - th // 2 + 2), text, font=font, fill=shadow)
                    dd.text((cx - tw // 2, cy - th // 2), text, font=font, fill=fill)
                    rot = diag_layer.rotate(32, resample=Image.Resampling.BICUBIC)
                    rx = (rot.width - w) // 2
                    ry = (rot.height - h) // 2
                    overlay = rot.crop((rx, ry, rx + w, ry + h))
                else:
                    pad = max(16, int(min(w, h) * 0.035))
                    if position == "center":
                        tx, ty = (w - tw) // 2, (h - th) // 2
                    elif position == "bottom_left":
                        tx, ty = pad, h - th - pad
                    elif position == "top_right":
                        tx, ty = w - tw - pad, pad
                    elif position == "top_left":
                        tx, ty = pad, pad
                    else:  # bottom_right
                        tx, ty = w - tw - pad, h - th - pad
                    draw.text((tx + 2, ty + 2), text, font=font, fill=shadow)
                    draw.text((tx, ty), text, font=font, fill=fill)

                work = Image.alpha_composite(work, overlay)

            if out_ext in ("jpg", "jpeg"):
                _normalize_image_rgb(work).save(out_p, format="JPEG", quality=93, optimize=True)
            elif out_ext == "webp":
                (work if has_alpha else _normalize_image_rgb(work)).save(out_p, format="WEBP", quality=93, method=6)
            else:
                (work if has_alpha else _normalize_image_rgb(work)).save(out_p, format="PNG", optimize=True)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} görsel işlendi.", f"Processed {len(outputs)} image(s)."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def img_crop(files, options, out_dir, lang="tr"):
    """Crop images to preset aspect ratios (1:1, 16:9, 4:3, 9:16, 3:2) or custom percentage margins."""
    if not files:
        raise ValueError(_t(lang, "En az 1 görsel seçin.", "Select at least 1 image."))
    _check_files_exist(files, lang)
    Image, ImageOps = _pil()[:2]

    ratio_mode = options.get("ratio", "1:1")
    anchor = options.get("anchor", "center")
    left_pct = opt_float(options, "left_pct", 0.0, 0.0, 90.0)
    top_pct = opt_float(options, "top_pct", 0.0, 0.0, 90.0)
    right_pct = opt_float(options, "right_pct", 0.0, 0.0, 90.0)
    bottom_pct = opt_float(options, "bottom_pct", 0.0, 0.0, 90.0)

    ratio_map = {
        "1:1": 1.0,
        "16:9": 16.0 / 9.0,
        "4:3": 4.0 / 3.0,
        "3:2": 3.0 / 2.0,
        "9:16": 9.0 / 16.0,
        "4:5": 4.0 / 5.0,
    }
    outputs = []

    for src_path in files:
        ext = Path(src_path).suffix.lstrip(".").lower()
        out_ext = ext if ext in ("jpg", "jpeg", "png", "webp") else "png"
        out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'kirpilmis', 'cropped')}", out_ext)

        with Image.open(src_path) as im:
            im = ImageOps.exif_transpose(im)
            w, h = im.size

            if ratio_mode == "custom":
                if left_pct + right_pct >= 98 or top_pct + bottom_pct >= 98:
                    raise ValueError(_t(lang, "Kırpma payları görselin tamamını kaplayamaz.", "Crop margins cannot exceed the full image size."))
                x0 = int(round(w * left_pct / 100.0))
                y0 = int(round(h * top_pct / 100.0))
                x1 = max(x0 + 1, int(round(w * (1.0 - right_pct / 100.0))))
                y1 = max(y0 + 1, int(round(h * (1.0 - bottom_pct / 100.0))))
            else:
                target = ratio_map.get(ratio_mode, 1.0)
                cur = w / float(h)
                if cur > target:
                    new_w = max(1, int(round(h * target)))
                    new_h = h
                else:
                    new_w = w
                    new_h = max(1, int(round(w / target)))
                if anchor == "top":
                    x0, y0 = (w - new_w) // 2, 0
                elif anchor == "bottom":
                    x0, y0 = (w - new_w) // 2, h - new_h
                elif anchor == "left":
                    x0, y0 = 0, (h - new_h) // 2
                elif anchor == "right":
                    x0, y0 = w - new_w, (h - new_h) // 2
                else:
                    x0, y0 = (w - new_w) // 2, (h - new_h) // 2
                x1, y1 = x0 + new_w, y0 + new_h

            cropped = im.crop((x0, y0, x1, y1))
            if out_ext in ("jpg", "jpeg"):
                _normalize_image_rgb(cropped).save(out_p, format="JPEG", quality=94, optimize=True)
            elif out_ext == "webp":
                has_alpha = cropped.mode in ("RGBA", "LA", "P")
                (_normalize_image_rgba(cropped) if has_alpha else _normalize_image_rgb(cropped)).save(out_p, format="WEBP", quality=94, method=6)
            else:
                has_alpha = cropped.mode in ("RGBA", "LA", "P")
                (_normalize_image_rgba(cropped) if has_alpha else _normalize_image_rgb(cropped)).save(out_p, format="PNG", optimize=True)
        outputs.append(out_p)

    return {
        "message": _t(lang, f"{len(outputs)} görsel kırpıldı.", f"Cropped {len(outputs)} image(s)."),
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


# ==========================================
# PRIVACY & DAILY UTILITIES
# ==========================================

MAGIC_V1 = b"LVLT1"  # Legacy single-shot format (100% backwards-compatible for decrypt)
MAGIC_V2 = b"LVLT2"  # Chunked streaming AES-256-GCM (handles multi-GB files with low RAM)
CHUNK_SIZE = 4 * 1024 * 1024  # 4 MB chunks


def _derive_key(password: str, salt: bytes) -> bytes:
    hashes, PBKDF2HMAC, _ = _crypto()
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480_000,
    )
    return kdf.derive(password.encode("utf-8"))


def _chunk_nonce(base_nonce: bytes, index: int) -> bytes:
    prefix = base_nonce[:8]
    counter = struct.unpack(">I", base_nonce[8:12])[0] ^ (index & 0xFFFFFFFF)
    return prefix + struct.pack(">I", counter)


def file_encrypt(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "En az 1 dosya seçin.", "Select at least 1 file."))
    _check_files_exist(files, lang)
    _, _, AESGCM = _crypto()
    action = options.get("action", "encrypt")
    password = options.get("password", "")
    if not password:
        raise ValueError(_t(lang, "Lütfen bir parola girin.", "Please enter a password."))
    outputs = []

    for src_path in files:
        if action == "encrypt":
            salt = os.urandom(16)
            base_nonce = os.urandom(12)
            key = _derive_key(password, salt)
            aesgcm = AESGCM(key)
            orig_ext = Path(src_path).suffix.encode("utf-8")[:64]
            header = MAGIC_V2 + salt + base_nonce + struct.pack(">H", len(orig_ext)) + orig_ext
            out_p = unique_out(out_dir, Path(src_path).stem, "lmill")
            try:
                with open(src_path, "rb") as fin, open(out_p, "wb") as fout:
                    fout.write(header)
                    idx = 0
                    while True:
                        chunk = fin.read(CHUNK_SIZE)
                        if not chunk:
                            if idx == 0:
                                # Empty file still gets an authenticated 0-byte chunk
                                ct = aesgcm.encrypt(_chunk_nonce(base_nonce, 0), b"", struct.pack(">I", 0))
                                fout.write(struct.pack(">I", len(ct)) + ct)
                            break
                        ct = aesgcm.encrypt(_chunk_nonce(base_nonce, idx), chunk, struct.pack(">I", idx))
                        fout.write(struct.pack(">I", len(ct)) + ct)
                        idx += 1
            except Exception:
                if os.path.exists(out_p):
                    os.remove(out_p)
                raise
            outputs.append(out_p)
        else:
            with open(src_path, "rb") as fin:
                magic = fin.read(5)
                if magic not in (MAGIC_V1, MAGIC_V2):
                    raise ValueError(_t(
                        lang,
                        f"'{os.path.basename(src_path)}' geçerli bir şifreli kasa (.lmill) dosyası değil.",
                        f"'{os.path.basename(src_path)}' is not a valid encrypted vault (.lmill) file.",
                    ))
                salt = fin.read(16)
                base_nonce = fin.read(12)
                ext_len_raw = fin.read(2)
                if len(salt) != 16 or len(base_nonce) != 12 or len(ext_len_raw) != 2:
                    raise ValueError(_t(lang, "Şifreli dosya başlığı bozuk.", "Encrypted file header is corrupted."))
                ext_len = struct.unpack(">H", ext_len_raw)[0]
                if ext_len > 256:
                    raise ValueError(_t(lang, "Şifreli dosya başlığı bozuk.", "Encrypted file header is corrupted."))
                orig_ext = fin.read(ext_len).decode("utf-8", errors="ignore").lstrip(".") or "bin"
                orig_ext = re.sub(r"[^a-zA-Z0-9._-]+", "", orig_ext) or "bin"

                key = _derive_key(password, salt)
                aesgcm = AESGCM(key)
                out_p = unique_out(out_dir, f"{Path(src_path).stem}_{_t(lang, 'cozulmus', 'decrypted')}", orig_ext)

                try:
                    if magic == MAGIC_V1:
                        ct = fin.read()
                        plaintext = aesgcm.decrypt(base_nonce, ct, None)
                        with open(out_p, "wb") as fout:
                            fout.write(plaintext)
                    else:
                        with open(out_p, "wb") as fout:
                            idx = 0
                            while True:
                                len_buf = fin.read(4)
                                if not len_buf:
                                    if idx == 0:
                                        raise ValueError("Empty ciphertext")
                                    break
                                if len(len_buf) != 4:
                                    raise ValueError("Truncated chunk")
                                clen = struct.unpack(">I", len_buf)[0]
                                if clen > CHUNK_SIZE + 64:
                                    raise ValueError("Invalid chunk size")
                                ct = fin.read(clen)
                                if len(ct) != clen:
                                    raise ValueError("Truncated chunk data")
                                pt = aesgcm.decrypt(_chunk_nonce(base_nonce, idx), ct, struct.pack(">I", idx))
                                fout.write(pt)
                                idx += 1
                except Exception:
                    if os.path.exists(out_p):
                        os.remove(out_p)
                    raise ValueError(_t(lang, "Parola hatalı veya dosya bozulmuş!", "Incorrect password or corrupted file!"))
            outputs.append(out_p)

    msg = (
        _t(lang, f"{len(outputs)} dosya AES-256-GCM ile şifrelendi (.lmill).", f"Encrypted {len(outputs)} file(s) with AES-256-GCM (.lmill).")
        if action == "encrypt"
        else _t(lang, f"{len(outputs)} dosyanın şifresi başarıyla çözüldü.", f"Decrypted {len(outputs)} file(s) successfully.")
    )
    return {
        "message": msg,
        "output_files": outputs,
        "stats": {"before_size": total_size(files), "after_size": total_size(outputs)},
    }


def qr_generate(files, options, out_dir, lang="tr"):
    qrcode = _qrcode()
    content = (options.get("content") or "").strip()
    if not content:
        raise ValueError(_t(
            lang,
            "QR kod için bir metin, bağlantı, IBAN veya Wi-Fi bilgisi girin.",
            "Enter text, a URL, IBAN, or Wi-Fi payload to generate a QR code.",
        ))
    box_size = opt_int(options, "box_size", 10, 4, 20)
    save_file = opt_bool(options, "save_file", True)
    fg = options.get("fg_color") or "#0b0d11"
    bg = options.get("bg_color") or "#ffffff"

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=3,
    )
    try:
        qr.add_data(content)
        qr.make(fit=True)
    except Exception:
        raise ValueError(_t(lang, "QR kod içeriği çok uzun (en fazla ~2000 karakter).", "QR content is too long (max ~2000 characters)."))

    img = qr.make_image(fill_color=fg, back_color=bg)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()
    b64 = base64.b64encode(png_bytes).decode("ascii")

    outputs = []
    if save_file:
        out_p = unique_out(out_dir, "qr_code", "png")
        with open(out_p, "wb") as f:
            f.write(png_bytes)
        outputs.append(out_p)

    return {
        "message": _t(lang, "QR kod tamamen çevrimdışı olarak oluşturuldu.", "QR code generated completely offline."),
        "output_files": outputs,
        "data": {"qr_base64": f"data:image/png;base64,{b64}"},
    }


def password_gen(files, options, out_dir, lang="tr"):
    length = opt_int(options, "length", 20, 6, 128)
    use_upper = opt_bool(options, "upper", True)
    use_lower = opt_bool(options, "lower", True)
    use_digits = opt_bool(options, "digits", True)
    use_symbols = opt_bool(options, "symbols", True)
    exclude_ambig = opt_bool(options, "no_ambiguous", False)

    ambig = set("Il1O0o")
    def _clean(s: str) -> str:
        return "".join(c for c in s if c not in ambig) if exclude_ambig else s

    alphabet = ""
    guaranteed = []
    if use_upper:
        pool = _clean(string.ascii_uppercase)
        alphabet += pool
        guaranteed.append(secrets.choice(pool))
    if use_lower:
        pool = _clean(string.ascii_lowercase)
        alphabet += pool
        guaranteed.append(secrets.choice(pool))
    if use_digits:
        pool = _clean(string.digits)
        alphabet += pool
        guaranteed.append(secrets.choice(pool))
    if use_symbols:
        syms = "!@#$%^&*()-_=+[]{}<>?"
        alphabet += syms
        guaranteed.append(secrets.choice(syms))

    if not alphabet:
        raise ValueError(_t(lang, "En az bir karakter grubu seçmelisiniz.", "Select at least one character group."))

    rest = [secrets.choice(alphabet) for _ in range(max(0, length - len(guaranteed)))]
    chars = guaranteed + rest
    secrets.SystemRandom().shuffle(chars)
    pwd = "".join(chars[:length])

    entropy = round(length * math.log2(len(alphabet)), 1)
    return {
        "message": _t(lang, "Kriptografik olarak güvenli parola üretildi.", "Cryptographically secure password generated."),
        "output_files": [],
        "data": {"password": pwd, "entropy": entropy},
    }


def file_hash(files, options, out_dir, lang="tr"):
    if not files:
        raise ValueError(_t(lang, "Hash hesaplamak için bir dosya seçin.", "Select a file to compute checksums."))
    _check_files_exist(files[:1], lang)
    src_path = files[0]
    compare = (options.get("compare_hash") or "").strip().lower()

    h_md5 = hashlib.md5()
    h_sha1 = hashlib.sha1()
    h_sha256 = hashlib.sha256()
    h_sha512 = hashlib.sha512()

    with open(src_path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h_md5.update(chunk)
            h_sha1.update(chunk)
            h_sha256.update(chunk)
            h_sha512.update(chunk)

    hashes_dict = {
        "md5": h_md5.hexdigest(),
        "sha1": h_sha1.hexdigest(),
        "sha256": h_sha256.hexdigest(),
        "sha512": h_sha512.hexdigest(),
    }
    match = None
    if compare:
        match = compare in hashes_dict.values()

    return {
        "message": _t(lang, "Dosya özetleri (Hash) hesaplandı.", "File checksums computed."),
        "output_files": [],
        "data": {
            "filename": os.path.basename(src_path),
            "size": os.path.getsize(src_path),
            "hashes": hashes_dict,
            "match": match,
        },
    }


def archive_tool(files, options, out_dir, lang="tr"):
    """Compress files into a ZIP archive or safely extract a ZIP archive."""
    if not files:
        raise ValueError(_t(lang, "En az 1 dosya seçin.", "Select at least 1 file."))
    _check_files_exist(files, lang)
    action = options.get("action", "zip")

    if action == "unzip":
        src_path = files[0]
        if not zipfile.is_zipfile(src_path):
            raise ValueError(_t(lang, "Seçilen dosya geçerli bir ZIP arşivi değil.", "Selected file is not a valid ZIP archive."))
        stem = Path(src_path).stem
        dest_dir = ensure_dir(os.path.join(out_dir, f"{stem}_{_t(lang, 'arsiv', 'extracted')}"))
        dest_abs = os.path.abspath(dest_dir)
        extracted = []

        with zipfile.ZipFile(src_path, "r") as zf:
            for member in zf.infolist():
                if member.is_dir():
                    continue
                target_path = os.path.abspath(os.path.join(dest_abs, member.filename))
                # Zip-Slip protection
                if os.path.commonpath([dest_abs, target_path]) != dest_abs:
                    continue
                os.makedirs(os.path.dirname(target_path), exist_ok=True)
                with zf.open(member, "r") as src, open(target_path, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted.append(target_path)

        return {
            "message": _t(lang, f"ZIP içinden {len(extracted)} dosya çıkarıldı.", f"Extracted {len(extracted)} file(s) from ZIP."),
            "output_files": extracted or [dest_dir],
            "stats": {"before_size": total_size([src_path]), "after_size": total_size(extracted)},
        }

    # Create ZIP
    name = (options.get("output_name") or "").strip() or _t(lang, "arsiv", "archive")
    level = opt_int(options, "level", 6, 0, 9)
    comp = zipfile.ZIP_STORED if level == 0 else zipfile.ZIP_DEFLATED
    out_p = unique_out(out_dir, name, "zip")

    used_names = {}
    with zipfile.ZipFile(out_p, "w", compression=comp, compresslevel=level if level > 0 else None) as zf:
        for f in files:
            base = os.path.basename(f)
            if base in used_names:
                used_names[base] += 1
                p = Path(base)
                arcname = f"{p.stem}_{used_names[base]}{p.suffix}"
            else:
                used_names[base] = 1
                arcname = base
            zf.write(f, arcname=arcname)

    return {
        "message": _t(lang, f"{len(files)} dosya ZIP olarak sıkıştırıldı.", f"Compressed {len(files)} file(s) into a ZIP archive."),
        "output_files": [out_p],
        "stats": {"before_size": total_size(files), "after_size": total_size([out_p])},
    }


TOOLS = {
    "pdf_merge": pdf_merge,
    "pdf_split": pdf_split,
    "pdf_organize": pdf_organize,
    "pdf_compress": pdf_compress,
    "pdf_security": pdf_security,
    "pdf_rotate": pdf_rotate,
    "pdf_from_images": pdf_from_images,
    "pdf_to_images": pdf_to_images,
    "pdf_extract_text": pdf_extract_text,
    "pdf_watermark": pdf_watermark,
    "video_trim": video_trim,
    "video_merge": video_merge,
    "video_compress": video_compress,
    "video_to_gif": video_to_gif,
    "video_audio_ops": video_audio_ops,
    "video_convert": video_convert,
    "video_speed": video_speed,
    "audio_trim": audio_trim,
    "audio_merge": audio_merge,
    "audio_convert": audio_convert,
    "audio_adjust": audio_adjust,
    "audio_normalize": audio_normalize,
    "img_convert": img_convert,
    "img_compress": img_compress,
    "img_strip_exif": img_strip_exif,
    "img_transform": img_transform,
    "img_watermark": img_watermark,
    "img_crop": img_crop,
    "file_encrypt": file_encrypt,
    "qr_generate": qr_generate,
    "password_gen": password_gen,
    "file_hash": file_hash,
    "archive_tool": archive_tool,
}


def dispatch(tool_id: str, files: list[str], options: dict, out_dir: str, lang: str = "tr") -> dict:
    fn = TOOLS.get(tool_id)
    if not fn:
        raise ValueError(_t(lang, f"Bilinmeyen araç: {tool_id}", f"Unknown tool: {tool_id}"))
    return fn(files, options or {}, out_dir, lang=lang)
