# Comparador Vocal PRO — Fase 6

Proyecto reconstruido desde cero para el análisis de voces como contenido para TikTok/YouTube.

## Qué hace

- Compara audio original vs imitador.
- Acepta MP3, WAV, FLAC, M4A, OGG.
- Solo acepta archivos de audio; no admite archivos de video.
- Para reducir sesgos, usa ambas grabaciones a capela: solo voz, sin acompañamiento instrumental ni efectos.
- Detecta pitch/F0 mediante `librosa.pyin`.
- Calcula rango vocal en semitonos y octavas.
- Muestra nota mínima y máxima.
- Compara contorno melódico.
- Compara estabilidad.
- Compara rango.
- Compara timbre mediante balance espectral/centroide.
- Indica si el imitador es relativamente más brillante, más oscuro/grueso o cercano al original.
- Genera espectrogramas.
- Genera gráfico de pitch.
- Genera gráfico de rango vocal.
- Genera gráfico de timbre.
- Genera resumen global.
- Exporta TXT y JSON.
- Incluye **Espectrograma en vivo** mientras reproduce el audio del imitador.

## Fase 6: modo presentación

La carpeta `output/` genera imágenes numeradas para poder convertir el análisis en una pieza de contenido:

1. Espectrograma Original
2. Espectrograma Imitador
3. Pitch Original vs Imitador
4. Rango Vocal
5. Timbre Relativo
6. Resumen Global

La idea es que puedas mostrar estos gráficos en edición vertical para TikTok/Shorts y usar el análisis completo en YouTube.

## Instalación

### Backend

```bash
pip install -r requirements.txt
```

### Frontend web

```bash
cd frontend
npm ci
npm run build
cd ..
```

El servidor usa el `ffmpeg.exe` incluido en Windows. En otros sistemas, instala
FFmpeg y asegúrate de que `ffmpeg` esté en `PATH`, o define `FFMPEG_PATH` con
la ruta al ejecutable.

## Ejecutar la aplicación web

```bash
python server.py
```

Abre <http://127.0.0.1:8000>. El servidor entrega la interfaz compilada desde
`frontend/dist` y expone la API en el mismo origen. Para desarrollo, ejecuta el
backend con `python server.py` y, en otra terminal, `cd frontend && npm run dev`;
Vite redirigirá `/api` al backend.

El análisis se procesa en segundo plano para evitar que las solicitudes largas
venzan en el proxy del hosting. La web consulta el estado del trabajo hasta que
el informe está listo. En la web se analizan como máximo los primeros 20
segundos de cada audio; para analizar grabaciones completas, se recomienda usar
la aplicación de escritorio.

En un servicio de hosting, construye primero el frontend y luego inicia el
backend con:

```bash
uvicorn server:app --host 0.0.0.0 --port $PORT
```

El servidor también acepta `HOST` (por defecto `127.0.0.1`), `PORT` (por defecto
`8000`), `RELOAD=true` para desarrollo y `MAX_UPLOAD_BYTES` (por defecto 100 MiB
por archivo). El audio subido se elimina después de cargarlo para análisis;
los resultados gráficos y exportaciones se guardan en `output/web` y caducan
tras 24 horas (`JOB_RETENTION_SECONDS`).

### Desplegar la web con Docker

```bash
docker build -t comparador-vocal-pro .
docker run --rm -p 8000:8000 comparador-vocal-pro
```

La imagen instala FFmpeg para Linux y construye el frontend junto con la API.
El directorio `output/` del contenedor es temporal, salvo que el hosting monte
un volumen persistente.

### Desplegar en Render

El archivo `render.yaml` configura un servicio web Docker en el plan gratuito,
con comprobación de salud y despliegue automático. En Render, crea un **Blueprint**
y conecta este repositorio; Render leerá el archivo y mostrará el servicio antes
de desplegarlo. En el plan gratuito los resultados locales pueden perderse al
reiniciar el contenedor. Los análisis caducan a las 24 horas; configura
`JOB_RETENTION_SECONDS` para cambiar ese plazo.

## Ejecutar la aplicación de escritorio

```bash
python main.py
```

### Crear el ejecutable para Windows

```powershell
python -m pip install -r requirements-build.txt
.\build_desktop.ps1
```

El archivo resultante será `dist/ComparadorVocalPRO.exe`. Si `ffmpeg.exe` está
junto al código al construir, se incluirá en el ejecutable. El ejecutable puede
ser grande; publícalo como archivo de un GitHub
Release, no dentro del código fuente. El workflow
`.github/workflows/release-desktop.yml` lo construye y crea el Release al subir
un tag como `v1.0.0`:

```bash
git tag v1.0.0
git push origin v1.0.0
```

El ejecutable guarda sus resultados en
`%LOCALAPPDATA%\ComparadorVocalPRO\output`, para que no se pierdan al cerrar
la aplicación ni dependa de permisos de escritura en la carpeta donde se instaló.

También se puede ejecutar manualmente desde la pestaña **Actions** de GitHub.

## Nota importante

Los porcentajes son **similitudes técnicas relativas entre grabaciones**, no una medición absoluta de "qué tan idéntica" es una voz humana.

El timbre ya no usa un coseno de MFCC que podía terminar artificialmente en 50%. Ahora se compara el centroide espectral del imitador contra el original y se conserva la dirección:

- ratio > 1 → relativamente más brillante
- ratio < 1 → relativamente más oscuro/grueso
- ratio ≈ 1 → balance espectral cercano
