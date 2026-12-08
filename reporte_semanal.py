import os
import re
import time
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from google import genai
from google.genai import types
from tavily import TavilyClient
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

EMPRESA = "Acclaim Energy"
ahora_mty = datetime.now(ZoneInfo("America/Monterrey"))
fecha_hoy = ahora_mty.strftime("%Y-%m-%d")
fecha_legible = ahora_mty.strftime("%d/%m/%Y")
hace_7_dias = (ahora_mty - timedelta(days=7)).strftime("%d/%m/%Y")
en_30_dias = (ahora_mty + timedelta(days=30)).strftime("%d/%m/%Y")
mes_actual_anio = ahora_mty.strftime("%B %Y")
mes_siguiente_anio = (ahora_mty + timedelta(days=30)).strftime("%B %Y")

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={'timeout': 30000})
tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])

def recolectar_fuentes():
    consultas = [
        f"mercado eléctrico México próximas tendencias regulación SENER CENACE CFE {mes_actual_anio} {mes_siguiente_anio}",
        f"tarifas eléctricas industriales MEM PML almacenamiento BESS México {mes_actual_anio}",
        f"Acclaim Energy México María José Treviño sector eléctrico {mes_actual_anio}",
        f"nuevos proyectos energía limpia transmisión subestaciones México próximos meses {mes_actual_anio}"
    ]
    resultados_limpios = []
    urls_vistas = set()
    for q in consultas:
        try:
            res = tavily.search(query=q, search_depth="advanced", max_results=6)
            for r in res.get("results", []):
                url = r.get("url", "").strip()
                titulo = r.get("title", "").strip()
                contenido = r.get("content", "").strip()
                if url and url not in urls_vistas and contenido:
                    urls_vistas.add(url)
                    resultados_limpios.append(f"TITULO: {titulo}\nURL: {url}\nCONTENIDO: {contenido[:1300]}")
        except Exception as e:
            print(f"Aviso en búsqueda '{q}': {e}")
    return resultados_limpios

def llamar_gemini(prompt_texto):
    modelos = ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]
    ultimo = None
    for intento in range(2):
        for modelo in modelos:
            try:
                resp = client.models.generate_content(
                    model=modelo,
                    contents=prompt_texto,
                    config=types.GenerateContentConfig(temperature=0.2)
                )
                return resp.text
            except Exception as err:
                ultimo = err
                time.sleep(2)
    raise ultimo

def generar_texto_reporte(fuentes):
    contexto = ("\n\n" + "=" * 20 + "\n\n").join(fuentes[:16])
    prompt = (
        f"Eres director de inteligencia energética en México para {EMPRESA}. Fecha de emisión: {fecha_legible}.\n"
        f"OBJETIVO: Redactar el Reporte Semanal Ejecutivo enfocado en lo NUEVO del mercado eléctrico en México y en una ventana prospectiva de 1 MES EN ADELANTE ({fecha_legible} al {en_30_dias}), destacando próximas tendencias, cambios regulatorios, comportamiento de tarifas/PML, infraestructura y noticias clave que los grandes consumidores industriales deben anticipar.\n\n"
        f"ESTRUCTURA OBLIGATORIA (usa exactamente estos encabezados numerados con '### '):\n"
        f"### 1. Resumen Ejecutivo\n"
        f"(2 párrafos amplios y ejecutivos que sinteticen el panorama actual y lo que viene en los próximos 30 días en el mercado eléctrico mexicano, mencionando si hay novedades de Acclaim Energy o su liderazgo).\n\n"
        f"### 2. Próximas Tendencias y Movimientos del Mercado (Horizonte 30 Días)\n"
        f"(2 a 3 párrafos detallados sobre proyecciones de demanda, precios marginales locales PML, tarifas industriales CFE, subastas, almacenamiento BESS o nearshoring para el próximo mes).\n\n"
        f"### 3. Agenda Regulatoria y Operativa (SENER, CNE, CENACE y CFE)\n"
        f"(2 párrafos claros sobre acuerdos próximos a entrar en vigor, criterios del Código de Red, permisos o planes de transmisión y distribución).\n\n"
        f"### 4. Recomendaciones Estratégicas para Grandes Consumidores\n"
        f"- Acción recomendada 1 con enfoque preventivo a 30 días.\n"
        f"- Acción recomendada 2 con enfoque preventivo a 30 días.\n"
        f"- Acción recomendada 3 con enfoque preventivo a 30 días.\n\n"
        f"REGLAS ESTRICTAS DE FORMATO:\n"
        f"1) NO USES ASTERISCOS (* o **) EN NINGUNA PARTE DEL TEXTO.\n"
        f"2) Incrusta enlaces Markdown clicables [Nombre del Medio u Organismo](URL) directamente dentro de las oraciones (sin espacios dentro de la URL y SIN poner líneas de 'FUENTE:' ni listas de links al final).\n"
        f"3) Basa todo exclusivamente en las fuentes proporcionadas, sin inventar cifras ni fechas.\n\n"
        f"FUENTES:\n{contexto}"
    )
    return llamar_gemini(prompt)
def agregar_borde_inferior(parrafo, color_hex="A6093D", grosor="16"):
    pPr = parrafo._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{grosor}" w:space="6" w:color="{color_hex}"/></w:pBdr>')
    pPr.append(pBdr)

def agregar_borde_superior(parrafo, color_hex="CBD5E1", grosor="6"):
    pPr = parrafo._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:top w:val="single" w:sz="{grosor}" w:space="4" w:color="{color_hex}"/></w:pBdr>')
    pPr.append(pBdr)

def agregar_campo_word(parrafo, nombre_campo):
    run = parrafo.add_run()
    run.font.name = "Calibri"
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(100, 116, 139)
    fldChar1 = OxmlElement('w:fldChar')
    fldChar1.set(qn('w:fldCharType'), 'begin')
    instrText = OxmlElement('w:instrText')
    instrText.set(qn('xml:space'), 'preserve')
    instrText.text = f" {nombre_campo} "
    fldChar2 = OxmlElement('w:fldChar')
    fldChar2.set(qn('w:fldCharType'), 'separate')
    fldChar3 = OxmlElement('w:fldChar')
    fldChar3.set(qn('w:fldCharType'), 'end')
    run._r.append(fldChar1)
    run._r.append(instrText)
    run._r.append(fldChar2)
    run._r.append(fldChar3)

def agregar_hipervinculo_word(parrafo, url, texto, color_rgb=RGBColor(166, 9, 61)):
    part = parrafo.part
    r_id = part.relate_to(url, "http://openxmlformats.org", is_external=True)
    hyperlink = OxmlElement('w:hyperlink')
    hyperlink.set(qn('r:id'), r_id)
    new_run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')
    rFonts = OxmlElement('w:rFonts')
    rFonts.set(qn('w:ascii'), 'Calibri')
    rFonts.set(qn('w:hAnsi'), 'Calibri')
    rPr.append(rFonts)
    c = OxmlElement('w:color')
    c.set(qn('w:val'), f"{color_rgb[0]:02X}{color_rgb[1]:02X}{color_rgb[2]:02X}")
    rPr.append(c)
    u = OxmlElement('w:u')
    u.set(qn('w:val'), 'single')
    rPr.append(u)
    b = OxmlElement('w:b')
    rPr.append(b)
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'), '21')
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement('w:t')
    t.text = texto
    new_run.append(t)
    hyperlink.append(new_run)
    parrafo._p.append(hyperlink)

def escribir_linea_con_links(parrafo, texto):
    patron = re.compile(r'\[([^\]]+)\]\((https?://[^\s\)]+)\)')
    pos = 0
    for match in patron.finditer(texto):
        if match.start() > pos:
            r = parrafo.add_run(texto[pos:match.start()])
            r.font.name = "Calibri"
            r.font.size = Pt(10.5)
            r.font.color.rgb = RGBColor(30, 41, 59)
        agregar_hipervinculo_word(parrafo, match.group(2), match.group(1))
        pos = match.end()
    if pos < len(texto):
        r = parrafo.add_run(texto[pos:])
        r.font.name = "Calibri"
        r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(30, 41, 59)

def guardar_word(texto_md):
    doc = Document()
    seccion = doc.sections[0]
    seccion.top_margin = Inches(0.8)
    seccion.bottom_margin = Inches(0.85)
    seccion.left_margin = Inches(0.95)
    seccion.right_margin = Inches(0.95)

    # Logo en esquina superior derecha
    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_logo.paragraph_format.space_before = Pt(0)
    p_logo.paragraph_format.space_after = Pt(12)
    if os.path.exists("logo.png"):
        run_img = p_logo.add_run()
        run_img.add_picture("logo.png", width=Inches(1.85))
    else:
        r_m = p_logo.add_run("acclaim energy\n")
        r_m.bold = True
        r_m.font.name = "Calibri"
        r_m.font.size = Pt(15)
        r_m.font.color.rgb = RGBColor(166, 9, 61)
        r_s = p_logo.add_run("STRATEGIC ENERGY MANAGEMENT")
        r_s.font.name = "Calibri"
        r_s.font.size = Pt(7.5)
        r_s.font.color.rgb = RGBColor(100, 116, 139)

    # Título principal en mayúsculas color Acclaim Energy
    p_titulo = doc.add_paragraph()
    p_titulo.paragraph_format.space_before = Pt(4)
    p_titulo.paragraph_format.space_after = Pt(4)
    r_tit = p_titulo.add_run("REPORTE SEMANAL DE INTELIGENCIA ENERGÉTICA")
    r_tit.bold = True
    r_tit.font.name = "Calibri"
    r_tit.font.size = Pt(18)
    r_tit.font.color.rgb = RGBColor(166, 9, 61)

    # Subtítulo de alcance y fecha con línea profesional debajo
    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(18)
    r_meta = p_meta.add_run(f"Mercado Eléctrico en México • Perspectiva a 30 días ({fecha_legible} al {en_30_dias})")
    r_meta.bold = True
    r_meta.font.name = "Calibri"
    r_meta.font.size = Pt(10.5)
    r_meta.font.color.rgb = RGBColor(71, 85, 105)
    agregar_borde_inferior(p_meta, "A6093D", "16")

    # Pie de página con número de página
    footer = seccion.footer
    p_foot = footer.paragraphs[0]
    p_foot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    agregar_borde_superior(p_foot, "CBD5E1", "6")
    r_f1 = p_foot.add_run("Acclaim Energy México  •  Strategic Energy Management  |  Página ")
    r_f1.font.name = "Calibri"
    r_f1.font.size = Pt(9)
    r_f1.font.color.rgb = RGBColor(100, 116, 139)
    agregar_campo_word(p_foot, "PAGE")
    r_f2 = p_foot.add_run(" de ")
    r_f2.font.name = "Calibri"
    r_f2.font.size = Pt(9)
    r_f2.font.color.rgb = RGBColor(100, 116, 139)
    agregar_campo_word(p_foot, "NUMPAGES")

    # Cuerpo del reporte con interlineado 1.35 y enlaces clicables
    for linea in texto_md.strip().splitlines():
        linea = linea.strip()
        if not linea:
            continue
        linea_limpia = linea.replace("**", "").replace("*", "")
        if linea_limpia.startswith("#### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(16)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(linea_limpia.replace("#", "").strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(12)
            r.font.color.rgb = RGBColor(30, 41, 59)
        elif linea_limpia.startswith("### ") or linea_limpia.startswith("## ") or linea_limpia.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(20)
            p.paragraph_format.space_after = Pt(8)
            p.paragraph_format.keep_with_next = True
            r = p.add_run(linea_limpia.replace("#", "").strip())
            r.bold = True
            r.font.name = "Calibri"
            r.font.size = Pt(13.5)
            r.font.color.rgb = RGBColor(166, 9, 61)
        elif linea_limpia.startswith("- ") or linea_limpia.startswith("• "):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(7)
            p.paragraph_format.line_spacing = 1.3
            escribir_linea_con_links(p, linea_limpia[2:].replace("#", "").strip())
        else:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(11)
            p.paragraph_format.line_spacing = 1.35
            escribir_linea_con_links(p, linea_limpia.replace("#", "").strip())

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
    msg.set_content(f"Buen día,\n\nSe adjunta el reporte semanal automatizado con perspectiva a 30 días ({fecha_legible} al {en_30_dias}).")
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
    print("Iniciando rastreo semanal con perspectiva a 30 días...")
    fuentes = recolectar_fuentes()
    texto = f"No se encontraron publicaciones verificables para el periodo {fecha_legible} al {en_30_dias}." if not fuentes else generar_texto_reporte(fuentes)
    archivo = guardar_word(texto)
    enviar_correo(archivo)
