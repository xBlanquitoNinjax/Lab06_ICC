from flask import Flask, render_template, request, send_file, redirect, url_for
import yt_dlp
import os
import random

app = Flask(__name__)

# Configuración para las descargas
DOWNLOAD_FOLDER = 'downloads'
if not os.path.exists(DOWNLOAD_FOLDER):
    os.makedirs(DOWNLOAD_FOLDER)

def get_user_agent():
    """Generar un User-Agent aleatorio para evitar bloqueos"""
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:89.0) Gecko/20100101 Firefox/89.0'
    ]
    return random.choice(user_agents)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/procesar_descarga', methods=['POST'])
def procesar_descarga():
    url = request.form['url']
    
    try:
        # Configuración base de yt-dlp
        ydl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(title).100s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'http_headers': {
                'User-Agent': get_user_agent(),
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            },
        }
        
        # Configuración específica por plataforma
        if 'youtube.com' in url or 'youtu.be' in url:
            ydl_opts['format'] = 'best[height<=720]'  # YouTube: calidad limitada
            ydl_opts['extractaudio'] = False
            ydl_opts['noplaylist'] = True
            
        elif 'instagram.com' in url:
            # Instagram: formato más compatible, sin restricciones específicas
            ydl_opts['format'] = 'best'
            ydl_opts['extractaudio'] = False
            
        elif 'tiktok.com' in url:
            ydl_opts['format'] = 'best'
            ydl_opts['extractor_args'] = {
                'tiktok': {
                    'device_id': 'random',
                    'random_device_id': True
                }
            }
        else:
            # Para otras plataformas, usar formato por defecto
            ydl_opts['format'] = 'best'
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Obtener información del video
            info = ydl.extract_info(url, download=False)
            titulo = info.get('title', 'video')
            
            # Descargar el video
            ydl.download([url])
            
            # Encontrar el archivo descargado
            archivo_descargado = None
            for archivo in os.listdir(DOWNLOAD_FOLDER):
                # Buscar archivos de video
                if any(archivo.lower().endswith(ext) for ext in ['.mp4', '.webm', '.mkv', '.flv', '.avi', '.mov']):
                    archivo_descargado = archivo
                    break
            
            if archivo_descargado:
                return render_template('index.html', 
                                     success=f'✅ Video descargado exitosamente: {titulo[:50]}...',
                                     archivo=archivo_descargado)
            else:
                # Si no encuentra por extensión, tomar el último archivo modificado
                archivos = [f for f in os.listdir(DOWNLOAD_FOLDER) if os.path.isfile(os.path.join(DOWNLOAD_FOLDER, f))]
                if archivos:
                    archivos.sort(key=lambda x: os.path.getmtime(os.path.join(DOWNLOAD_FOLDER, x)))
                    archivo_descargado = archivos[-1]
                    return render_template('index.html', 
                                         success=f'✅ Video descargado exitosamente!',
                                         archivo=archivo_descargado)
                else:
                    return render_template('index.html', 
                                         error='❌ Error: No se pudo encontrar el archivo descargado')
    
    except Exception as e:
        error_message = f'❌ Error al descargar: {str(e)}'
        
        # Mensajes más amigables para errores comunes
        if "Private video" in str(e):
            error_message = "❌ Error: El video es privado o no está disponible"
        elif "Unsupported URL" in str(e):
            error_message = "❌ Error: URL no soportada o inválida"
        elif "Video unavailable" in str(e):
            error_message = "❌ Error: El video no está disponible"
        elif "sigi state" in str(e):
            error_message = "❌ Error de TikTok: Intenta con otro video"
        elif "Sign in to confirm you're not a bot" in str(e):
            error_message = "❌ Error: La plataforma requiere verificación. Intenta más tarde."
        elif "HTTP Error 403" in str(e):
            error_message = "❌ Error 403: Acceso denegado. Intenta con otro video."
        elif "This video is unavailable" in str(e):
            error_message = "❌ Error: El video no está disponible en tu país o ha sido eliminado"
        elif "Requested format is not available" in str(e):
            error_message = "❌ Error: El formato no está disponible. Intentando con formato alternativo..."
            # Reintentar con formato diferente
            return reintentar_descarga(url)
        
        return render_template('index.html', error=error_message)

def reintentar_descarga(url):
    """Reintentar descarga con configuración alternativa"""
    try:
        ydl_opts = {
            'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(id)s.%(ext)s'),
            'format': 'worst',  # Intentar con el peor formato (más compatible)
            'quiet': True,
            'no_warnings': True,
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            titulo = info.get('title', 'video')
            
            ydl.download([url])
            
            # Buscar archivo descargado
            for archivo in os.listdir(DOWNLOAD_FOLDER):
                if any(archivo.lower().endswith(ext) for ext in ['.mp4', '.webm', '.mkv']):
                    return render_template('index.html', 
                                         success=f'✅ Video descargado (formato alternativo): {titulo[:50]}...',
                                         archivo=archivo)
            
            return render_template('index.html', 
                                 error='❌ Error: No se pudo descargar incluso con formato alternativo')
    
    except Exception as e:
        return render_template('index.html', 
                             error=f'❌ Error en reintento: {str(e)}')

@app.route('/descargar_archivo/<nombre_archivo>')
def descargar_archivo(nombre_archivo):
    try:
        ruta_archivo = os.path.join(DOWNLOAD_FOLDER, nombre_archivo)
        return send_file(ruta_archivo, as_attachment=True)
    except Exception as e:
        return f"Error al descargar el archivo: {str(e)}"

@app.route('/limpiar_descargas')
def limpiar_descargas():
    try:
        for archivo in os.listdir(DOWNLOAD_FOLDER):
            ruta_archivo = os.path.join(DOWNLOAD_FOLDER, archivo)
            if os.path.isfile(ruta_archivo):
                os.remove(ruta_archivo)
        return redirect('/')
    except Exception as e:
        return f"Error al limpiar descargas: {str(e)}"

if __name__ == '__main__':
    app.run(debug=True)