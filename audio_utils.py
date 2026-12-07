from pathlib import Path

import librosa
import numpy as np

from config import MAX_SECONDS, SR, SUPPORTED_AUDIO_EXTENSIONS


def load_audio(path: str, max_seconds: int = MAX_SECONDS):
    if Path(path).suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
        raise ValueError("Formato no compatible. Solo se aceptan archivos de audio.")

    y, sr = librosa.load(
        path,
        sr=SR,
        mono=True,
        duration=max_seconds
    )
    y = np.asarray(y, dtype=np.float32)
    if y.size == 0:
        raise ValueError("El archivo no contiene audio utilizable.")
    return y, sr


def normalize_audio(y):
    y = np.asarray(y, dtype=np.float32)
    peak = np.max(np.abs(y)) if y.size else 0
    if peak <= 1e-8:
        return y
    return y / peak


def duration_seconds(y, sr):
    return len(y) / float(sr)
