import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox


# --- INICIO DE LA CONFIGURACIÓN PARA FFMPEG ---
def configurar_ffmpeg():
    """Añade la ruta temporal de PyInstaller al PATH de Windows para este script"""
    if getattr(sys, 'frozen', False):
        # Si se está ejecutando como un .exe
        ruta_base = sys._MEIPASS
    else:
        # Si se está ejecutando normalmente desde PyCharm (.py)
        ruta_base = os.path.dirname(os.path.abspath(__file__))

    # Añadimos la ruta al PATH del entorno actual
    os.environ["PATH"] += os.pathsep + ruta_base


# Ejecutamos la función antes de cargar los siguientes módulos
configurar_ffmpeg()
# --- FIN DE LA CONFIGURACIÓN ---

from config import APP_NAME, COLORS, OUTPUT_DIR, SUPPORTED_MEDIA
from audio_utils import load_audio
from analyzer import analyze_pair
from visualizer import export_all
from presentation import build_summary, export_text, export_json
from live_spectrogram import LiveSpectrogram


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME + " — Fase 6")
        self.root.geometry("980x720")
        self.root.configure(bg=COLORS["bg"])

        self.original_path = tk.StringVar()
        self.imitator_path = tk.StringVar()
        self.output_path = tk.StringVar(value=str(OUTPUT_DIR))

        self.last_results = None
        self.last_audio_imitator = None

        self._build_ui()

    def _style(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "TFrame",
            background=COLORS["bg"]
        )
        style.configure(
            "TLabel",
            background=COLORS["bg"],
            foreground=COLORS["text"]
        )
        style.configure(
            "Title.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["gold"],
            font=("Arial", 20, "bold")
        )
        style.configure(
            "TButton",
            font=("Arial", 10, "bold"),
            padding=8
        )

    def _build_ui(self):
        self._style()

        title = ttk.Label(
            self.root,
            text="COMPARADOR VOCAL PRO",
            style="Title.TLabel"
        )
        title.pack(pady=(18, 2))

        subtitle = ttk.Label(
            self.root,
            text="Análisis vocal + visualización + modo presentación",
        )
        subtitle.pack(pady=(0, 15))

        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=25)

        self._file_row(top, 0, "Original", self.original_path, self.select_original)
        self._file_row(top, 1, "Imitador", self.imitator_path, self.select_imitator)
        self._file_row(top, 2, "Salida", self.output_path, self.select_output)

        actions = ttk.Frame(self.root)
        actions.pack(pady=15)

        ttk.Button(
            actions, text="▶ ANALIZAR",
            command=self.run_analysis
        ).pack(side="left", padx=5)

        ttk.Button(
            actions, text="▶ ESPECTROGRAMA EN VIVO",
            command=self.live_spectrogram
        ).pack(side="left", padx=5)

        ttk.Button(
            actions, text="ABRIR SALIDA",
            command=self.open_output
        ).pack(side="left", padx=5)

        self.progress = ttk.Progressbar(
            self.root, mode="indeterminate", length=500
        )
        self.progress.pack(pady=(0, 10))

        self.status = ttk.Label(self.root, text="Listo.")
        self.status.pack()

        body = ttk.Frame(self.root)
        body.pack(fill="both", expand=True, padx=25, pady=15)

        self.text = tk.Text(
            body,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            font=("Consolas", 11),
            relief="flat",
            padx=15,
            pady=15,
            wrap="word"
        )
        self.text.pack(fill="both", expand=True)

        self.text.insert(
            "1.0",
            "Selecciona el audio original y el del imitador.\n\n"
            "También puedes seleccionar MP4/MOV/MKV/WEBM: el programa "
            "extrae únicamente el audio para analizarlo.\n"
        )

    def _file_row(self, parent, row, label, variable, command):
        ttk.Label(parent, text=label, width=10).grid(
            row=row, column=0, sticky="w", pady=6
        )
        ttk.Entry(
            parent, textvariable=variable
        ).grid(row=row, column=1, sticky="ew", padx=8)
        ttk.Button(
            parent, text="Seleccionar", command=command
        ).grid(row=row, column=2)
        parent.columnconfigure(1, weight=1)

    def select_original(self):
        p = filedialog.askopenfilename(
            title="Seleccionar original",
            filetypes=SUPPORTED_MEDIA
        )
        if p:
            self.original_path.set(p)

    def select_imitator(self):
        p = filedialog.askopenfilename(
            title="Seleccionar imitador",
            filetypes=SUPPORTED_MEDIA
        )
        if p:
            self.imitator_path.set(p)

    def select_output(self):
        p = filedialog.askdirectory(title="Seleccionar carpeta de salida")
        if p:
            self.output_path.set(p)

    def run_analysis(self):
        if not self.original_path.get() or not self.imitator_path.get():
            messagebox.showwarning(
                "Faltan archivos",
                "Selecciona el audio original y el del imitador."
            )
            return

        self.progress.start(10)
        self.status.config(text="Analizando audio...")
        self.text.delete("1.0", "end")

        threading.Thread(
            target=self._analysis_worker,
            daemon=True
        ).start()

    def _analysis_worker(self):
        try:
            y_o, sr = load_audio(self.original_path.get())
            y_i, _ = load_audio(self.imitator_path.get())

            results = analyze_pair(y_o, y_i, sr)
            results["audio_original"] = y_o
            results["audio_imitador"] = y_i
            results["sr"] = sr

            outdir = self.output_path.get()
            export_all(results, outdir)
            export_text(results, outdir)
            export_json(results, outdir)

            self.last_results = results
            self.last_audio_imitator = y_i

            summary = "\n".join(build_summary(results))

            self.root.after(
                0,
                lambda: self._analysis_done(summary)
            )
        except Exception as exc:
            # AQUÍ ESTÁ LA CORRECCIÓN DEL ERROR QUE TE SALÍA
            mensaje_error = str(exc)
            self.root.after(
                0,
                lambda err=mensaje_error: self._analysis_error(err)
            )

    def _analysis_done(self, summary):
        self.progress.stop()
        self.status.config(text="Análisis completado.")
        self.text.insert("1.0", summary)

    def _analysis_error(self, error):
        self.progress.stop()
        self.status.config(text="Error.")
        messagebox.showerror("Error durante el análisis", error)

    def live_spectrogram(self):
        if self.last_audio_imitator is None:
            if not self.imitator_path.get():
                messagebox.showinfo(
                    "Espectrograma",
                    "Selecciona primero el audio del imitador."
                )
                return
            try:
                y, sr = load_audio(self.imitator_path.get())
            except Exception as exc:
                messagebox.showerror("Error", str(exc))
                return
        else:
            y, sr = self.last_audio_imitator, self.last_results["sr"]

        LiveSpectrogram(y, sr).start()

    def open_output(self):
        path = self.output_path.get()
        os.makedirs(path, exist_ok=True)

        try:
            if os.name == "nt":
                os.startfile(path)
            elif os.name == "posix":
                os.system(f'xdg-open "{path}"')
        except Exception:
            messagebox.showinfo("Salida", path)


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()