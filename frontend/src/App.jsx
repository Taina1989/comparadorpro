import { useMemo, useState } from "react";

const IMAGE_LABELS = [
  ["spectrogram_original", "Espectrograma original"],
  ["spectrogram_imitator", "Espectrograma imitador"],
  ["pitch", "Pitch"],
  ["range", "Rango vocal"],
  ["timbre", "Timbre relativo"],
  ["global", "Resumen global"],
];

function FileCard({ title, file, onChange, accent }) {
  return (
    <label className="flex cursor-pointer flex-col gap-3 rounded-2xl border border-white/10 bg-[#11151d] p-5 transition hover:border-white/25">
      <span className="text-sm tracking-wide text-[#8f9aaa] uppercase">{title}</span>
      <span className={`text-lg font-semibold ${accent}`}>
        {file ? file.name : "Seleccionar audio o video"}
      </span>
      <span className="text-xs text-[#8f9aaa]">
        MP3, WAV, FLAC, M4A, OGG, MP4, MOV, MKV, WEBM
      </span>
      <input
        type="file"
        className="hidden"
        accept=".mp3,.wav,.flac,.m4a,.ogg,.mp4,.mov,.mkv,.webm,audio/*,video/*"
        onChange={(event) => onChange(event.target.files?.[0] ?? null)}
      />
    </label>
  );
}

function Metric({ label, value }) {
  return (
    <div className="rounded-xl bg-[#171c26] p-4">
      <p className="text-xs tracking-wide text-[#8f9aaa] uppercase">{label}</p>
      <p className="mt-2 text-2xl font-semibold text-[#d4af37]">{value}</p>
    </div>
  );
}

function percent(value) {
  return `${(value * 100).toFixed(1)}%`;
}

export default function App() {
  const [original, setOriginal] = useState(null);
  const [imitator, setImitator] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const canAnalyze = Boolean(original && imitator && !loading);

  const scores = useMemo(() => {
    if (!result) return [];
    const comparison = result.comparison;
    return [
      ["Melodía", comparison.melody_similarity],
      ["Estabilidad", comparison.stability_similarity],
      ["Rango", comparison.range_similarity],
      ["Timbre", comparison.timbre.similarity],
    ];
  }, [result]);

  async function analyze() {
    if (!original || !imitator) return;

    setLoading(true);
    setError("");
    setResult(null);

    const body = new FormData();
    body.append("original", original);
    body.append("imitator", imitator);

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        body,
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || "No se pudo completar el análisis.");
      }
      setResult(data);
    } catch (err) {
      setError(err.message || "Error de conexión con el backend.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto min-h-screen max-w-6xl px-5 py-10">
      <header className="mb-10">
        <p className="text-sm tracking-[0.3em] text-[#d4af37] uppercase">Fase 6</p>
        <h1 className="mt-2 text-4xl font-bold text-[#d4af37]">Comparador Vocal PRO</h1>
        <p className="mt-3 max-w-2xl text-[#8f9aaa]">
          Sube el audio original y el del imitador. El backend analiza pitch, rango,
          estabilidad y timbre, y genera las imágenes de presentación.
        </p>
      </header>

      <section className="grid gap-4 md:grid-cols-2">
        <FileCard
          title="Original"
          file={original}
          onChange={setOriginal}
          accent="text-[#3295ff]"
        />
        <FileCard
          title="Imitador"
          file={imitator}
          onChange={setImitator}
          accent="text-[#ff4d5f]"
        />
      </section>

      <div className="mt-6 flex flex-wrap items-center gap-4">
        <button
          type="button"
          disabled={!canAnalyze}
          onClick={analyze}
          className="rounded-xl bg-[#d4af37] px-6 py-3 font-bold text-[#090b10] disabled:cursor-not-allowed disabled:opacity-40"
        >
          {loading ? "Analizando..." : "Analizar"}
        </button>
        {loading && (
          <p className="text-sm text-[#8f9aaa]">
            Puede tardar un poco según la duración del audio.
          </p>
        )}
      </div>

      {error && (
        <p className="mt-6 rounded-xl border border-[#ff4d5f]/40 bg-[#ff4d5f]/10 p-4 text-[#ff4d5f]">
          {error}
        </p>
      )}

      {result && (
        <section className="mt-10 space-y-8">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {scores.map(([label, value]) => (
              <Metric key={label} label={label} value={percent(value)} />
            ))}
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <article className="rounded-2xl bg-[#11151d] p-5">
              <h2 className="text-[#3295ff]">Original</h2>
              <p className="mt-3 text-lg">
                {result.original.low_note} → {result.original.high_note}
              </p>
              <p className="mt-1 text-sm text-[#8f9aaa]">
                {result.original.semitones.toFixed(2)} semitonos ·{" "}
                {result.original.octaves.toFixed(2)} octavas
              </p>
            </article>
            <article className="rounded-2xl bg-[#11151d] p-5">
              <h2 className="text-[#ff4d5f]">Imitador</h2>
              <p className="mt-3 text-lg">
                {result.imitator.low_note} → {result.imitator.high_note}
              </p>
              <p className="mt-1 text-sm text-[#8f9aaa]">
                {result.imitator.semitones.toFixed(2)} semitonos ·{" "}
                {result.imitator.octaves.toFixed(2)} octavas
              </p>
            </article>
          </div>

          <p className="rounded-2xl bg-[#11151d] p-5 text-[#f2f4f8]">
            {result.comparison.timbre.interpretation}
          </p>

          <div className="grid gap-4 md:grid-cols-2">
            {IMAGE_LABELS.map(([key, label]) => (
              <figure key={key} className="overflow-hidden rounded-2xl bg-[#11151d]">
                <figcaption className="px-4 pt-4 text-sm text-[#8f9aaa]">{label}</figcaption>
                <img
                  src={result.images[key]}
                  alt={label}
                  className="mt-2 w-full"
                />
              </figure>
            ))}
          </div>

          <pre className="overflow-auto rounded-2xl bg-[#11151d] p-5 text-sm leading-7 text-[#f2f4f8]">
            {result.summary.join("\n")}
          </pre>
        </section>
      )}
    </div>
  );
}
