import yt_dlp
import os


def descargar_audio_youtube(url, carpeta_salida="output"):
    # Creamos la carpeta si no existe
    os.makedirs(carpeta_salida, exist_ok=True)

    # Configuración de yt-dlp
    opciones = {
        'format': 'bestaudio/best',  # Descarga la mejor calidad de audio
        'outtmpl': os.path.join(carpeta_salida, '%(title)s.%(ext)s'),  # Nombre del archivo
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',  # Calidad del MP3 (192 kbps es estándar)
        }],
        'quiet': False,  # Cambia a True si no quieres ver el texto en la consola
    }

    try:
        print(f"Iniciando descarga de: {url}")
        with yt_dlp.YoutubeDL(opciones) as ydl:
            ydl.download([url])
        print("¡Descarga y conversión a MP3 completada con éxito!")
    except Exception as e:
        print(f"Ocurrió un error: {e}")


# --- PRUEBA DEL SCRIPT ---
if __name__ == "__main__":
    link = input("Pega el link de YouTube: ")
    descargar_audio_youtube(link)