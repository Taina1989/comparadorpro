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

from config import APP_NAME, COLORS, OUTPUT_DIR, SUPPORTED_AUDIO
from audio_utils import load_audio
from analyzer import analyze_pair
from visualizer import export_all
from presentation import build_summary, export_text, export_json
from live_spectrogram import LiveSpectrogram


class App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1040x820")
        self.root.minsize(860, 680)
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
            font=("Segoe UI", 20, "bold")
        )
        style.configure(
            "TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(13, 9)
        )
        style.configure(
            "Panel.TFrame",
            background=COLORS["panel"],
            padding=(18, 14)
        )
        style.configure(
            "Eyebrow.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 9, "bold")
        )
        style.configure(
            "Subtitle.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 10)
        )
        style.configure(
            "PanelTitle.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "PanelNote.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 9)
        )
        style.configure(
            "Guidance.TFrame",
            background=COLORS["panel2"],
            padding=(12, 10)
        )
        style.configure(
            "GuidanceTitle.TLabel",
            background=COLORS["panel2"],
            foreground=COLORS["gold"],
            font=("Segoe UI", 9, "bold")
        )
        style.configure(
            "GuidanceText.TLabel",
            background=COLORS["panel2"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9)
        )
        style.configure(
            "SectionTitle.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["text"],
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "Original.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["blue"],
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "Imitator.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["red"],
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "Output.TLabel",
            background=COLORS["panel"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 10, "bold")
        )
        style.configure(
            "Primary.TButton",
            background=COLORS["gold"],
            foreground=COLORS["bg"],
            font=("Segoe UI", 10, "bold"),
            padding=(16, 10)
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#e3c04a"), ("disabled", "#55514a")],
            foreground=[("disabled", "#aaa69b")]
        )
        style.configure(
            "Secondary.TButton",
            background=COLORS["panel2"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
            padding=(11, 9)
        )
        style.configure(
            "Status.TLabel",
            background=COLORS["bg"],
            foreground=COLORS["muted"],
            font=("Segoe UI", 9)
        )

    def _build_ui(self):
        self._style()

        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=28, pady=(22, 16))

        ttk.Label(
            header,
            text="ANÁLISIS VOCAL COMPARATIVO",
            style="Eyebrow.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            header,
            text="Compara dos voces. Entiende cada diferencia.",
            style="Title.TLabel"
        ).pack(anchor="w", pady=(5, 3))
        ttk.Label(
            header,
            text="Carga la grabación original y la interpretación que quieres comparar.",
            style="Subtitle.TLabel"
        ).pack(anchor="w")

        top = ttk.Frame(self.root, style="Panel.TFrame")
        top.pack(fill="x", padx=28, pady=(0, 15))

        ttk.Label(
            top,
            text="1. Selecciona tus grabaciones",
            style="PanelTitle.TLabel"
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 9))

        guidance = ttk.Frame(top, style="Guidance.TFrame")
        guidance.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(0, 9))
        ttk.Label(
            guidance,
            text="RECOMENDACIÓN PARA REDUCIR SESGOS",
            style="GuidanceTitle.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            guidance,
            text="Graba ambas interpretaciones a capela: solo voz, sin acompañamiento instrumental ni efectos.",
            style="GuidanceText.TLabel"
        ).pack(anchor="w", pady=(4, 0))

        self._file_row(top, 2, "01  ORIGINAL", self.original_path, self.select_original)
        self._file_row(top, 3, "02  A COMPARAR", self.imitator_path, self.select_imitator)
        self._file_row(top, 4, "CARPETA DE RESULTADOS", self.output_path, self.select_output)

        ttk.Label(
            top,
            text="Solo audio · MP3, WAV, FLAC, M4A u OGG · hasta 2 minutos",
            style="PanelNote.TLabel"
        ).grid(row=5, column=1, columnspan=2, sticky="w", padx=8, pady=(7, 0))

        actions = ttk.Frame(self.root)
        actions.pack(fill="x", padx=28, pady=(0, 10))

        ttk.Button(
            actions,
            text="Analizar comparación",
            style="Primary.TButton",
            command=self.run_analysis
        ).pack(side="left", padx=(0, 8))

        ttk.Button(
            actions,
            text="Espectrograma en vivo",
            style="Secondary.TButton",
            command=self.live_spectrogram
        ).pack(side="left", padx=4)

        ttk.Button(
            actions,
            text="Abrir resultados",
            style="Secondary.TButton",
            command=self.open_output
        ).pack(side="left", padx=4)

        self.progress = ttk.Progressbar(
            self.root, mode="indeterminate", length=320
        )
        self.progress.pack(anchor="w", padx=28, pady=(0, 4))

        self.status = ttk.Label(
            self.root,
            text="Listo para analizar. Selecciona un archivo en cada espacio.",
            style="Status.TLabel"
        )
        self.status.pack(anchor="w", padx=28, pady=(0, 10))

        results_header = ttk.Frame(self.root)
        results_header.pack(fill="x", padx=28, pady=(0, 6))
        ttk.Label(
            results_header,
            text="2. Resumen del análisis",
            style="SectionTitle.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            results_header,
            text="Al terminar, encontrarás aquí las métricas y conclusiones principales.",
            style="Subtitle.TLabel"
        ).pack(anchor="w", pady=(3, 0))

        body = ttk.Frame(self.root, style="Panel.TFrame")
        body.pack(fill="both", expand=True, padx=28, pady=(0, 22))

        self.text = tk.Text(
            body,
            bg=COLORS["panel2"],
            fg=COLORS["text"],
            insertbackground=COLORS["text"],
            font=("Segoe UI", 10),
            relief="flat",
            padx=16,
            pady=14,
            wrap="word",
            spacing1=2,
            spacing3=3
        )
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        self.text.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns", padx=(8, 0))
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        self.text.insert(
            "1.0",
            "Tu informe aparecerá aquí.\n\n"
            "El análisis compara cuatro aspectos: melodía, estabilidad, rango vocal "
            "y balance de timbre. Los porcentajes son indicadores técnicos entre "
            "estas dos grabaciones; no identifican a una persona ni sustituyen "
            "una evaluación profesional."
        )

    def _file_row(self, parent, row, label, variable, command):
        label_style = (
            "Original.TLabel" if row == 1 else
            "Imitator.TLabel" if row == 2 else
            "Output.TLabel"
        )
        ttk.Label(parent, text=label, width=22, style=label_style).grid(
            row=row, column=0, sticky="w", pady=6
        )
        ttk.Entry(parent, textvariable=variable).grid(
            row=row, column=1, sticky="ew", padx=8
        )
        ttk.Button(
            parent, text="Elegir archivo" if row < 3 else "Elegir carpeta",
            style="Secondary.TButton",
            command=command
        ).grid(row=row, column=2)
        parent.columnconfigure(1, weight=1)

    def select_original(self):
        p = filedialog.askopenfilename(
            title="Seleccionar original",
            filetypes=SUPPORTED_AUDIO
        )
        if p:
            self.original_path.set(p)

    def select_imitator(self):
        p = filedialog.askopenfilename(
            title="Seleccionar imitador",
            filetypes=SUPPORTED_AUDIO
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