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
N_FFT = 1024
HOP_LENGTH = 256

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

SUPPORTED_AUDIO = [("Audio", "*.mp3 *.wav *.flac *.m4a *.ogg")]
SUPPORTED_MEDIA = [("Audio/Video", "*.mp3 *.wav *.flac *.m4a *.ogg *.mp4 *.mov *.mkv *.webm")]

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
