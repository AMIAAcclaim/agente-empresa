import asyncio
import edge_tts
from google.genai import types

VOZ_ASISTENTE = "es-MX-DaliaNeural"

async def _generar_audio_async(texto, voz):
    comunicador = edge_tts.Communicate(texto, voz, rate="+6%")
    audio_bytes = b""
    async for chunk in comunicador.stream():
        if chunk["type"] == "audio":
            audio_bytes += chunk["data"]
    return audio_bytes

def texto_a_voz_rapida(texto):
    try:
        return asyncio.run(_generar_audio_async(texto, VOZ_ASISTENTE))
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(_generar_audio_async(texto, VOZ_ASISTENTE))

def procesar_audio_y_responder(client, tavily_client, audio_bytes, historial_chat, contexto_reporte=""):
    # 1. Transcribir primero lo que dijo el usuario para mostrarlo en pantalla
    pregunta_usuario = ""
    for mod in ["gemini-2.5-flash", "gemini-2.0-flash"]:
        try:
            t_resp = client.models.generate_content(
                model=mod,
                contents=[
                    "Transcribe exactamente lo que dice el usuario en español. Devuelve SOLO la frase transcrita sin comillas ni puntos extra.",
                    types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
                ]
            )
            pregunta_usuario = t_resp.text.strip()
            if pregunta_usuario:
                break
        except Exception:
            continue

    if not pregunta_usuario:
        return "", "No alcancé a escucharte bien. Intenta hablar más cerca del micrófono.", None

    # 2. Buscar noticias si pregunta por actualidad y no hay reporte abierto
    noticias_extra = ""
    palabras_busqueda = ["noticia", "hoy", "reciente", "cenace", "cfe", "cre", "sener", "tarifa", "mercado", "ley", "reforma", "acclaim", "qué pasa", "que pasa"]
    if any(p in pregunta_usuario.lower() for p in palabras_busqueda) and not contexto_reporte:
        try:
            res = tavily_client.search(
                query=f"{pregunta_usuario} sector eléctrico México",
                search_depth="basic",
                max_results=3
            )
            noticias_extra = "\n".join(f"- {r.get('title')}: {r.get('content')[:350]}" for r in res.get("results", []))
        except Exception:
            noticias_extra = ""

    historial_texto = "\n".join(
        f"{'Usuario' if m['rol'] == 'user' else 'A.M.I.A.'}: {m['texto']}"
        for m in historial_chat[-6:]
    )

    prompt_sistema = (
        "Eres A.M.I.A., el asistente ejecutivo de voz de Acclaim Energy México. "
        "Hablas como en una llamada natural estilo ChatGPT: tono cercano, ágil, claro y profesional.\n"
        "REGLAS DE VOZ: 1) Responde en máximo 2 o 3 oraciones cortas (45 palabras máx.). "
        "2) NO uses asteriscos, viñetas, símbolos ni URLs. "
        "3) Escribe siglas como se pronuncian (ej. 'la CRE', 'CENACE', 'CFE').\n"
        f"\nHISTORIAL:\n{historial_texto}\n"
        f"\nREPORTE EN PANTALLA:\n{contexto_reporte}\n"
        f"\nNOTICIAS ENCONTRADAS:\n{noticias_extra}\n"
        f"\nPREGUNTA: {pregunta_usuario}\n"
        "Devuelve SOLO lo que vas a decir en voz alta."
    )

    for modelo in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite"]:
        try:
            resp = client.models.generate_content(
                model=modelo,
                contents=prompt_sistema,
                config=types.GenerateContentConfig(temperature=0.35)
            )
            respuesta_texto = resp.text.replace("*", "").replace("#", "").strip()
            audio_respuesta = texto_a_voz_rapida(respuesta_texto)
            return pregunta_usuario, respuesta_texto, audio_respuesta
        except Exception:
            continue

    return pregunta_usuario, "Tuve un problema al procesar tu consulta. ¿Me la repites?", None
