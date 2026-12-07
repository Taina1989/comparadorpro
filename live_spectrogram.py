import threading
import time
import numpy as np
import librosa
import sounddevice as sd
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

from config import COLORS, N_FFT, HOP_LENGTH


class LiveSpectrogram:
    """Simple playback + moving spectrogram for the selected audio.
    Optimizado para sincronización fluida y estética de modo oscuro.
    """

    def __init__(self, y, sr):
        self.y = np.asarray(y, dtype=np.float32)
        self.sr = sr
        self.running = False
        self.window_seconds = 3
        self.start_time = 0

    def start(self):
        if self.running:
            return

        self.running = True

        global_max = np.max(np.abs(self.y))
        if global_max == 0:
            global_max = 1.0

        def audio_thread():
            try:
                self.start_time = time.time()
                sd.play(self.y, self.sr)
                sd.wait()
            finally:
                self.running = False

        threading.Thread(target=audio_thread, daemon=True).start()

        fig, ax = plt.subplots(figsize=(10, 5))
        fig.patch.set_facecolor(COLORS["bg"])
        ax.set_facecolor(COLORS["bg"])

        n_samples = int(self.window_seconds * self.sr)
        data = np.zeros(n_samples, dtype=np.float32)

        D = librosa.amplitude_to_db(
            np.abs(librosa.stft(data, n_fft=N_FFT, hop_length=HOP_LENGTH)) + 1e-8,
            ref=global_max
        )

        img = librosa.display.specshow(
            D, sr=self.sr, hop_length=HOP_LENGTH,
            x_axis="time", y_axis="hz",
            ax=ax, cmap="magma", vmin=-80, vmax=0
        )

        ax.set_title("Espectrograma en vivo", color="white", fontsize=14, fontweight="bold")
        ax.set_ylim(0, 6000)
        ax.tick_params(colors="white")
        ax.xaxis.label.set_color("white")
        ax.yaxis.label.set_color("white")

        for spine in ax.spines.values():
            spine.set_color("gray")

        def update(_):
            if not self.running:
                anim.event_source.stop()
                return img,

            elapsed = time.time() - self.start_time
            current_pos = int(elapsed * self.sr)

            end = min(current_pos, len(self.y))
            start = max(0, end - n_samples)

            data.fill(0)
            actual_len = end - start
            if actual_len > 0:
                data[-actual_len:] = self.y[start:end]

            D_live = librosa.amplitude_to_db(
                np.abs(librosa.stft(data, n_fft=N_FFT, hop_length=HOP_LENGTH)) + 1e-8,
                ref=global_max
            )

            # --- CORRECCIÓN APLICADA AQUÍ ---
            img.set_array(D_live.ravel())
            return img,

        anim = FuncAnimation(fig, update, interval=50, blit=False, cache_frame_data=False)
        plt.tight_layout()
        plt.show()

        if self.running:
            sd.stop()
            self.running = False