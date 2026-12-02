import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from google import genai
from google.genai import types
from tavily import TavilyClient
from docx import Document
from docx.shared import RGBColor, Pt

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={'timeout': 30000})
tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])

EMPRESA = "Acclaim Energy"
VOCERA = "María José Treviño"

DOMINIOS_EXCLUIDOS = [
    "acclaimenergy.com", "acclaimenergy.com.mx",
    "://acclaimenergy.com", "://acclaimenergy.com.mx"
]

SITIOS_PRIORITARIOS = [
    "energiaadebate.com", "globalenergy.mx", "energymagazine.mx",
    "e-management.mx", "electrica.mx", "energiahoy.com",
    "eleconomista.com.mx", "eluniversal.com.mx", "forbes.com.mx",
    "businessmexico.com.mx", "mexicoxport.com", "asolmex.org",
    "amdee.org", "elfinanciero.com.mx", "milenio.com", "expansion.mx",
    "cenace.gob.mx", "gob.mx", "cfe.mx", "cofece.mx"
]

ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
fecha_hoy = ahora_mx.strftime("%d/%m/%Y")
hace_7_dias = (ahora_mx - timedelta(days=7)).strftime("%d/%m/%Y")
anio_mes = ahora_mx.strftime("%Y %B")

def recolectar_fuentes():
    consultas = [
        f"{EMPRESA} Mexico Latinoamerica {anio_mes}",
        f"{VOCERA} Acclaim Energy {anio_mes}",
        f"sector electrico energia Mexico SENER CNE CRE CENACE CFE {anio_mes}"
    ]
    resultados = []
    # 1. Prioridad en tus 25 medios especializados y portales oficiales (últimos 7 días)
    for q in consultas:
        res_p = tavily.search(
            query=q,
            search_depth="advanced",
            days=7,
            max_results=6,
            include_domains=SITIOS_PRIORITARIOS,
            exclude_domains=DOMINIOS_EXCLUIDOS
        )
        resultados.extend(res_p.get('results', []))

    # 2. Respaldo en medios externos confiables generales (últimos 7 días)
    for q in consultas:
        res_g = tavily.search(
            query=q,
            search_depth="advanced",
            days=7,
            max_results=4,
            exclude_domains=DOMINIOS_EXCLUIDOS
        )
        resultados.extend(res_g.get('results', []))

    vistas, limpias = set(), []
    for r in resultados:
        if r['url'] not in vistas and r.get('score', 0) >= 0.25:
            vistas.add(r['url'])
            limpias.append(f"TÍTULO: {r['title']}\nURL: {r['url']}\nCONTENIDO: {r['content'][:1200]}")
    return limpias

def generar_texto_reporte(fuentes):
    contexto = ("\n\n" + "=" * 20 + "\n\n").join(fuentes)
    prompt = f"""Eres analista senior de inteligencia corporativa y energética en México.
Fecha exacta de emisión del reporte: {fecha_hoy} (Periodo cubierto: del {hace_7_dias} al {fecha_hoy}).

Redacta un reporte ejecutivo semanal basado ÚNICAMENTE en las fuentes verídicas y recientes proporcionadas abajo.

ESTRUCTURA OBLIGATORIA PARA CADA HALLAZGO (NO TE SALGAS DE ESTE FORMATO):
Divide el reporte en dos grandes secciones:
I. PRESENCIA DE ACCLAIM ENERGY Y MARÍA JOSÉ TREVIÑO
II. TEMAS EN TENDENCIA DEL SECTOR ELÉCTRICO Y REGULACIÓN (MÉXICO / LATAM)

Dentro de cada sección, presenta cada noticia o tendencia exactamente así:
TEMA: [Título corto con la idea principal o tendencia]
RESUMEN: [Explicación clara y directa de 3 a 4 líneas con datos verídicos, organismo involucrado y fecha de publicación si aparece en la fuente]
FUENTE: [Nombre del Medio u Organismo] | [URL completa exacta]

REGLAS ESTRICTAS:
1. PROHIBIDO esconder los links dentro del párrafo; colócalos ÚNICAMENTE en la línea "FUENTE:" con la URL completa visible para que sea imposible perderla de vista.
2. VIGENCIA Y VERACIDAD: Incluye solo hechos recientes vigentes alrededor de {fecha_hoy}. No inventes cifras, fechas ni enlaces. Si en alguna sección no hubo menciones esta semana, indícalo con claridad sin rellenar.

FUENTES RECOPILADAS:
{contexto}"""

    for modelo in ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]:
        try:
            resp = client.models.generate_content(
                model=modelo,
                contents=prompt,
                config=types.GenerateContentConfig(temperature=0.1)
            )
            return resp.text
        except Exception as err:
            ultimo = err
    raise ultimo

def guardar_word(texto_reporte):
    doc = Document()
    titulo = doc.add_heading(f"Reporte Semanal de Inteligencia Energética - {EMPRESA}", 0)
    titulo.runs[0].font.color.rgb = RGBColor(191, 13, 62) # Pantone 193 Acclaim Energy

    sub = doc.add_paragraph(f"Fecha de generación: {fecha_hoy} | Vigencia: {hace_7_dias} al {fecha_hoy}")
    sub.runs[0].font.color.rgb = RGBColor(117, 120, 123) # Cool Gray 9
    doc.add_paragraph("_" * 65)

    for linea in texto_reporte.split("\n"):
        linea_limpia = linea.strip()
        if not linea_limpia:
            continue
        if linea_limpia.startswith("I.") or linea_limpia.startswith("II."):
            h = doc.add_heading(linea_limpia, level=1)
            h.runs[0].font.color.rgb = RGBColor(191, 13, 62)
        elif linea_limpia.startswith("TEMA:"):
            p = doc.add_paragraph()
            run = p.add_run(linea_limpia.replace("TEMA:", "").strip())
            run.bold = True
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(30, 35, 40)
        elif linea_limpia.startswith("FUENTE:"):
            p = doc.add_paragraph()
            run = p.add_run(linea_limpia)
            run.bold = True
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(15, 82, 186) # Azul enlace visible
            doc.add_paragraph("") # Espacio separador entre noticias
        else:
            p = doc.add_paragraph(linea_limpia.replace("RESUMEN:", "").strip())
            p.runs[0].font.size = Pt(10.5)

    nombre_archivo = f"Reporte_Acclaim_Energy_{ahora_mx.strftime('%Y-%m-%d')}.docx"
    doc.save(nombre_archivo)
    return nombre_archivo

if __name__ == "__main__":
    fuentes = recolectar_fuentes()
    if not fuentes:
        texto = f"No se encontraron publicaciones verificables en medios externos entre el {hace_7_dias} y el {fecha_hoy}."
    else:
        texto = generar_texto_reporte(fuentes)
    archivo_generado = guardar_word(texto)
    print(f"Reporte generado exitosamente: {archivo_generado}")
