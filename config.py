from pathlib import Path
import os
import sys

APP_NAME = "Comparador Vocal PRO"
if getattr(sys, "frozen", False):
    BASE_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ComparadorVocalPRO"
else:
    BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "output"

SR = 16000
MAX_SECONDS = 120
WEB_MAX_SECONDS = 20
N_FFT = 1024
HOP_LENGTH = 256
WEB_PITCH_HOP_LENGTH = 512
WEB_PITCH_RESOLUTION = 0.2

COLORS = {
    "bg": "#090b10",
    "panel": "#11151d",
    "panel2": "#171c26",
    "text": "#f2f4f8",
    "muted": "#8f9aaa",
    "gold": "#d4af37",
    "blue": "#3295ff",
    "red": "#ff4d5f",
    "green": "#37d67a",
    "grid": "#252c38",
}

SUPPORTED_AUDIO_EXTENSIONS = frozenset({".mp3", ".wav", ".flac", ".m4a", ".ogg"})
SUPPORTED_AUDIO = [("Audio", "*.mp3 *.wav *.flac *.m4a *.ogg")]

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
