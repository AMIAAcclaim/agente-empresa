import asyncio
import edge_tts
from google.genai import types

# Voces neuronales en español mexicano muy naturales:
# "es-MX-DaliaNeural" (Femenina) | "es-MX-JorgeNeural" (Masculina)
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

def procesar_charla_voz(client, audio_bytes, historial_chat, contexto_noticias=""):
    historial_texto = "\n".join(
        f"{'Usuario' if m['rol'] == 'user' else 'A.M.I.A.'}: {m['texto']}"
        for m in historial_chat[-6:]
    )

    prompt_sistema = (
        "Eres A.M.I.A., el asistente ejecutivo de voz de Acclaim Energy México. "
        "Hablas como en una llamada natural estilo ChatGPT: tono cercano, ágil, claro y profesional. "
        "REGLAS ESTRICTAS DE VOZ:\n"
        "1. Responde máximo en 2 o 3 oraciones cortas (45 palabras máx.) para que la conversación sea fluida.\n"
        "2. NO uses asteriscos, viñetas, símbolos, paréntesis ni URLs.\n"
        "3. Escribe siglas como se leen (ej. 'la CRE', 'CENACE', 'CFE').\n"
        "4. Si el usuario solo saluda o hace seguimiento de lo anterior, responde directo sin inventar noticias.\n"
        f"\nHISTORIAL RECIENTE:\n{historial_texto}\n"
        f"\nNOTICIAS ENCONTRADAS (si aplica):\n{contexto_noticias}\n"
        "\nEscucha el audio del usuario, responde con naturalidad y devuelve SOLO lo que vas a decir en voz alta."
    )

    modelos = ["gemini-2.5-flash", "gemini-2.0-flash"]
    for modelo in modelos:
        try:
            resp = client.models.generate_content(
                model=modelo,
                contents=[
                    prompt_sistema,
                    types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav")
                ],
                config=types.GenerateContentConfig(temperature=0.4)
            )
            respuesta_texto = resp.text.replace("*", "").replace("#", "").strip()
            audio_respuesta = texto_a_voz_rapida(respuesta_texto)
            return respuesta_texto, audio_respuesta
        except Exception:
            continue
    return "Disculpa, no alcancé a escucharte bien. ¿Me lo puedes repetir?", None
