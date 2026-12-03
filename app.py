import os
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

if "vista_actual" not in st.session_state:
    st.session_state.vista_actual = "Inicio"
if "reglas_aprendidas" not in st.session_state:
    st.session_state.reglas_aprendidas = []
if "consulta_rapida" not in st.session_state:
    st.session_state.consulta_rapida = ""
if "buscando" not in st.session_state:
    st.session_state.buscando = False

ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
fecha_str = ahora_mx.strftime("%d/%m/%Y")
anio_mes = ahora_mx.strftime("%Y %B")

def cambiar_vista(nueva_vista):
    st.session_state.vista_actual = nueva_vista
    st.session_state.consulta_rapida = ""
    st.session_state.buscando = False

def cancelar_busqueda():
    st.session_state.buscando = False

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

st.markdown('<div class="banner-acclaim"><div><h1>Acclaim Energy IA Agent</h1><p>Inteligencia de medios externos sobre Acclaim Energy y el Sector Eléctrico</p><div class="tagline-acclaim">innovation. expertise. results.</div></div></div>', unsafe_allow_html=True)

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
    for modelo in ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash"]:
        try:
            resp = client.models.generate_content(
                model=modelo,
                contents=prompt_texto,
                config=types.GenerateContentConfig(temperature=0.2)
            )
            return resp.text
        except Exception as err:
            ultimo = err
    raise ultimo

if st.button("Investigar ahora", type="primary"):
    if not pregunta.strip():
        st.warning("Por favor escribe una consulta o selecciona una opción rápida.")
    else:
        st.session_state.buscando = True

zona_progreso = st.empty()

if st.session_state.buscando:
    with zona_progreso.container(border=True):
        col_estado, col_boton = st.columns([4, 1])
        with col_estado:
            st.markdown(f"**Investigación en curso ({fecha_str})**")
            texto_paso = st.empty()
        with col_boton:
            st.button("Detener", on_click=cancelar_busqueda, type="secondary", use_container_width=True)

        try:
            texto_paso.info("**Paso 1/3:** Rastreando fuentes prioritarias y comunicados oficiales...")
            reglas = st.session_state.reglas_aprendidas
            filtro_extra = " ".join(reglas) if reglas else ""
            limpias = rastrear_vista_actual(
                tavily, vista, "Todo (Acclaim Energy + Sector Eléctrico)",
                filtro_especifico, pregunta, anio_mes, filtro_extra
            )

            if not st.session_state.buscando:
                zona_progreso.empty()
                st.stop()

            if not limpias:
                st.session_state.buscando = False
                zona_progreso.empty()
                st.info("No se encontraron publicaciones recientes para esta consulta.")
            else:
                texto_paso.info(f"**Paso 2/3:** Se encontraron {len(limpias)} fuentes relevantes. Analizando contenido con A.M.I.A...")
                contexto = ("\n\n" + "=" * 20 + "\n\n").join(limpias)
                aprendizaje = ("\nREGLAS APRENDIDAS:\n" + "\n".join(f"- {r}" for r in reglas)) if reglas else ""
                prompt = (
                    f"Eres analista senior de inteligencia energética en México. Fecha: {fecha_str}. "
                    f"Módulo: {vista} ({filtro_especifico}). Redacta un reporte COMPLETO y DETALLADO basado solo en estas fuentes.{aprendizaje}\n"
                    f"REGLAS: 1) Incrusta enlaces Markdown [Medio u Organismo](URL) dentro de cada párrafo (sin lista final). "
                    f"2) Prioriza hechos cercanos a {fecha_str}. 3) No inventes datos.\n"
                    f"FUENTES:\n{contexto}\nCONSULTA: {pregunta}"
                )

                texto_paso.info("**Paso 3/3:** Redactando reporte ejecutivo...")
                reporte = llamar_gemini(prompt)

                st.session_state.buscando = False
                zona_progreso.empty()

                st.markdown(f'<div class="tarjeta-reporte">{reporte}</div>', unsafe_allow_html=True)
                st.download_button(
                    "Descargar reporte (.md)",
                    data=reporte,
                    file_name=f"reporte_{vista.lower()}_{ahora_mx.strftime('%Y%m%d')}.md",
                    mime="text/markdown"
                )
        except Exception as e:
            st.session_state.buscando = False
            zona_progreso.empty()
            st.error(f"Ocurrió un error: {e}")
