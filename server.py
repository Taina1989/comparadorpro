import logging
import os
import shutil
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import BoundedSemaphore, Lock
from typing import Any

import matplotlib
matplotlib.use("Agg")

import numpy as np
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from analyzer import analyze_pair
from audio_utils import load_audio
from config import (
    OUTPUT_DIR,
    SUPPORTED_AUDIO_EXTENSIONS,
    WEB_MAX_SECONDS,
    WEB_PITCH_HOP_LENGTH,
    WEB_PITCH_RESOLUTION,
)
from presentation import build_summary, export_json, export_text
from visualizer import export_all

ALLOWED_SUFFIXES = SUPPORTED_AUDIO_EXTENSIONS
WEB_OUTPUT_DIR = OUTPUT_DIR / "web"
FRONTEND_DIST = Path(__file__).resolve().parent / "frontend" / "dist"
MAX_UPLOAD_BYTES = int(os.environ.get("MAX_UPLOAD_BYTES", str(100 * 1024 * 1024)))
JOB_RETENTION_SECONDS = int(os.environ.get("JOB_RETENTION_SECONDS", "86400"))
MAX_PARALLEL_ANALYSES = 1
MAX_QUEUED_ANALYSES = 1

app = FastAPI(title="Comparador Vocal PRO API")
logger = logging.getLogger(__name__)
_ANALYSIS_EXECUTOR = ThreadPoolExecutor(
    max_workers=MAX_PARALLEL_ANALYSES,
    thread_name_prefix="vocal-analysis",
)
_JOB_SLOTS = BoundedSemaphore(MAX_PARALLEL_ANALYSES + MAX_QUEUED_ANALYSES)
_JOB_STATES: dict[str, dict[str, Any]] = {}
_JOB_STATES_LOCK = Lock()


def _save_upload(upload: UploadFile, dest_dir: Path, prefix: str) -> Path:
    if not upload.filename:
        raise HTTPException(status_code=400, detail=f"Falta el archivo {prefix}.")

    suffix = Path(upload.filename).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=f"Formato no soportado: {suffix or 'sin extensión'}.",
        )

    dest = dest_dir / f"{prefix}{suffix}"
    size = 0
    try:
        with dest.open("wb") as handle:
            while chunk := upload.file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"El archivo {prefix} supera el límite de "
                        f"{MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
                    )
                handle.write(chunk)
    except Exception:
        dest.unlink(missing_ok=True)
        raise
    return dest


def _cleanup_expired_jobs() -> None:
    cutoff = time.time() - JOB_RETENTION_SECONDS
    if WEB_OUTPUT_DIR.is_dir():
        for job_dir in WEB_OUTPUT_DIR.iterdir():
            if not job_dir.is_dir():
                continue
            with _JOB_STATES_LOCK:
                if _JOB_STATES.get(job_dir.name, {}).get("status") == "processing":
                    continue
            try:
                expired = job_dir.stat().st_mtime < cutoff
            except FileNotFoundError:
                continue
            if expired:
                try:
                    shutil.rmtree(job_dir)
                except FileNotFoundError:
                    continue
                with _JOB_STATES_LOCK:
                    _JOB_STATES.pop(job_dir.name, None)

    with _JOB_STATES_LOCK:
        expired_states = [
            job_id
            for job_id, state in _JOB_STATES.items()
            if state.get("status") != "processing"
            and state.get("created_at", cutoff) < cutoff
        ]
        for job_id in expired_states:
            _JOB_STATES.pop(job_id, None)


def _downsample(values: Any, max_points: int = 400) -> list[float | None]:
    arr = np.asarray(values, dtype=float)
    if arr.size == 0:
        return []
    if arr.size > max_points:
        idx = np.linspace(0, arr.size - 1, max_points).astype(int)
        arr = arr[idx]

    series: list[float | None] = []
    for value in arr:
        series.append(float(value) if np.isfinite(value) else None)
    return series


def _metrics(block: dict[str, Any]) -> dict[str, Any]:
    skip = {"times", "f0", "voiced_prob"}
    return {key: value for key, value in block.items() if key not in skip}


def _image_map(job_id: str) -> dict[str, str]:
    names = {
        "spectrogram_original": "01_Espectrograma_Original.png",
        "spectrogram_imitator": "02_Espectrograma_Imitador.png",
        "pitch": "03_Pitch_Comparacion.png",
        "range": "04_Rango_Vocal.png",
        "timbre": "05_Timbre_Relativo.png",
        "global": "06_Resumen_Global.png",
    }
    return {
        key: f"/api/jobs/{job_id}/{filename}"
        for key, filename in names.items()
    }


def _analysis_response(job_id: str, results: dict[str, Any]) -> dict[str, Any]:
    comparison = results["comparison"]
    timbre = comparison["timbre"]

    return {
        "job_id": job_id,
        "summary": build_summary(results),
        "original": _metrics(results["original"]),
        "imitator": _metrics(results["imitator"]),
        "comparison": {
            "range_similarity": float(comparison["range_similarity"]),
            "melody_similarity": float(comparison["melody_similarity"]),
            "stability_similarity": float(comparison["stability_similarity"]),
            "timbre": {
                "original_centroid": float(timbre["original_centroid"]),
                "imitator_centroid": float(timbre["imitator_centroid"]),
                "ratio": float(timbre["ratio"]),
                "similarity": float(timbre["similarity"]),
                "interpretation": timbre["interpretation"],
            },
        },
        "pitch": {
            "times": _downsample(results["original"]["times"]),
            "original": _downsample(results["original"]["f0"]),
            "imitator": _downsample(results["imitator"]["f0"]),
        },
        "images": _image_map(job_id),
    }


def _run_analysis_job(
    job_id: str,
    original_path: Path,
    imitator_path: Path,
    job_dir: Path,
) -> None:
    try:
        y_o, sr = load_audio(str(original_path), max_seconds=WEB_MAX_SECONDS)
        y_i, _ = load_audio(str(imitator_path), max_seconds=WEB_MAX_SECONDS)
        original_path.unlink(missing_ok=True)
        imitator_path.unlink(missing_ok=True)

        results = analyze_pair(
            y_o,
            y_i,
            sr,
            pitch_hop_length=WEB_PITCH_HOP_LENGTH,
            pitch_resolution=WEB_PITCH_RESOLUTION,
        )
        results["audio_original"] = y_o
        results["audio_imitador"] = y_i
        results["sr"] = sr

        export_all(results, job_dir)
        export_text(results, job_dir)
        export_json(results, job_dir)
        result = _analysis_response(job_id, results)
    except Exception as exc:
        logger.exception("Analysis job %s failed", job_id)
        try:
            shutil.rmtree(job_dir)
        except FileNotFoundError:
            pass
        except OSError:
            logger.exception("Could not remove failed analysis files for job %s", job_id)
        with _JOB_STATES_LOCK:
            _JOB_STATES[job_id] = {
                "status": "failed",
                "detail": str(exc) or "No se pudo completar el análisis.",
                "created_at": time.time(),
            }
    else:
        with _JOB_STATES_LOCK:
            _JOB_STATES[job_id] = {
                "status": "completed",
                "result": result,
                "created_at": time.time(),
            }
    finally:
        _JOB_SLOTS.release()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/analyze", status_code=202)
def analyze(
    original: UploadFile = File(...),
    imitator: UploadFile = File(...),
) -> dict[str, Any]:
    if not _JOB_SLOTS.acquire(blocking=False):
        raise HTTPException(
            status_code=503,
            detail="El servicio está ocupado analizando otros archivos. Inténtalo en un momento.",
        )

    job_id = uuid.uuid4().hex
    job_dir = WEB_OUTPUT_DIR / job_id

    try:
        _cleanup_expired_jobs()
        job_dir.mkdir(parents=True, exist_ok=True)
        original_path = _save_upload(original, job_dir, "original")
        imitator_path = _save_upload(imitator, job_dir, "imitator")
        with _JOB_STATES_LOCK:
            _JOB_STATES[job_id] = {
                "status": "processing",
                "created_at": time.time(),
            }
        _ANALYSIS_EXECUTOR.submit(
            _run_analysis_job,
            job_id,
            original_path,
            imitator_path,
            job_dir,
        )
    except HTTPException:
        shutil.rmtree(job_dir, ignore_errors=True)
        with _JOB_STATES_LOCK:
            _JOB_STATES.pop(job_id, None)
        _JOB_SLOTS.release()
        raise
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        with _JOB_STATES_LOCK:
            _JOB_STATES.pop(job_id, None)
        _JOB_SLOTS.release()
        logger.exception("Could not queue analysis job %s", job_id)
        raise HTTPException(status_code=500, detail="No se pudieron preparar los archivos.") from exc

    return {"job_id": job_id, "status": "processing"}


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str) -> dict[str, Any]:
    with _JOB_STATES_LOCK:
        state = _JOB_STATES.get(job_id)
        if state is None:
            raise HTTPException(status_code=404, detail="El análisis no existe o ha caducado.")
        return {key: value for key, value in state.items() if key != "created_at"}


@app.get("/api/jobs/{job_id}/{filename}")
def get_job_file(job_id: str, filename: str) -> FileResponse:
    if ".." in job_id or ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Ruta no válida.")

    path = (WEB_OUTPUT_DIR / job_id / filename).resolve()
    if not str(path).startswith(str(WEB_OUTPUT_DIR.resolve())) or not path.is_file():
        raise HTTPException(status_code=404, detail="Archivo no encontrado.")

    try:
        expired = path.parent.stat().st_mtime < time.time() - JOB_RETENTION_SECONDS
    except FileNotFoundError:
        expired = True
    if expired:
        raise HTTPException(status_code=404, detail="El análisis ha caducado.")

    return FileResponse(path)


if FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "server:app",
        host=os.environ.get("HOST", "127.0.0.1"),
        port=int(os.environ.get("PORT", "8000")),
        reload=os.environ.get("RELOAD", "").lower() == "true",
    )
