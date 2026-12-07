import { useEffect, useMemo, useRef, useState } from "react";

const MAX_FILE_BYTES = 100 * 1024 * 1024;
const MAX_WEB_SECONDS = 20;
const JOB_POLL_INTERVAL_MS = 3000;
const JOB_TIMEOUT_MS = 10 * 60 * 1000;
const DESKTOP_DOWNLOAD_URL =
  "https://github.com/Taina1989/comparadorpro/releases/latest";
const ACCEPTED_EXTENSIONS = new Set([
  "mp3", "wav", "flac", "m4a", "ogg",
]);
const ACCEPT_ATTRIBUTE =
  ".mp3,.wav,.flac,.m4a,.ogg";

const IMAGE_ITEMS = [
  ["spectrogram_original", "Espectrograma original", "Frecuencias de la grabación original"],
  ["spectrogram_imitator", "Espectrograma del imitador", "Frecuencias de la interpretación"],
  ["pitch", "Contorno melódico", "Evolución del tono a lo largo del audio"],
  ["range", "Rango vocal", "Extensión de notas detectada"],
  ["timbre", "Balance de timbre", "Brillo relativo entre grabaciones"],
  ["global", "Resumen visual", "Comparación de los indicadores"],
];

const SCORE_ITEMS = [
  ["Melodía", "Parecido del movimiento de las notas", "melody_similarity"],
  ["Estabilidad", "Regularidad del tono detectado", "stability_similarity"],
  ["Rango", "Similitud de la extensión vocal", "range_similarity"],
  ["Timbre", "Parecido del balance espectral", "timbre.similarity"],
];

function useObjectUrl(file) {
  const [url, setUrl] = useState("");

  useEffect(() => {
    if (!file) {
      setUrl("");
      return undefined;
    }

    const objectUrl = URL.createObjectURL(file);
    setUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file]);

  return url;
}

function formatBytes(bytes) {
  return bytes >= 1024 * 1024
    ? `${(bytes / (1024 * 1024)).toFixed(1)} MB`
    : `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

async function readJsonResponse(response) {
  const body = await response.text();
  if (!body) return {};

  try {
    return JSON.parse(body);
  } catch {
    return {};
  }
}

function responseErrorMessage(response, data) {
  if (response.status === 413) {
    return "Uno de los archivos supera el límite permitido de 100 MB.";
  }
  if ([502, 503, 504].includes(response.status)) {
    return "El servidor de análisis no respondió. Puede estar ocupado o reiniciándose; espera un momento e inténtalo otra vez.";
  }
  return data.detail || "No se pudo completar el análisis. Inténtalo otra vez.";
}

function FileCard({ id, number, title, description, tone, file, onSelect, disabled }) {
  const [dragging, setDragging] = useState(false);
  const previewUrl = useObjectUrl(file);

  function acceptFile(nextFile) {
    setDragging(false);
    onSelect(nextFile);
  }

  return (
    <section
      className={`upload-card ${tone}${dragging ? " is-dragging" : ""}`}
      onDragEnter={(event) => {
        event.preventDefault();
        if (!disabled) setDragging(true);
      }}
      onDragOver={(event) => event.preventDefault()}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget)) setDragging(false);
      }}
      onDrop={(event) => {
        event.preventDefault();
        if (!disabled) acceptFile(event.dataTransfer.files?.[0] ?? null);
      }}
    >
      <div className="upload-card-heading">
        <span className="role-number">{number}</span>
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
        {file && <span className="ready-badge">Listo</span>}
      </div>

      <label className="drop-area" htmlFor={id}>
        <input
          id={id}
          type="file"
          className="visually-hidden"
          accept={ACCEPT_ATTRIBUTE}
          disabled={disabled}
          onChange={(event) => {
            acceptFile(event.target.files?.[0] ?? null);
            event.target.value = "";
          }}
        />
        <span className="upload-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none">
            <path d="M12 16V4m0 0L7.5 8.5M12 4l4.5 4.5M5 14.5v4A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5v-4" />
          </svg>
        </span>
        <span className="drop-title">
          {file ? "Cambiar archivo" : "Elige un archivo o arrástralo aquí"}
        </span>
        <span className="drop-hint">Solo audio · máximo 100 MB</span>
      </label>

      {file && (
        <div className="selected-media">
          <div className="selected-file">
            <span className="file-type-icon" aria-hidden="true">AUD</span>
            <span className="file-details">
              <span className="file-name" title={file.name}>{file.name}</span>
              <span className="file-size">{formatBytes(file.size)}</span>
            </span>
            <button
              type="button"
              className="text-button"
              onClick={() => onSelect(null)}
              disabled={disabled}
              aria-label={`Quitar ${title.toLowerCase()}`}
            >
              Quitar
            </button>
          </div>
          {previewUrl && (
            <audio className="media-preview" src={previewUrl} controls preload="metadata" />
          )}
        </div>
      )}
    </section>
  );
}

function ScoreCard({ label, description, value }) {
  const score = Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;
  return (
    <article className="score-card">
      <div className="score-card-top">
        <div>
          <h3>{label}</h3>
          <p>{description}</p>
        </div>
        <strong>{(score * 100).toFixed(1)}<small>%</small></strong>
      </div>
      <div className="score-track" aria-label={`${label}: ${(score * 100).toFixed(1)}%`}>
        <span style={{ width: `${score * 100}%` }} />
      </div>
    </article>
  );
}

function DownloadLink({ href, children }) {
  return (
    <a className="download-link" href={href} download>
      <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
        <path d="M10 2.5v9m0 0 3.25-3.25M10 11.5 6.75 8.25M3.5 13v3a1 1 0 0 0 1 1h11a1 1 0 0 0 1-1v-3" />
      </svg>
      {children}
    </a>
  );
}

export default function App() {
  const [original, setOriginal] = useState(null);
  const [imitator, setImitator] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const resultsRef = useRef(null);

  const canAnalyze = Boolean(original && imitator && !loading);

  const scores = useMemo(() => {
    if (!result) return [];
    return SCORE_ITEMS.map(([label, description, path]) => {
      const value = path.split(".").reduce((current, key) => current?.[key], result.comparison);
      return { label, description, value };
    });
  }, [result]);

  useEffect(() => {
    if (result) resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [result]);

  function selectFile(slot, file) {
    if (!file) {
      (slot === "original" ? setOriginal : setImitator)(null);
      setResult(null);
      setError("");
      return;
    }

    const extension = file.name.split(".").pop()?.toLowerCase();
    if (!extension || !ACCEPTED_EXTENSIONS.has(extension)) {
      setError("Formato no compatible. Elige un archivo de audio admitido.");
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setError("El archivo supera el límite de 100 MB. Elige uno más pequeño.");
      return;
    }

    (slot === "original" ? setOriginal : setImitator)(file);
    setResult(null);
    setError("");
  }

  async function analyze() {
    if (!original || !imitator) return;

    setLoading(true);
    setError("");
    setResult(null);

    const body = new FormData();
    body.append("original", original);
    body.append("imitator", imitator);

    try {
      const response = await fetch("/api/analyze", { method: "POST", body });
      const data = await readJsonResponse(response);

      if (!response.ok) {
        throw new Error(responseErrorMessage(response, data));
      }
      if (!data.job_id) {
        throw new Error("El servidor no pudo iniciar el análisis. Inténtalo otra vez.");
      }

      const deadline = Date.now() + JOB_TIMEOUT_MS;
      while (Date.now() < deadline) {
        await new Promise((resolve) => window.setTimeout(resolve, JOB_POLL_INTERVAL_MS));
        const statusResponse = await fetch(
          `/api/jobs/${encodeURIComponent(data.job_id)}`,
          { cache: "no-store" }
        );
        const statusData = await readJsonResponse(statusResponse);

        if (!statusResponse.ok) {
          throw new Error(responseErrorMessage(statusResponse, statusData));
        }
        if (statusData.status === "completed" && statusData.result) {
          setResult(statusData.result);
          return;
        }
        if (statusData.status === "failed") {
          throw new Error(statusData.detail || "No se pudo completar el análisis. Revisa los audios e inténtalo otra vez.");
        }
        if (statusData.status !== "processing") {
          throw new Error("Se perdió el estado del análisis. Inténtalo otra vez.");
        }
      }
      throw new Error("El análisis está tardando más de lo esperado. Espera un momento e inténtalo otra vez.");
    } catch (requestError) {
      setError(
        requestError.message ||
        "No se pudo conectar con el servicio. Espera un momento e inténtalo otra vez."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="Comparador Vocal PRO, inicio">
          <span className="brand-mark" aria-hidden="true">
            <svg viewBox="0 0 32 32" fill="none">
              <path d="M4 17h4l3-8 5 15 4-11 3 6h5" />
            </svg>
          </span>
          <span className="brand-name">Comparador Vocal <b>PRO</b></span>
        </a>
        <span className="topbar-tag"><span /> Análisis vocal en línea</span>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <span className="eyebrow">COMPARACIÓN DE INTERPRETACIONES</span>
            <h1>Compara dos voces.<br /><span>Entiende cada diferencia.</span></h1>
            <p>
              Sube una grabación original y una interpretación. Recibe indicadores
              claros de melodía, rango, estabilidad y timbre.
            </p>
            <div className="hero-tags">
              <span>Solo audio</span>
              <span>Informe visual</span>
              <span>Recomendado: a capela</span>
            </div>
          </div>
          <div className="hero-art" aria-hidden="true">
            <div className="waveform">
              {[18, 30, 22, 46, 34, 58, 25, 42, 64, 34, 52, 23, 40, 58, 29, 46, 20].map((height, index) => (
                <i key={index} style={{ height: `${height}%` }} />
              ))}
            </div>
            <span className="art-label">VOZ A <b>·</b> VOZ B</span>
          </div>
        </section>

        <section className="workflow-panel" aria-labelledby="upload-title">
          <div className="section-heading">
            <div>
              <span className="section-kicker">EMPIEZA AQUÍ</span>
              <h2 id="upload-title">Prepara tu comparación</h2>
              <p>Necesitas dos grabaciones para generar el informe.</p>
            </div>
            <div className="step-list" aria-label="Pasos">
              <span className={original ? "step complete" : "step active"}><b>1</b> Original</span>
              <span className={imitator ? "step complete" : original ? "step active" : "step"}><b>2</b> Imitación</span>
              <span className={result ? "step complete" : loading ? "step active" : "step"}><b>3</b> Resultado</span>
            </div>
          </div>

          <aside className="acapella-guidance" aria-label="Recomendación para la grabación">
            <span className="section-kicker">RECOMENDACIÓN PARA REDUCIR SESGOS</span>
            <p>
              Graba ambas interpretaciones <strong>a capela</strong>: solo voz,
              sin acompañamiento instrumental ni efectos.
            </p>
          </aside>

          <aside className="duration-guidance" aria-label="Límite de duración web">
            <div>
              <span className="section-kicker">ANÁLISIS WEB</span>
              <p>
                Se analizarán como máximo los primeros {MAX_WEB_SECONDS} s de cada audio.
                Los archivos más largos se recortan automáticamente; para analizar
                grabaciones completas, recomendamos la aplicación de escritorio.
              </p>
            </div>
            <a
              href={DESKTOP_DOWNLOAD_URL}
              target="_blank"
              rel="noreferrer"
            >
              Descargar EXE
            </a>
          </aside>

          <div className="upload-grid">
            <FileCard
              id="original-file"
              number="01"
              title="Grabación original"
              description="La voz o interpretación de referencia"
              tone="tone-blue"
              file={original}
              onSelect={(file) => selectFile("original", file)}
              disabled={loading}
            />
            <FileCard
              id="imitator-file"
              number="02"
              title="Grabación a comparar"
              description="La imitación o segunda interpretación"
              tone="tone-coral"
              file={imitator}
              onSelect={(file) => selectFile("imitator", file)}
              disabled={loading}
            />
          </div>

          <div className="analysis-actions">
            <div className="action-copy" aria-live="polite">
              {loading ? (
                <><span className="spinner" /> Analizando ambas grabaciones… puede tardar un momento.</>
              ) : (
                <>Se analizarán hasta los primeros {MAX_WEB_SECONDS} s de cada archivo.</>
              )}
            </div>
            <button
              className="primary-button"
              type="button"
              disabled={!canAnalyze}
              onClick={analyze}
            >
              {loading ? "Procesando…" : "Analizar comparación"}
              {!loading && <span aria-hidden="true">→</span>}
            </button>
          </div>

          {error && (
            <div className="error-message" role="alert">
              <span aria-hidden="true">!</span>
              <p>{error}</p>
            </div>
          )}

          <p className="privacy-note">
            Los archivos originales se eliminan durante el análisis. Los resultados
            del análisis caducan automáticamente en 24 horas.
          </p>
        </section>

        {result && (
          <section className="results-section" ref={resultsRef} aria-labelledby="results-title">
            <div className="results-heading">
              <div>
                <span className="section-kicker">INFORME COMPLETADO</span>
                <h2 id="results-title">Esto encontramos</h2>
                <p>Los porcentajes comparan características técnicas, no identifican a una persona.</p>
              </div>
              <div className="export-actions">
                <DownloadLink href={`/api/jobs/${result.job_id}/00_Resumen_Analisis.txt`}>
                  Resumen TXT
                </DownloadLink>
                <DownloadLink href={`/api/jobs/${result.job_id}/00_Analisis.json`}>
                  Datos JSON
                </DownloadLink>
              </div>
            </div>

            <div className="scores-grid">
              {scores.map((score) => <ScoreCard key={score.label} {...score} />)}
            </div>

            <section className="result-card range-card">
              <div className="result-card-heading">
                <div>
                  <span className="section-kicker">EXTENSIÓN DE NOTAS</span>
                  <h3>Rango vocal detectado</h3>
                </div>
                <span className="info-pill">Notas estimadas</span>
              </div>
              <div className="range-grid">
                {[
                  ["Original", result.original, "range-original"],
                  ["A comparar", result.imitator, "range-imitator"],
                ].map(([label, item, tone]) => (
                  <article className={`range-item ${tone}`} key={label}>
                    <span className="range-label">{label}</span>
                    <strong>{item.low_note} <span>→</span> {item.high_note}</strong>
                    <span className="range-caption">
                      {item.semitones.toFixed(1)} semitonos · {item.octaves.toFixed(2)} octavas
                    </span>
                  </article>
                ))}
              </div>
            </section>

            <section className="timbre-callout">
              <span className="timbre-icon" aria-hidden="true">◉</span>
              <div>
                <span className="section-kicker">BALANCE ESPECTRAL</span>
                <h3>{result.comparison.timbre.interpretation}</h3>
                <p>Compara el brillo relativo de ambas grabaciones; no es una valoración de calidad.</p>
              </div>
              <span className="ratio-badge">
                {result.comparison.timbre.ratio.toFixed(2)}×
                <small>relación de brillo</small>
              </span>
            </section>

            <section className="charts-section">
              <div className="section-heading charts-heading">
                <div>
                  <span className="section-kicker">VISTA DETALLADA</span>
                  <h2>Gráficos del análisis</h2>
                  <p>Selecciona una imagen para abrirla en tamaño completo.</p>
                </div>
              </div>
              <div className="charts-grid">
                {IMAGE_ITEMS.map(([key, label, description]) => (
                  <figure className="chart-card" key={key}>
                    <figcaption>
                      <span>{label}</span>
                      <small>{description}</small>
                    </figcaption>
                    <a href={result.images[key]} target="_blank" rel="noreferrer" aria-label={`Abrir ${label}`}>
                      <img src={result.images[key]} alt={label} loading="lazy" />
                    </a>
                  </figure>
                ))}
              </div>
            </section>

            <details className="summary-details">
              <summary>Ver explicación completa del informe</summary>
              <pre>{result.summary.join("\n")}</pre>
            </details>
          </section>
        )}
      </main>

      <footer className="site-footer">
        <span>Comparador Vocal PRO</span>
        <p>Herramienta de comparación técnica. No determina identidad vocal ni sustituye una evaluación profesional.</p>
      </footer>
    </div>
  );
}
