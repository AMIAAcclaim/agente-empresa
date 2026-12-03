import os
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from google import genai
from google.genai import types
from tavily import TavilyClient
from estilos import aplicar_identidad_acclaim, mostrar_logo_sidebar
from fuentes import MEDIOS_MAPA, rastrear_vista_actual

@st.cache_resource
def iniciar_clientes():
    g_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={'timeout': 25000})
    t_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    return g_client, t_client

client, tavily = iniciar_clientes()
st.set_page_config(page_title="Acclaim Energy IA Agent", layout="wide", initial_sidebar_state="expanded")
aplicar_identidad_acclaim()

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

ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
fecha_str = ahora_mx.strftime("%d/%m/%Y")
anio_mes = ahora_mx.strftime("%Y %B")

def cambiar_vista(nueva_vista):
    st.session_state.vista_actual = nueva_vista
    st.session_state.consulta_rapida = ""
    st.session_state.buscando = False
    st.session_state.reporte_actual = ""
    st.session_state.reporte_html = ""

def iniciar_busqueda():
    st.session_state.buscando = True
    st.session_state.reporte_actual = ""
    st.session_state.reporte_html = ""

def detener_busqueda():
    st.session_state.buscando = False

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

pregunta = st.text_input("Consulta personalizada:", value=st.session_state.consulta_rapida, placeholder="Escribe tu consulta aquí...")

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
            filtro_extra = " ".join(reglas) if reglas else ""
            limpias = rastrear_vista_actual(
                tavily, vista, "Todo (Acclaim Energy + Sector Eléctrico)",
                filtro_especifico, pregunta, anio_mes, filtro_extra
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
                aprendizaje = ("\nREGLAS APRENDIDAS:\n" + "\n".join(f"- {r}" for r in reglas)) if reglas else ""
                prompt = (
                    f"Eres analista senior de inteligencia energética en México. Fecha: {fecha_str}. "
                    f"Módulo: {vista} ({filtro_especifico}). Redacta un reporte EJECUTIVO, MUY ORGANIZADO Y FÁCIL DE ESCANEAR basado solo en estas fuentes.{aprendizaje}\n"
                    f"FORMATO VISUAL OBLIGATORIO (no escribas saludos, ni 'Como analista senior...', ni repitas título o fecha):\n"
                    f"### Puntos Clave en 30 Segundos\n"
                    f"- Idea principal 1 con dato concreto y enlace integrado.\n"
                    f"- Idea principal 2 con dato concreto y enlace integrado.\n"
                    f"- Idea principal 3 con dato concreto y enlace integrado.\n\n"
                    f"### Análisis Detallado por Tema\n"
                    f"(Divide la información en 2 a 4 subtítulos claros usando exactamente '#### Nombre del Tema'. "
                    f"Dentro de cada tema redacta únicamente en párrafos breves y bien estructurados de 3 a 4 renglones, SIN usar viñetas ni listas).\n\n"
                    f"### Implicaciones para el Sector\n"
                    f"- Impacto operativo o regulatorio: Breve conclusión práctica.\n\n"
                    f"REGLAS ESTRICTAS: 1) NO USES NINGÚN ASTERISCO (* o **) EN TODO EL TEXTO. "
                    f"2) Incrusta enlaces Markdown [Medio u Organismo](URL) dentro del texto sin espacios en la URL (sin lista final de fuentes). "
                    f"3) Prioriza hechos cercanos a {fecha_str}. 4) No inventes datos.\n"
                    f"FUENTES:\n{contexto}\nCONSULTA: {pregunta}"
                )
                time.sleep(0.4)

                dibujar_progreso(panel_estado, 3, resumen_fuentes)
                reporte = llamar_gemini(prompt)
                texto_sin_simbolos = reporte.replace("**", "").replace("*", "").replace("#", "")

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
    st.download_button(
        "Descargar reporte (.txt)",
        data=f"Reporte de Inteligencia Energética - {vista}\nFecha de emisión: {fecha_str}\n\n{st.session_state.reporte_actual}",
        file_name=f"reporte_{vista.lower()}_{ahora_mx.strftime('%Y%m%d')}.txt",
        mime="text/plain"
    )
