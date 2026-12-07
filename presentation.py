from pathlib import Path
import json
from datetime import datetime


DISCLAIMER = (
    "Este análisis es una comparación técnica entre dos grabaciones. "
    "No determina por sí solo la identidad de una voz ni reemplaza una evaluación "
    "acústica profesional."
)


def build_summary(results):
    o = results["original"]
    i = results["imitator"]
    c = results["comparison"]
    t = c["timbre"]

    return [
        "COMPARADOR VOCAL PRO",
        "",
        "RANGO VOCAL",
        f"Original : {o['semitones']:.2f} semitonos ({o['octaves']:.2f} octavas) | "
        f"{o['low_note']} → {o['high_note']}",
        f"Imitador : {i['semitones']:.2f} semitonos ({i['octaves']:.2f} octavas) | "
        f"{i['low_note']} → {i['high_note']}",
        "",
        "COMPARACIÓN",
        f"Melodía/contorno : {c['melody_similarity']*100:.1f}%",
        f"Estabilidad      : {c['stability_similarity']*100:.1f}%",
        f"Rango            : {c['range_similarity']*100:.1f}%",
        f"Timbre relativo  : {t['similarity']*100:.1f}%",
        "",
        f"Balance de timbre: {t['interpretation']}",
        "",
        DISCLAIMER,
    ]


def export_text(results, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    path = outdir / "00_Resumen_Analisis.txt"
    path.write_text("\n".join(build_summary(results)), encoding="utf-8")
    return path


def export_json(results, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    def clean(obj):
        if hasattr(obj, "tolist"):
            return obj.tolist()
        if isinstance(obj, dict):
            return {k: clean(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [clean(v) for v in obj]
        return obj

    # Audio arrays are not saved into the JSON.
    data = {
        "generated_at": datetime.now().isoformat(),
        "original": {
            k: v for k, v in results["original"].items()
            if k not in {"times", "f0", "voiced_prob"}
        },
        "imitator": {
            k: v for k, v in results["imitator"].items()
            if k not in {"times", "f0", "voiced_prob"}
        },
        "comparison": clean(results["comparison"]),
    }

    path = outdir / "00_Analisis.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
