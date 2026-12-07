import numpy as np
import librosa
from scipy.signal import savgol_filter

from config import SR, N_FFT, HOP_LENGTH

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def freq_to_note(freq):
    if freq is None or not np.isfinite(freq) or freq <= 0:
        return "N/A"
    midi = int(round(12 * np.log2(freq / 440.0) + 69))
    return f"{NOTE_NAMES[midi % 12]}{midi // 12 - 1}"


def extract_pitch(y, sr=SR, hop_length=HOP_LENGTH, resolution=0.1):
    f0, voiced_flag, voiced_prob = librosa.pyin(
        y,
        fmin=librosa.note_to_hz("C2"),
        fmax=librosa.note_to_hz("C7"),
        sr=sr,
        frame_length=N_FFT * 2,
        hop_length=hop_length,
        resolution=resolution,
    )
    times = librosa.times_like(f0, sr=sr, hop_length=hop_length)

    f0 = np.asarray(f0, dtype=float)
    voiced_prob = np.asarray(voiced_prob, dtype=float)

    # Keep unvoiced frames as NaN. This is important: filling them with
    # interpolated pitch would create fake notes and distort similarity.
    return times, f0, voiced_prob


def _safe_voiced(f0):
    return f0[np.isfinite(f0) & (f0 > 0)]


def pitch_metrics(times, f0):
    voiced = _safe_voiced(f0)
    if len(voiced) < 5:
        raise ValueError("No se detectó suficiente voz cantada para analizar.")

    low = float(np.min(voiced))
    high = float(np.max(voiced))
    avg = float(np.mean(voiced))
    semitones = float(12 * np.log2(high / low))
    octaves = semitones / 12.0

    return {
        "low_hz": low,
        "high_hz": high,
        "avg_hz": avg,
        "semitones": semitones,
        "octaves": octaves,
        "low_note": freq_to_note(low),
        "high_note": freq_to_note(high),
    }


def spectral_metrics(y, sr=SR):
    centroid = librosa.feature.spectral_centroid(
        y=y, sr=sr, n_fft=N_FFT, hop_length=HOP_LENGTH
    )[0]
    rolloff = librosa.feature.spectral_rolloff(
        y=y, sr=sr, roll_percent=0.85,
        n_fft=N_FFT, hop_length=HOP_LENGTH
    )[0]

    return {
        "centroid_hz": float(np.mean(centroid)),
        "rolloff_hz": float(np.mean(rolloff)),
    }


def mfcc_features(y, sr=SR):
    mfcc = librosa.feature.mfcc(
        y=y, sr=sr, n_mfcc=13,
        n_fft=N_FFT, hop_length=HOP_LENGTH
    )
    return mfcc


def stability_score(f0, hop_length=HOP_LENGTH):
    v = _safe_voiced(f0)
    if len(v) < 5:
        return 0.0
    cents = 1200 * np.log2(v[1:] / v[:-1])
    cents *= HOP_LENGTH / hop_length
    mad = np.median(np.abs(cents - np.median(cents)))
    # Relative, bounded score. It is not a clinical/acoustic truth.
    return float(np.clip(1.0 - mad / 120.0, 0.0, 1.0))


def vibrato_strength(f0, hop_length=HOP_LENGTH):
    valid = np.isfinite(f0) & (f0 > 0)
    x = f0.copy()
    if valid.sum() < 15:
        return 0.0

    idx = np.arange(len(x))
    x[~valid] = np.interp(idx[~valid], idx[valid], x[valid])

    target_window = round(101 * HOP_LENGTH / hop_length)
    if target_window % 2 == 0:
        target_window += 1
    win = min(target_window, len(x) if len(x) % 2 else len(x) - 1)
    if win < 7:
        return 0.0

    trend = savgol_filter(x, win, 3)
    residual = x - trend
    # Expressed as a bounded relative measure, not "vibrato quality".
    strength = np.std(residual) / (np.mean(x) + 1e-9)
    return float(np.clip(strength * 100.0, 0.0, 1.0))


def compare_ranges(m1, m2):
    a, b = m1["semitones"], m2["semitones"]
    return float(np.clip(1 - abs(a - b) / max(a, b, 1e-9), 0, 1))


def compare_timbre(y1, y2, sr=SR):
    """Compares spectral balance relative to the original.

    centroid_ratio > 1 => imitator is spectrally brighter
    centroid_ratio < 1 => imitator is spectrally darker/thicker
    """
    s1 = spectral_metrics(y1, sr)
    s2 = spectral_metrics(y2, sr)

    ratio = s2["centroid_hz"] / max(s1["centroid_hz"], 1e-9)
    similarity = float(np.clip(1 - abs(np.log2(max(ratio, 1e-9))) / 2.0, 0, 1))

    if ratio > 1.03:
        interpretation = "Más brillante que el original"
    elif ratio < 0.97:
        interpretation = "Más grueso / oscuro que el original"
    else:
        interpretation = "Muy cercano al balance espectral del original"

    return {
        "original_centroid": s1["centroid_hz"],
        "imitator_centroid": s2["centroid_hz"],
        "ratio": ratio,
        "similarity": similarity,
        "interpretation": interpretation,
    }


def compare_melody(f0_1, f0_2):
    """Pitch contour similarity using voiced frames only.

    The result is a technical similarity of contours, not a claim that
    two people have the same voice.
    """
    valid = (
            np.isfinite(f0_1) & (f0_1 > 0) &
            np.isfinite(f0_2) & (f0_2 > 0)
    )

    a, b = f0_1[valid], f0_2[valid]
    if len(a) < 10:
        return 0.0

    # Compare pitch in semitones relative to each recording's median.
    a = 12 * np.log2(a / np.median(a))
    b = 12 * np.log2(b / np.median(b))

    corr = np.corrcoef(a, b)[0, 1]
    if not np.isfinite(corr):
        return 0.0
    return float(np.clip((corr + 1) / 2, 0, 1))


def analyze_pair(
    y_o,
    y_i,
    sr=SR,
    *,
    pitch_hop_length=HOP_LENGTH,
    pitch_resolution=0.1,
):
    """Compare two recordings with configurable pitch-analysis resolution."""
    t_o, f0_o, vp_o = extract_pitch(
        y_o, sr, hop_length=pitch_hop_length, resolution=pitch_resolution
    )
    t_i, f0_i, vp_i = extract_pitch(
        y_i, sr, hop_length=pitch_hop_length, resolution=pitch_resolution
    )

    # --- INICIO DE CORRECCIÓN ---
    # Igualar el tamaño de los arrays recortándolos a la longitud mínima
    min_len = min(len(f0_o), len(f0_i))

    t_o = t_o[:min_len]
    f0_o = f0_o[:min_len]
    vp_o = vp_o[:min_len]

    t_i = t_i[:min_len]
    f0_i = f0_i[:min_len]
    vp_i = vp_i[:min_len]
    # --- FIN DE CORRECCIÓN ---

    mo = pitch_metrics(t_o, f0_o)
    mi = pitch_metrics(t_i, f0_i)

    return {
        "original": {
            "times": t_o,
            "f0": f0_o,
            "voiced_prob": vp_o,
            **mo,
            "stability": stability_score(f0_o, pitch_hop_length),
            "vibrato": vibrato_strength(f0_o, pitch_hop_length),
        },
        "imitator": {
            "times": t_i,
            "f0": f0_i,
            "voiced_prob": vp_i,
            **mi,
            "stability": stability_score(f0_i, pitch_hop_length),
            "vibrato": vibrato_strength(f0_i, pitch_hop_length),
        },
        "comparison": {
            "range_similarity": compare_ranges(mo, mi),
            "melody_similarity": compare_melody(f0_o, f0_i),
            "timbre": compare_timbre(y_o, y_i, sr),
            "stability_similarity": min(
                stability_score(f0_o, pitch_hop_length),
                stability_score(f0_i, pitch_hop_length),
            ) / max(
                stability_score(f0_o, pitch_hop_length),
                stability_score(f0_i, pitch_hop_length),
                1e-9,
            ),
        }
    }