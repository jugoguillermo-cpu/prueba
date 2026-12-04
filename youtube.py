# ============================================================
# Generador de M3U con streams EN VIVO de YouTube (SIN API KEY)
# Actualización automática cada 1 hora
# ============================================================
import datetime
import os
import time
from urllib.parse import quote_plus
import yt_dlp

# ------------------------- CONFIGURACIÓN -------------------------
CATEGORIAS_ELEGIDAS = ["futbol", "noticias", "deportes", "musica", "series", "peliculas"]
CONSULTA_LIBRE = ""            # Ej: "festivales argentina" (ignora las categorías)
SUFIJO_PAIS = "argentina"      # Se agrega a cada búsqueda
REGION = "AR"                  # "AR", "MX", "ES", "CO", "CL"...
MAX_POR_CATEGORIA = 10
ARCHIVO_M3U = "lista2.m3u"
INTERVALO_MINUTOS = 60         # <--- Configurado a 1 hora (60 minutos)
# -----------------------------------------------------------------

CATEGORIAS = {
    "futbol": [
        "fútbol en vivo",
        "partido en vivo hoy",
        "liga profesional argentina en vivo",
        "copa libertadores sudamericana en vivo",
        "relato partido en vivo radio",
    ],
    "noticias": "noticias en vivo",
    "deportes": "deportes en vivo",
    "festivales": "festivales en vivo",
    "peliculas": "películas completas en español en vivo",
    "musica": "música en vivo radio 24/7",
    "series": "series en español en vivo 24/7",
    "dibujos": "dibujos animados en español en vivo 24/7",
    "documentales": "documentales en español en vivo",
    "humor": "comedia humor en vivo 24/7",
    "telenovelas": "telenovelas en español en vivo",
    "podcast": "charla podcast en vivo en español",
}

FUTBOL_PALABRAS = [
    "fútbol", "futbol", "partido", "liga profesional", "libertadores",
    "sudamericana", "champions", "premier league", "laliga", "la liga",
    "serie a", "bundesliga", "selección", "eliminatorias", "mundial",
    "copa argentina", "primera nacional", "river plate", "boca juniors",
    "racing club", "independiente", "san lorenzo", "gol ", "goles",
    "relato", "en la cancha",
]

def es_futbol(texto):
    t = f" {texto.lower()} "
    return any(p in t for p in FUTBOL_PALABRAS)

FILTRO_EN_VIVO = "EgJAAQ%3D%3D"

opts_busqueda = {
    "quiet": True,
    "no_warnings": True,
    "extract_flat": True,
    "skip_download": True,
}

# Opciones con soporte para cookies locales (necesario para la nube)
opts_extraccion = {
    "quiet": True,
    "no_warnings": True,
    "format": "best",
    "skip_download": True,
    "cookiefile": "cookies.txt",  # Archivo de cookies para evitar el bloqueo de YouTube
    "extractor_args": {"youtube": {"player_client": ["android", "ios"]}},
}

def buscar_ids_en_vivo(consulta, region="", maximo=10):
    url = (
        f"https://www.youtube.com/results?search_query={quote_plus(consulta)}"
        f"&sp={FILTRO_EN_VIVO}&hl=es"
    )
    if region:
        url += f"&gl={region.upper()}"
    opts = dict(opts_busqueda, playlistend=maximo)
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    ids = []
    for e in (info or {}).get("entries", []) or []:
        if e and e.get("id") and e.get("live_status") in (None, "is_live"):
            ids.append(e["id"])
    return ids[:maximo]

def limpiar(texto):
    return " ".join(str(texto).replace('"', "'").replace(",", " ").split())

def generar_lista():
    print(f"\n🔄 [{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] Generando lista2.m3u...")
    if CONSULTA_LIBRE.strip():
        busquedas = {"búsqueda": [CONSULTA_LIBRE.strip()]}
    else:
        elegidas = CATEGORIAS_ELEGIDAS or list(CATEGORIAS.keys())
        busquedas = {}
        for c in elegidas:
            if c not in CATEGORIAS:
                continue
            qs = CATEGORIAS[c]
            qs = [qs] if isinstance(qs, str) else qs
            busquedas[c] = [f"{q} {SUFIJO_PAIS}".strip() for q in qs]

    lineas = [
        "#EXTM3U",
        f"# Generado el: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}",
        "",
    ]
    total = 0
    vistos = set()

    with yt_dlp.YoutubeDL(opts_extraccion) as ydl_ext:
        for categoria, consultas in busquedas.items():
            ids = []
            for consulta in consultas:
                try:
                    for i in buscar_ids_en_vivo(consulta, REGION, MAX_POR_CATEGORIA):
                        if i not in ids:
                            ids.append(i)
                except Exception:
                    pass
            ids = ids[: MAX_POR_CATEGORIA * (2 if categoria == "futbol" else 1)]

            for vid in ids:
                if vid in vistos:
                    continue
                vistos.add(vid)
                try:
                    info = ydl_ext.extract_info(
                        f"https://www.youtube.com/watch?v={vid}", download=False
                    )
                except Exception:
                    continue

                if not info or not info.get("is_live") or not info.get("url"):
                    continue

                titulo = limpiar(info.get("title", "Sin título"))
                canal = limpiar(info.get("uploader") or info.get("channel") or "Canal")
                thumbs = info.get("thumbnails") or []
                logo = thumbs[-1]["url"] if thumbs else (info.get("thumbnail") or "")

                grupo = "Fútbol" if (categoria == "futbol" or es_futbol(titulo)) else categoria.capitalize()
                attr = f'tvg-name="{canal}" group-title="{grupo}"'
                if logo:
                    attr += f' tvg-logo="{logo}"'
                lineas.append(f"#EXTINF:-1 {attr},{titulo} [{canal}]")
                lineas.append(info["url"])
                lineas.append("")
                total += 1

    with open(ARCHIVO_M3U, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n")

    print(f"✨ ¡Listo! {total} canales guardados en {ARCHIVO_M3U}")

# --------------------------- BUCLE LOCAL ---------------------------
if __name__ == "__main__":
    print(f"🚀 Iniciando automatización local. Se actualizará cada {INTERVALO_MINUTOS} minutos.")
    while True:
        try:
            generar_lista()
        except Exception as e:
            print(f"❌ Error en el ciclo: {e}")
        
        print(f"⏳ Esperando {INTERVALO_MINUTOS} minutos para la próxima ejecución...\n")
        time.sleep(INTERVALO_MINUTOS * 60)
