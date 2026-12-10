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

def responder_pregunta_voz(client, tavily_client, pregunta_usuario, historial_chat, contexto_reporte=""):
    historial_texto = "\n".join(
        f"{'Usuario' if m['rol'] == 'user' else 'A.M.I.A.'}: {m['texto']}"
        for m in historial_chat[-6:]
    )

    # Si el usuario pide noticias o datos actuales y no hay reporte abierto, busca rápido en Tavily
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

    prompt_sistema = (
        "Eres A.M.I.A., el asistente ejecutivo de voz de Acclaim Energy México. "
        "Hablas como en una llamada natural estilo ChatGPT: tono cercano, ágil, claro y profesional.\n"
        "REGLAS ESTRICTAS DE VOZ:\n"
        "1. Responde máximo en 2 o 3 oraciones cortas (45 palabras máx.) para que sea fluido.\n"
        "2. NO uses asteriscos, viñetas, símbolos, paréntesis ni URLs.\n"
        "3. Escribe siglas como se pronuncian (ej. 'la CRE', 'CENACE', 'CFE').\n"
        f"\nHISTORIAL RECIENTE:\n{historial_texto}\n"
        f"\nCONTEXTO DEL REPORTE EN PANTALLA:\n{contexto_reporte}\n"
        f"\nNOTICIAS RECIENTES ENCONTRADAS:\n{noticias_extra}\n"
        f"\nPREGUNTA DEL USUARIO: {pregunta_usuario}\n"
        "Responde directo con naturalidad y devuelve SOLO lo que vas a decir en voz alta."
    )

    modelos = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite"]
    for modelo in modelos:
        try:
            resp = client.models.generate_content(
                model=modelo,
                contents=prompt_sistema,
                config=types.GenerateContentConfig(temperature=0.35)
            )
            respuesta_texto = resp.text.replace("*", "").replace("#", "").strip()
            audio_respuesta = texto_a_voz_rapida(respuesta_texto)
            return respuesta_texto, audio_respuesta
        except Exception:
            continue
    return "Disculpa, tuve un problema al procesar tu consulta. ¿Me la puedes repetir?", None
