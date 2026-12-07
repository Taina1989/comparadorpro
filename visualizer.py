from pathlib import Path
import numpy as np
import librosa
import librosa.display
import matplotlib.pyplot as plt

from config import COLORS, N_FFT, HOP_LENGTH


def save_fig(fig, path):
    fig.savefig(path, dpi=180, facecolor=COLORS["bg"], bbox_inches="tight")
    plt.close(fig)


def plot_spectrogram(y, sr, title, path):
    fig, ax = plt.subplots(figsize=(10, 4))
    D = librosa.amplitude_to_db(
        np.abs(librosa.stft(y, n_fft=N_FFT, hop_length=HOP_LENGTH)),
        ref=np.max
    )
    librosa.display.specshow(
        D, sr=sr, hop_length=HOP_LENGTH,
        x_axis="time", y_axis="hz", ax=ax, cmap="magma"
    )
    ax.set_title(title)
    ax.set_facecolor(COLORS["bg"])
    fig.colorbar(ax.collections[0], ax=ax, format="%+2.0f dB")
    fig.tight_layout()
    save_fig(fig, path)


def plot_pitch_compare(a, b, path):
    fig, ax = plt.subplots(figsize=(10, 4))

    ta, fa = a["times"], a["f0"]
    tb, fb = b["times"], b["f0"]

    ax.plot(ta, fa, color=COLORS["blue"], lw=1.5, label="Original")
    ax.plot(tb, fb, color=COLORS["red"], lw=1.3, alpha=0.9, label="Imitador")
    ax.set_title("Contorno de pitch — Original vs Imitador")
    ax.set_xlabel("Tiempo (s)")
    ax.set_ylabel("Frecuencia (Hz)")
    ax.grid(alpha=.15, color=COLORS.get("grid", "gray"))
    ax.legend(frameon=False)
    fig.tight_layout()
    save_fig(fig, path)


def plot_range(a, b, path):
    fig, ax = plt.subplots(figsize=(7, 4))
    labels = ["Original", "Imitador"]
    lows = [a["low_hz"], b["low_hz"]]
    highs = [a["high_hz"], b["high_hz"]]
    heights = [h - l for h, l in zip(highs, lows)]

    ax.bar(
        labels, heights, bottom=lows,
        color=[COLORS["blue"], COLORS["red"]],
        width=.55
    )

    for i, (lo, hi) in enumerate(zip(lows, highs)):
        ax.text(i, hi + 10, f"{hi:.0f} Hz", ha="center")

    ax.set_title("Rango vocal")
    ax.set_ylabel("Frecuencia (Hz)")
    fig.tight_layout()
    save_fig(fig, path)


def plot_timbre(timbre, path):
    fig, ax = plt.subplots(figsize=(8, 2.8))
    ratio = timbre["ratio"]

    ax.axvline(1, color="gray", ls="--")
    ax.scatter([1], [0], s=140, color=COLORS["blue"], label="Original")
    ax.scatter([ratio], [0], s=140, color=COLORS["red"], label="Imitador")

    left = min(.65, ratio - .1)
    right = max(1.35, ratio + .1)
    ax.set_xlim(left, right)
    ax.set_yticks([])
    ax.set_xlabel("← Más oscuro / grueso     Balance espectral     Más brillante →")
    ax.set_title("Timbre relativo")
    ax.legend(frameon=False)
    fig.tight_layout()
    save_fig(fig, path)


def plot_global(comparison, path):
    labels = ["Melodía", "Estabilidad", "Rango", "Timbre"]

    # Original es la referencia perfecta (1.0 o 100% en todo)
    original_values = [1.0, 1.0, 1.0, 1.0]

    # Imitador usa los puntajes de similitud
    imitator_values = [
        comparison["melody_similarity"],
        comparison["stability_similarity"],
        comparison["range_similarity"],
        comparison["timbre"]["similarity"],
    ]

    # Para que el gráfico de radar cierre el polígono, copiamos el primer valor al final
    original_values += original_values[:1]
    imitator_values += imitator_values[:1]

    # Calcular los ángulos para los 4 ejes
    angles = [n / float(len(labels)) * 2 * np.pi for n in range(len(labels))]
    angles += angles[:1]

    # Inicializar gráfico polar (radar)
    fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
    fig.patch.set_facecolor(COLORS["bg"])
    ax.set_facecolor(COLORS["bg"])

    # --- Dibujar Original (Azul) ---
    ax.plot(angles, original_values, color=COLORS["blue"], linewidth=1.5, label="Original")
    ax.fill(angles, original_values, color=COLORS["blue"], alpha=0.15)

    # --- Dibujar Imitador (Rojo) ---
    ax.plot(angles, imitator_values, color=COLORS["red"], linewidth=1.5, label="Imitador")
    ax.fill(angles, imitator_values, color=COLORS["red"], alpha=0.3)

    # --- Configuración visual (modo oscuro) ---
    ax.set_theta_offset(np.pi / 2)  # Empezar desde arriba
    ax.set_theta_direction(-1)  # Sentido horario

    # Etiquetas de los extremos (Melodía, etc.)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, color="white", size=10)

    # Círculos internos y sus números (0.2 a 1.0)
    ax.set_ylim(0, 1)
    ax.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_yticklabels(["0.2", "0.4", "0.6", "0.8", "1.0"], color="gray", size=8)

    # Colores de las mallas y bordes
    ax.grid(color="gray", alpha=0.5)
    ax.spines['polar'].set_color("gray")

    # Título y Leyenda
    ax.set_title("Score Vocal Comparativo", color="white", pad=20, fontweight="bold")
    legend = ax.legend(loc='upper right', bbox_to_anchor=(1.15, 1.15), frameon=False)
    for text in legend.get_texts():
        text.set_color("white")

    fig.tight_layout()
    save_fig(fig, path)


def export_all(results, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)

    plot_spectrogram(
        results["audio_original"], results["sr"],
        "Espectrograma — Original",
        out / "01_Espectrograma_Original.png"
    )
    plot_spectrogram(
        results["audio_imitador"], results["sr"],
        "Espectrograma — Imitador",
        out / "02_Espectrograma_Imitador.png"
    )
    plot_pitch_compare(
        results["original"], results["imitator"],
        out / "03_Pitch_Comparacion.png"
    )
    plot_range(
        results["original"], results["imitator"],
        out / "04_Rango_Vocal.png"
    )
    plot_timbre(
        results["comparison"]["timbre"],
        out / "05_Timbre_Relativo.png"
    )
    plot_global(
        results["comparison"],
        out / "06_Resumen_Global.png"
    )