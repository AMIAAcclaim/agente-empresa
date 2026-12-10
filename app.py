import os
import re
import time
from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from tavily import TavilyClient
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from estilos import aplicar_identidad_acclaim, mostrar_logo_sidebar
from fuentes import MEDIOS_MAPA, rastrear_vista_actual
from voz_chatgpt import responder_pregunta_voz

icono_pestana = Image.open("icono_acclaim.png") if os.path.exists("icono_acclaim.png") else None

st.set_page_config(
    page_title="Acclaim Energy IA Agent",
    page_icon=icono_pestana,
    layout="wide",
    initial_sidebar_state="expanded"
)
aplicar_identidad_acclaim()

@st.cache_resource
def iniciar_clientes():
    g_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={'timeout': 25000})
    t_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    return g_client, t_client

client, tavily = iniciar_clientes()

st.markdown("""
<style>
@keyframes girar_acclaim {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
}
.caja-progreso-amia {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-left: 4px solid #a6093d;
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 16px;
}
.fila-paso-amia {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 7px 0;
    font-size: 14px;
    color: #1e293b;
}
.circulo-girando {
    width: 18px;
    height: 18px;
    border: 2.5px solid #e2e8f0;
    border-top: 2.5px solid #a6093d;
    border-radius: 50%;
    animation: girar_acclaim 0.85s linear infinite;
    flex-shrink: 0;
}
.circulo-completado {
    width: 18px;
    height: 18px;
    background-color: #cbd5e1;
    color: #334155;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 11px;
    font-weight: bold;
    flex-shrink: 0;
}
.circulo-pendiente {
    width: 18px;
    height: 18px;
    border: 2px solid #e2e8f0;
    border-radius: 50%;
    flex-shrink: 0;
}
.texto-pendiente {
    color: #94a3b8;
}
.tarjeta-reporte a {
    color: #a6093d !important;
    font-weight: 600;
    text-decoration: underline;
}
.tarjeta-reporte a:hover {
    color: #7a062c !important;
}
</style>
""", unsafe_allow_html=True)
if "vista_actual" not in st.session_state:
    st.session_state.vista_actual = "Inicio"
if "reglas_aprendidas" not in st.session_state:
    st.session_state.reglas_aprendidas = []
if "consulta_rapida" not in st.session_state:
    st.session_state.consulta_rapida = ""
if "buscando" not in st.session_state:
    st.session_state.buscando = False
if "reporte_actual" not in st.session_state:
    st.session_state.reporte_actual = ""
if "reporte_html" not in st.session_state:
    st.session_state.reporte_html = ""
if "reporte_md_crudo" not in st.session_state:
    st.session_state.reporte_md_crudo = ""
if "historial_voz" not in st.session_state:
    st.session_state.historial_voz = []
if "reset_voz" not in st.session_state:
    st.session_state.reset_voz = 0
if "ultima_pregunta_voz" not in st.session_state:
    st.session_state.ultima_pregunta_voz = ""

ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
fecha_str = ahora_mx.strftime("%d/%m/%Y")
anio_mes = ahora_mx.strftime("%Y %B")

def cambiar_vista(nueva_vista):
    st.session_state.vista_actual = nueva_vista
    st.session_state.consulta_rapida = ""
    st.session_state.buscando = False
    st.session_state.reporte_actual = ""
    st.session_state.reporte_html = ""
    st.session_state.reporte_md_crudo = ""

def iniciar_busqueda():
    st.session_state.buscando = True
    st.session_state.reporte_actual = ""
    st.session_state.reporte_html = ""
    st.session_state.reporte_md_crudo = ""

def detener_busqueda():
    st.session_state.buscando = False

def agregar_borde_inferior(parrafo, color_hex="A6093D", grosor="14"):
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
def generar_word_corporativo(texto_md, modulo, filtro, fecha_emision):
    doc = Document()
    seccion = doc.sections[0]
    seccion.top_margin = Inches(0.85)
    seccion.bottom_margin = Inches(0.85)
    seccion.left_margin = Inches(0.95)
    seccion.right_margin = Inches(0.95)

    p_logo = doc.add_paragraph()
    p_logo.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_logo.paragraph_format.space_before = Pt(0)
    p_logo.paragraph_format.space_after = Pt(10)
    rutas_logo = ["logo_acclaim.png", "logo.png", "assets/logo.png", "assets/logo_acclaim.png"]
    logo_encontrado = next((r for r in rutas_logo if os.path.exists(r)), None)
    if logo_encontrado:
        run_img = p_logo.add_run()
        run_img.add_picture(logo_encontrado, width=Inches(1.85))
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

    p_titulo = doc.add_paragraph()
    p_titulo.paragraph_format.space_before = Pt(4)
    p_titulo.paragraph_format.space_after = Pt(4)
    r_tit = p_titulo.add_run("REPORTE DE INTELIGENCIA ENERGÉTICA")
    r_tit.bold = True
    r_tit.font.name = "Calibri"
    r_tit.font.size = Pt(18)
    r_tit.font.color.rgb = RGBColor(166, 9, 61)

    p_meta = doc.add_paragraph()
    p_meta.paragraph_format.space_after = Pt(18)
    r_meta = p_meta.add_run(f"Módulo: {modulo} ({filtro})  •  Fecha: {fecha_emision}")
    r_meta.bold = True
    r_meta.font.name = "Calibri"
    r_meta.font.size = Pt(10.5)
    r_meta.font.color.rgb = RGBColor(71, 85, 105)
    agregar_borde_inferior(p_meta, "A6093D", "14")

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

    buffer = BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()
def formatear_reporte_limpio(texto_md):
    lineas = texto_md.strip().splitlines()
    html_partes = []
    en_lista = False
    for linea in lineas:
        linea = linea.strip()
        if not linea:
            if en_lista:
                html_partes.append("</ul>")
                en_lista = False
            continue
        linea = linea.replace("**", "").replace("*", "")
        linea = re.sub(r'\[([^\]]+)\]\((https?://[^\s\)]+)\)', r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', linea)
        if linea.startswith("#### "):
            if en_lista:
                html_partes.append("</ul>")
                en_lista = False
            titulo = linea.replace("#", "").strip()
            html_partes.append(f'<h4 style="color:#1e293b; font-size:16px; font-weight:700; margin-top:16px; margin-bottom:6px;">{titulo}</h4>')
        elif linea.startswith("### ") or linea.startswith("## ") or linea.startswith("# "):
            if en_lista:
                html_partes.append("</ul>")
                en_lista = False
            titulo = linea.replace("#", "").strip()
            html_partes.append(f'<h3 style="color:#1e293b; font-size:19px; font-weight:700; margin-top:20px; margin-bottom:8px;">{titulo}</h3>')
        elif linea.startswith("- ") or linea.startswith("• "):
            if not en_lista:
                html_partes.append('<ul style="margin-top:4px; margin-bottom:12px; padding-left:20px; color:#1e293b;">')
                en_lista = True
            item = linea[2:].replace("#", "").strip()
            html_partes.append(f'<li style="margin-bottom:6px; line-height:1.6;">{item}</li>')
        else:
            if en_lista:
                html_partes.append("</ul>")
                en_lista = False
            parrafo = linea.replace("#", "").strip()
            html_partes.append(f'<p style="color:#1e293b; font-size:15px; line-height:1.65; margin-bottom:12px;">{parrafo}</p>')
    if en_lista:
        html_partes.append("</ul>")
    return "\n".join(html_partes)

def dibujar_progreso(contenedor, paso_activo, detalle_paso2=""):
    pasos = [
        ("Paso 1/3: Rastreando fuentes prioritarias y comunicados oficiales...", "Rastreo de fuentes completado"),
        (f"Paso 2/3: {detalle_paso2 or 'Analizando y filtrando relevancia de noticias...'}", f"Análisis completado ({detalle_paso2})" if detalle_paso2 else "Análisis de contenido completado"),
        ("Paso 3/3: Redactando reporte ejecutivo con A.M.I.A...", "Reporte ejecutivo finalizado")
    ]
    filas_html = ""
    for idx, (texto_curso, texto_listo) in enumerate(pasos, 1):
        if idx < paso_activo:
            filas_html += f'<div class="fila-paso-amia"><div class="circulo-completado">&#10003;</div><span>{texto_listo}</span></div>'
        elif idx == paso_activo:
            filas_html += f'<div class="fila-paso-amia"><div class="circulo-girando"></div><strong>{texto_curso}</strong></div>'
        else:
            filas_html += f'<div class="fila-paso-amia"><div class="circulo-pendiente"></div><span class="texto-pendiente">{texto_curso}</span></div>'
    contenedor.markdown(f'<div class="caja-progreso-amia">{filas_html}</div>', unsafe_allow_html=True)
with st.sidebar:
    mostrar_logo_sidebar()
    st.divider()
    st.markdown("**Buscadores Especializados**")
    for nombre, clave in [("Inicio (Buscador Principal)", "Inicio"), ("Organismos Gubernamentales", "Organismos"), ("Regulaciones del Mercado", "Regulaciones"), ("Noticias del Sector Eléctrico", "Noticias")]:
        if st.button(nombre, use_container_width=True, type="primary" if st.session_state.vista_actual == clave else "secondary"):
            cambiar_vista(clave)
            st.rerun()
    st.caption(f"Vigencia automática: **{fecha_str}**")
    st.divider()
    st.markdown("**Memoria y Aprendizaje**")
    for i, regla in enumerate(st.session_state.reglas_aprendidas, 1):
        st.markdown(f"**{i}.** {regla}")
    if st.session_state.reglas_aprendidas and st.button("Limpiar reglas", use_container_width=True):
        st.session_state.reglas_aprendidas = []
        st.rerun()
    nueva_regla = st.text_area("Agregar instrucción:", placeholder="Ej. Priorizar comunicados de CENACE.", height=80)
    if st.button("Guardar regla", use_container_width=True) and nueva_regla.strip():
        st.session_state.reglas_aprendidas.append(nueva_regla.strip())
        st.rerun()

banner_html = '<div class="banner-acclaim"><div><h1>Acclaim Energy IA Agent</h1><p>Inteligencia de medios externos sobre Acclaim Energy y el Sector Eléctrico</p><div class="tagline-acclaim">innovation. expertise. results.</div></div></div>'
st.markdown(banner_html, unsafe_allow_html=True)

vista = st.session_state.vista_actual
filtro_especifico = "Todos los sitios prioritarios"
opciones_medios = ["Todos los sitios prioritarios"] + list(MEDIOS_MAPA.keys())

if vista == "Inicio":
    st.caption("Consultas rápidas sugeridas:")
    c1, c2, c3 = st.columns(3)
    if c1.button("Noticias Acclaim y Vocera 2026", use_container_width=True):
        st.session_state.consulta_rapida = "Noticias recientes, entrevistas y menciones en prensa en 2026"
    if c2.button("Actualidad Sector Eléctrico México", use_container_width=True):
        st.session_state.consulta_rapida = "Noticias recientes del sector eléctrico mexicano, CENACE, CFE y regulación energética"
    if c3.button("Tendencias y Tarifas Eléctricas", use_container_width=True):
        st.session_state.consulta_rapida = "Tendencias del mercado eléctrico mayorista, tarifas industriales y energías limpias"
elif vista == "Organismos":
    st.subheader("Módulo de Organismos Gubernamentales y Reportes Oficiales")
    filtro_especifico = st.selectbox("Filtrar por dependencia:", ["Todos los organismos", "SENER", "CNE / CRE", "CENACE", "CFE", "CONUEE", "INEEL", "SEMARNAT", "COFECE", "Secretaría de Economía", "CNSNS"])
    c1, c2, c3 = st.columns(3)
    if c1.button("Reportes y Comunicados", use_container_width=True):
        st.session_state.consulta_rapida = "Últimos reportes técnicos y comunicados oficiales publicados"
    if c2.button("Balances del SEN", use_container_width=True):
        st.session_state.consulta_rapida = "Reportes operativos del Sistema Eléctrico Nacional y demanda"
    if c3.button("Permisos y Resoluciones", use_container_width=True):
        st.session_state.consulta_rapida = "Nuevos permisos de generación y acuerdos publicados"
elif vista == "Regulaciones":
    st.subheader("Módulo de Regulaciones del Mercado Eléctrico")
    filtro_especifico = st.selectbox("Priorizar medio o fuente:", opciones_medios)
    c1, c2, c3 = st.columns(3)
    if c1.button("Código de Red", use_container_width=True):
        st.session_state.consulta_rapida = "Actualizaciones y criterios del Código de Red para centros de carga"
    if c2.button("Normas Oficiales (NOM)", use_container_width=True):
        st.session_state.consulta_rapida = "Nuevas Normas Oficiales Mexicanas (NOM) del sector eléctrico"
    if c3.button("Reglas del MEM", use_container_width=True):
        st.session_state.consulta_rapida = "Cambios regulatorios en el Mercado Eléctrico Mayorista y generación distribuida"
else:
    st.subheader("Módulo de Noticias Generales del Sector Eléctrico")
    filtro_especifico = st.selectbox("Priorizar medio periodístico:", opciones_medios)
    c1, c2, c3 = st.columns(3)
    if c1.button("Inversión y Nearshoring", use_container_width=True):
        st.session_state.consulta_rapida = "Inversiones en infraestructura eléctrica y demanda por nearshoring"
    if c2.button("Energías Limpias y BESS", use_container_width=True):
        st.session_state.consulta_rapida = "Proyectos solares, eólicos y almacenamiento en baterías en México"
    if c3.button("Transmisión y Distribución", use_container_width=True):
        st.session_state.consulta_rapida = "Noticias sobre redes de transmisión y subestaciones eléctricas"
voz_detectada = st.query_params.get("voz_q", "")
if voz_detectada and voz_detectada != st.session_state.ultima_pregunta_voz:
    st.session_state.ultima_pregunta_voz = voz_detectada
    st.query_params.clear()
    with st.spinner(f"A.M.I.A. respondiendo a: '{voz_detectada}'..."):
        contexto_activo = st.session_state.reporte_actual[:3500] if st.session_state.reporte_actual else ""
        resp_txt, resp_mp3 = responder_pregunta_voz(
            client, tavily, voz_detectada, st.session_state.historial_voz, contexto_activo
        )
        st.session_state.historial_voz.append({"rol": "user", "texto": voz_detectada})
        st.session_state.historial_voz.append({"rol": "assistant", "texto": resp_txt})
        st.session_state.audio_pendiente = resp_mp3
        st.rerun()

col_input, col_mic = st.columns([11, 1])
with col_input:
    pregunta = st.text_input(
        "Consulta personalizada:",
        value=st.session_state.consulta_rapida,
        placeholder="Escribe tu consulta aquí o toca el micrófono para hablar..."
    )
with col_mic:
    components.html("""
    <style>
        body { margin: 0; padding: 0; background: transparent; display: flex; justify-content: center; align-items: flex-end; height: 74px; }
        #btn-mic {
            width: 46px; height: 46px; border-radius: 50%;
            background-color: #a6093d; border: none; color: white;
            cursor: pointer; display: flex; align-items: center; justify-content: center;
            box-shadow: 0 2px 6px rgba(166, 9, 61, 0.35); transition: all 0.2s ease;
        }
        #btn-mic:hover { background-color: #7a062c; transform: scale(1.05); }
        #btn-mic.escuchando {
            background-color: #e11d48;
            animation: pulso 1.2s infinite;
        }
        @keyframes pulso {
            0% { box-shadow: 0 0 0 0 rgba(225, 29, 72, 0.6); }
            70% { box-shadow: 0 0 0 12px rgba(225, 29, 72, 0); }
            100% { box-shadow: 0 0 0 0 rgba(225, 29, 72, 0); }
        }
    </style>
    <button id="btn-mic" title="Toca para hablar con A.M.I.A.">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor">
            <path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.91-3c-.49 0-.9.36-.98.85C16.52 14.2 14.47 16 12 16s-4.52-1.8-4.93-4.15c-.08-.49-.49-.85-.98-.85-.61 0-1.09.54-1 1.14.49 3 2.89 5.35 5.91 5.78V20c0 .55.45 1 1 1s1-.45 1-1v-2.08c3.02-.43 5.42-2.78 5.91-5.78.1-.6-.39-1.14-1-1.14z"/>
        </svg>
    </button>
    <script>
        const btn = document.getElementById('btn-mic');
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        if (SpeechRecognition) {
            const rec = new SpeechRecognition();
            rec.lang = 'es-MX';
            rec.interimResults = false;
            rec.maxAlternatives = 1;

            btn.onclick = () => {
                btn.classList.add('escuchando');
                rec.start();
            };

            rec.onresult = (event) => {
                btn.classList.remove('escuchando');
                const texto = event.results[0][0].transcript;
                const url = new URL(window.parent.location.href);
                url.searchParams.set('voz_q', texto);
                window.parent.location.href = url.toString();
            };

            rec.onerror = () => { btn.classList.remove('escuchando'); };
            rec.onend = () => { btn.classList.remove('escuchando'); };
        } else {
            btn.onclick = () => alert("Tu navegador no soporta reconocimiento de voz directo. Usa Chrome o Edge.");
        }
    </script>
    """, height=76)

if st.session_state.get("audio_pendiente"):
    st.audio(st.session_state.audio_pendiente, format="audio/mp3", autoplay=True)
    st.session_state.audio_pendiente = None

if st.session_state.historial_voz:
    col_chat, col_limpiar = st.columns([10, 2])
    with col_chat:
        for msg in st.session_state.historial_voz[-4:]:
            if msg["rol"] == "user":
                st.caption(f"🗣️ **Tú:** {msg['texto']}")
            else:
                st.info(f"🎙️ **A.M.I.A.:** {msg['texto']}")
    with col_limpiar:
        if st.button("🗑️ Limpiar chat", key=f"btn_limpiar_{st.session_state.reset_voz}", use_container_width=True):
            st.session_state.historial_voz = []
            st.session_state.ultima_pregunta_voz = ""
            st.session_state.audio_pendiente = None
            st.session_state.reset_voz += 1
            st.query_params.clear()
            st.rerun()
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
                time.sleep(1.5)
    raise ultimo

col_btn1, col_btn2 = st.columns([1, 4])
with col_btn1:
    st.button("Investigar ahora", type="primary", on_click=iniciar_busqueda, use_container_width=True)
with col_btn2:
    if st.session_state.buscando:
        st.button("Detener búsqueda", type="secondary", on_click=detener_busqueda)

panel_estado = st.empty()

if st.session_state.buscando:
    if not pregunta.strip():
        st.session_state.buscando = False
        st.warning("Por favor escribe una consulta o selecciona una opción rápida.")
    else:
        try:
            dibujar_progreso(panel_estado, 1)
            reglas = st.session_state.reglas_aprendidas
            limpias = rastrear_vista_actual(
                tavily, vista, "Todo (Acclaim Energy + Sector Eléctrico)",
                filtro_especifico, pregunta, anio_mes, ""
            )

            if not st.session_state.buscando:
                panel_estado.empty()
                st.stop()

            if not limpias:
                st.session_state.buscando = False
                panel_estado.empty()
                st.info("No se encontraron publicaciones recientes para esta consulta.")
            else:
                resumen_fuentes = f"{len(limpias)} fuentes relevantes encontradas"
                dibujar_progreso(panel_estado, 2, resumen_fuentes)
                contexto = ("\n\n" + "=" * 20 + "\n\n").join(limpias)

                if reglas:
                    lista_reglas = "\n".join(f"- {r}" for r in reglas)
                    bloque_usuario = (
                        f"\nINSTRUCCIONES PRIORITARIAS DEL USUARIO (OBLIGATORIAS - ANULAN CUALQUIER REGLA ANTERIOR SI HAY CONFLICTO):\n"
                        f"{lista_reglas}\n"
                        f"Aplica estas instrucciones de forma visible y directa en todo el reporte (por ejemplo, si pide viñetas, usa viñetas '- ' en todo el análisis; si pide brevedad, hazlo muy corto).\n"
                    )
                else:
                    bloque_usuario = ""

                prompt = (
                    f"Eres analista senior de inteligencia energética en México. Fecha: {fecha_str}. "
                    f"Módulo: {vista} ({filtro_especifico}). Redacta un reporte EJECUTIVO, MUY ORGANIZADO Y FÁCIL DE ESCANEAR basado solo en estas fuentes.\n"
                    f"FORMATO VISUAL BASE (no escribas saludos, ni 'Como analista senior...', ni repitas título o fecha):\n"
                    f"### Puntos Clave en 30 Segundos\n"
                    f"- Idea principal 1 con dato concreto y enlace integrado.\n"
                    f"- Idea principal 2 con dato concreto y enlace integrado.\n"
                    f"- Idea principal 3 con dato concreto y enlace integrado.\n\n"
                    f"### Análisis Detallado por Tema\n"
                    f"(Divide la información en 2 a 4 subtítulos claros usando exactamente '#### Nombre del Tema'. "
                    f"Por defecto redacta en párrafos breves de 3 a 4 renglones sin viñetas, EXCEPTO si las instrucciones prioritarias del usuario piden viñetas u otro formato).\n\n"
                    f"### Implicaciones para el Sector\n"
                    f"- Impacto operativo o regulatorio: Breve conclusión práctica.\n\n"
                    f"REGLAS GENERALES: 1) NO USES NINGÚN ASTERISCO (* o **) EN TODO EL TEXTO. "
                    f"2) Incrusta enlaces Markdown [Medio u Organismo](URL) dentro del texto sin espacios en la URL (sin lista final de fuentes). "
                    f"3) Prioriza hechos cercanos a {fecha_str}. 4) No inventes datos.\n"
                    f"{bloque_usuario}"
                    f"FUENTES:\n{contexto}\nCONSULTA: {pregunta}"
                )
                time.sleep(0.4)

                dibujar_progreso(panel_estado, 3, resumen_fuentes)
                reporte = llamar_gemini(prompt)
                texto_sin_simbolos = reporte.replace("**", "").replace("*", "").replace("#", "")

                st.session_state.reporte_md_crudo = reporte
                st.session_state.reporte_actual = texto_sin_simbolos
                st.session_state.reporte_html = formatear_reporte_limpio(reporte)
                st.session_state.buscando = False
                panel_estado.empty()
                st.rerun()
        except Exception as e:
            st.session_state.buscando = False
            panel_estado.empty()
            st.error(f"Ocurrió un error: {e}")

if st.session_state.reporte_html:
    encabezado_reporte = (
        f'<div class="tarjeta-reporte">'
        f'<h2 style="margin-top:0; margin-bottom:4px; color:#1e293b; font-size:23px; font-weight:700;">Reporte de Inteligencia Energética - {vista}</h2>'
        f'<p style="margin-top:0; margin-bottom:18px; color:#64748b; font-size:14px;">Fecha de emisión: {fecha_str} | Filtro aplicado: {filtro_especifico}</p>'
        f'<hr style="border:none; border-top:1px solid #e2e8f0; margin-bottom:18px;">'
        f'{st.session_state.reporte_html}'
        f'</div>'
    )
    st.markdown(encabezado_reporte, unsafe_allow_html=True)
    archivo_word = generar_word_corporativo(
        st.session_state.reporte_md_crudo,
        vista,
        filtro_especifico,
        fecha_str
    )
    st.download_button(
        "Descargar reporte corporativo (.docx)",
        data=archivo_word,
        file_name=f"Reporte_Acclaim_{vista}_{ahora_mx.strftime('%Y%m%d')}.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
