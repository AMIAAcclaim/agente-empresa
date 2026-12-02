import os
import re
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from google import genai
from google.genai import types
from tavily import TavilyClient
import docx
from docx import Document
from docx.shared import RGBColor, Pt
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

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

ahora_mty = datetime.now(ZoneInfo("America/Monterrey"))
fecha_hoy = ahora_mty.strftime("%d/%m/%Y")
hace_7_dias = (ahora_mty - timedelta(days=7)).strftime("%d/%m/%Y")
anio_mes = ahora_mty.strftime("%Y %B")

def agregar_hipervinculo_word(parrafo, url, texto_visible):
    part = parrafo.part
    r_id = part.relate_to(url, docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), r_id)
    new_run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    c = OxmlElement('w:color')
    c.set(qn('w:val'), '0F52BA')
    rPr.append(c)
    u = OxmlElement('w:u')
    u.set(qn('w:val'), 'single')
    rPr.append(u)
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), '20')
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement('w:t')
    t.text = texto_visible
    new_run.append(t)
    hyperlink.append(new_run)
    parrafo._p.append(hyperlink)

def recolectar_fuentes():
    consultas = [
        f"{EMPRESA} Mexico Latinoamerica {anio_mes}",
        f"{VOCERA} Acclaim Energy {anio_mes}",
        f"sector electrico energia Mexico SENER CNE CRE CENACE CFE {anio_mes}"
    ]
    resultados = []
    for q in consultas:
        res_p = tavily.search(query=q, search_depth="advanced", days=7, max_results=6, include_domains=SITIOS_PRIORITARIOS, exclude_domains=DOMINIOS_EXCLUIDOS)
        resultados.extend(res_p.get('results', []))
    for q in consultas:
        res_g = tavily.search(query=q, search_depth="advanced", days=7, max_results=4, exclude_domains=DOMINIOS_EXCLUIDOS)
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
Fecha de emisión: {fecha_hoy} - 07:00 AM (Periodo: {hace_7_dias} al {fecha_hoy}).
Redacta un reporte ejecutivo semanal basado ÚNICAMENTE en estas fuentes verídicas y recientes.

FORMATO OBLIGATORIO:
Divide en dos secciones:
I. PRESENCIA DE ACCLAIM ENERGY Y MARÍA JOSÉ TREVIÑO
II. TEMAS EN TENDENCIA DEL SECTOR ELÉCTRICO Y REGULACIÓN (MÉXICO / LATAM)

Para cada hallazgo usa exactamente estas 3 líneas:
TEMA: [Idea principal o tendencia]
RESUMEN: [Resumen ejecutivo verídico de 3 a 4 líneas con datos, organismo y fecha de publicación]
FUENTE: [Nombre del Medio u Organismo] | [URL completa exacta empezando con https://]

REGLAS: 1) No pongas links dentro de RESUMEN, pon la URL completa únicamente en FUENTE:. 2) No inventes datos ni URLs.
FUENTES:\n{contexto}"""

    for modelo in ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]:
        try:
            resp = client.models.generate_content(model=modelo, contents=prompt, config=types.GenerateContentConfig(temperature=0.1))
            return resp.text
        except Exception as err:
            ultimo = err
    raise ultimo

def guardar_word(texto_reporte):
    doc = Document()
    titulo = doc.add_heading(f"Reporte Semanal de Inteligencia Energética - {EMPRESA}", 0)
    titulo.runs[0].font.color.rgb = RGBColor(191, 13, 62)
    sub = doc.add_paragraph(f"Entrega semanal (Lunes 07:00 AM MTY): {fecha_hoy} | Vigencia: {hace_7_dias} al {fecha_hoy}")
    sub.runs[0].font.color.rgb = RGBColor(117, 120, 123)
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
            contenido_fuente = linea_limpia.replace("FUENTE:", "").strip()
            match_url = re.search(r'(https?://\S+)', contenido_fuente)
            if match_url:
                url_real = match_url.group(1).rstrip(').,;')
                nombre_medio = contenido_fuente.replace(url_real, "").replace("|", "").strip()
                r_label = p.add_run(f"FUENTE: {nombre_medio} — ")
                r_label.bold = True
                r_label.font.size = Pt(10)
                agregar_hipervinculo_word(p, url_real, url_real)
            else:
                r_label = p.add_run(linea_limpia)
                r_label.bold = True
            doc.add_paragraph("")
        else:
            p = doc.add_paragraph(linea_limpia.replace("RESUMEN:", "").strip())
            p.runs[0].font.size = Pt(10.5)

    nombre_archivo = f"Reporte_Acclaim_Energy_{ahora_mty.strftime('%Y-%m-%d')}.docx"
    doc.save(nombre_archivo)
    return nombre_archivo

def enviar_correo(nombre_archivo):
    remitente = os.environ["GMAIL_USER"]
    password = os.environ["GMAIL_APP_PASSWORD"]
    destinatarios = [d.strip() for d in os.environ["CORREO_DESTINO"].split(",") if d.strip()]

    msg = EmailMessage()
    msg["Subject"] = f"Reporte Semanal de Inteligencia Energética - {EMPRESA} ({fecha_hoy})"
    msg["From"] = remitente
    msg["To"] = ", ".join(destinatarios)
    msg.set_content(f"Buen día,\n\nSe adjunta el reporte semanal automatizado de inteligencia corporativa y tendencias del sector eléctrico correspondiente al periodo del {hace_7_dias} al {fecha_hoy}.\n\nSaludos,\nAcclaim Energy IA Agent")

    with open(nombre_archivo, "rb") as f:
        msg.add_attachment(f.read(), maintype="application", subtype="vnd.openxmlformats-officedocument.wordprocessingml.document", filename=nombre_archivo)

    with smtplib.SMTP_SSL("://gmail.com", 465) as smtp:
        smtp.login(remitente, password)
        smtp.send_message(msg)
    print(f"Correo enviado exitosamente a: {', '.join(destinatarios)}")

if __name__ == "__main__":
    fuentes = recolectar_fuentes()
    texto = f"No se encontraron publicaciones verificables entre el {hace_7_dias} y el {fecha_hoy}." if not fuentes else generar_texto_reporte(fuentes)
    archivo = guardar_word(texto)
    enviar_correo(archivo)
