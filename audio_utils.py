from pathlib import Path
import subprocess
import tempfile
import os
import shutil

import librosa
import numpy as np

from config import SR, MAX_SECONDS


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".webm", ".avi"}


def _ffmpeg_executable():
    configured = os.environ.get("FFMPEG_PATH")
    if configured:
        return configured

    bundled = Path(__file__).resolve().parent / (
        "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    )
    if bundled.is_file():
        return str(bundled)

    return shutil.which("ffmpeg") or "ffmpeg"


def extract_audio_if_needed(path: str):
    """Returns (audio_path, temporary_path_or_none). Videos are converted to WAV with ffmpeg."""
    p = Path(path)

    if p.suffix.lower() not in VIDEO_EXTENSIONS:
        return str(p), None

    fd, temp_path = tempfile.mkstemp(prefix="vocalpro_", suffix=".wav")
    os.close(fd)

    cmd = [
        _ffmpeg_executable(), "-y", "-i", str(p),
        "-vn", "-ac", "1", "-ar", str(SR),
        "-t", str(MAX_SECONDS),
        temp_path
    ]

    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    except Exception as exc:
        try:
            os.remove(temp_path)
        except OSError:
            pass
        raise RuntimeError(
            "No se pudo extraer el audio del video. Instala FFmpeg, configura "
            "FFMPEG_PATH o asegúrate de que 'ffmpeg' esté disponible en PATH."
        ) from exc

    return temp_path, temp_path


def load_audio(path: str):
    audio_path, temporary = extract_audio_if_needed(path)
    try:
        y, sr = librosa.load(
            audio_path,
            sr=SR,
            mono=True,
            duration=MAX_SECONDS
        )
        y = np.asarray(y, dtype=np.float32)
        if y.size == 0:
            raise ValueError("El archivo no contiene audio utilizable.")
        return y, sr
    finally:
        if temporary:
            try:
                os.remove(temporary)
            except OSError:
                pass


def normalize_audio(y):
    y = np.asarray(y, dtype=np.float32)
    peak = np.max(np.abs(y)) if y.size else 0
    if peak <= 1e-8:
        return y
    return y / peak


def duration_seconds(y, sr):
    return len(y) / float(sr)
