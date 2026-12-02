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
DOMINIOS_EXCLUIDOS = ["acclaimenergy.com", "acclaimenergy.com.mx", "://acclaimenergy.com", "://acclaimenergy.com.mx"]
SITIOS_PRIORITARIOS = [
    "energiaadebate.com", "globalenergy.mx", "energymagazine.mx", "e-management.mx",
    "electrica.mx", "energiahoy.com", "eleconomista.com.mx", "eluniversal.com.mx",
    "forbes.com.mx", "businessmexico.com.mx", "mexicoxport.com", "asolmex.org",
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
    for tag, val in [('w:color', '0F52BA'), ('w:u', 'single'), ('w:sz', '20')]:
        el = OxmlElement(tag)
        el.set(qn('w:val'), val)
        rPr.append(el)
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
        resultados.extend(tavily.search(query=q, search_depth="advanced", days=7, max_results=6, include_domains=SITIOS_PRIORITARIOS, exclude_domains=DOMINIOS_EXCLUIDOS).get('results', []))
        resultados.extend(tavily.search(query=q, search_depth="advanced", days=7, max_results=4, exclude_domains=DOMINIOS_EXCLUIDOS).get('results', []))
    vistas, limpias = set(), []
    for r in resultados:
        if r['url'] not in vistas and r.get('score', 0) >= 0.25:
            vistas.add(r['url'])
            limpias.append(f"TÍTULO: {r['title']}\nURL: {r['url']}\nCONTENIDO: {r['content'][:1200]}")
    return limpias

def generar_texto_reporte(fuentes):
    contexto = ("\n\n" + "=" * 20 + "\n\n").join(fuentes)
    prompt = f"Eres analista senior de inteligencia corporativa y energética en México. Fecha: {fecha_hoy} (Periodo: {hace_7_dias} al {fecha_hoy}). Redacta un reporte semanal basado ÚNICAMENTE en estas fuentes.\nFORMATO OBLIGATORIO:\nI. PRESENCIA DE ACCLAIM ENERGY Y MARÍA JOSÉ TREVIÑO\nII. TEMAS EN TENDENCIA DEL SECTOR ELÉCTRICO Y REGULACIÓN (MÉXICO / LATAM)\nUsa exactamente estas 3 líneas por hallazgo:\nTEMA: [Idea principal]\nRESUMEN: [Resumen verídico de 3-4 líneas con fecha]\nFUENTE: [Nombre del Medio] | [URL completa https://...]\nNo pongas links en RESUMEN.\nFUENTES:\n{contexto}"
    for modelo in ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]:
        try:
            return client.models.generate_content(model=modelo, contents=prompt, config=types.GenerateContentConfig(temperature=0.1)).text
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
        l = linea.strip()
        if not l:
            continue
        if l.startswith("I.") or l.startswith("II."):
            h = doc.add_heading(l, level=1)
            h.runs[0].font.color.rgb = RGBColor(191, 13, 62)
        elif l.startswith("TEMA:"):
            p = doc.add_paragraph()
            r = p.add_run(l.replace("TEMA:", "").strip())
            r.bold = True
            r.font.size = Pt(12)
        elif l.startswith("FUENTE:"):
            p = doc.add_paragraph()
            cont = l.replace("FUENTE:", "").strip()
            m = re.search(r'(https?://\S+)', cont)
            if m:
                url = m.group(1).rstrip(').,;')
                medio = cont.replace(url, "").replace("|", "").strip()
                rl = p.add_run(f"FUENTE: {medio} — ")
                rl.bold = True
                rl.font.size = Pt(10)
                agregar_hipervinculo_word(p, url, url)
            else:
                p.add_run(l).bold = True
            doc.add_paragraph("")
        else:
            p = doc.add_paragraph(l.replace("RESUMEN:", "").strip())
            p.runs[0].font.size = Pt(10.5)
    nombre = f"Reporte_Acclaim_Energy_{ahora_mty.strftime('%Y-%m-%d')}.docx"
    doc.save(nombre)
    return nombre

def enviar_correo(nombre_archivo):
    remitente = os.environ["GMAIL_USER"].strip()
    password = os.environ["GMAIL_APP_PASSWORD"].strip()
    destinatarios = [d.strip() for d in os.environ["CORREO_DESTINO"].split(",") if d.strip()]
    msg = EmailMessage()
    msg["Subject"] = f"Reporte Semanal de Inteligencia Energética - {EMPRESA} ({fecha_hoy})"
    msg["From"] = remitente
    msg["To"] = ", ".join(destinatarios)
    msg.set_content(f"Buen día,\n\nSe adjunta el reporte semanal automatizado correspondiente al periodo del {hace_7_dias} al {fecha_hoy}.\n\nSaludos,\nAcclaim Energy IA Agent")
        with open(nombre_archivo, "rb") as f:
        msg.add_attachment(f.read(), maintype="application", subtype="vnd.openxmlformats-officedocument.wordprocessingml.document", filename=nombre_archivo)
    host_correo = "smtp." + "gmail.com"
    with smtplib.SMTP(host_correo, 587) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(remitente, password)
        smtp.send_message(msg)
    print("Correo enviado exitosamente.")

if __name__ == "__main__":
    print("Iniciando rastreo semanal...")
    fuentes = recolectar_fuentes()
    texto = f"No se encontraron publicaciones verificables entre el {hace_7_dias} y el {fecha_hoy}." if not fuentes else generar_texto_reporte(fuentes)
    archivo = guardar_word(texto)
    enviar_correo(archivo)
