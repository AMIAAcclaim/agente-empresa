import os
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from google import genai
from google.genai import types
from tavily import TavilyClient
from estilos import aplicar_identidad_acclaim, mostrar_logo_sidebar
from fuentes import ejecutar_rastreo_especializado

@st.cache_resource
def iniciar_clientes():
    g_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={'timeout': 25000})
    t_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    return g_client, t_client

client, tavily = iniciar_clientes()
EMPRESA = "Acclaim Energy"

st.set_page_config(page_title="Acclaim Energy IA Agent", layout="wide", initial_sidebar_state="expanded")
aplicar_identidad_acclaim()

if "reglas_aprendidas" not in st.session_state:
    st.session_state.reglas_aprendidas = []
if "consulta_rapida" not in st.session_state:
    st.session_state.consulta_rapida = ""

# Fecha automática actual en México (Centro)
ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
fecha_texto = ahora_mx.strftime("%d de %B de %Y")
anio_mes = ahora_mx.strftime("%Y %B")

# --- BARRA LATERAL CON LOS APARTADOS DE ESPECIALIZACIÓN ---
with st.sidebar:
    mostrar_logo_sidebar()
    st.divider()
    st.markdown("**Especialidad de Investigación**")
    especialidad = st.radio(
        "Selecciona el módulo activo:",
        [
            "1. Organismos Gubernamentales y Reportes",
            "2. Regulaciones del Mercado Eléctrico",
            "3. Noticias Generales del Sector Eléctrico",
            "4. Acclaim Energy y Vocera"
        ]
    )
    st.caption(f"Vigencia automática activa: **{ahora_mx.strftime('%d/%m/%Y')}**")
    
    st.divider()
    st.markdown("**Memoria y Aprendizaje**")
    if st.session_state.reglas_aprendidas:
        for i, regla in enumerate(st.session_state.reglas_aprendidas, 1):
            st.markdown(f"**{i}.** {regla}")
        if st.button("Limpiar reglas", use_container_width=True):
            st.session_state.reglas_aprendidas = []
            st.rerun()
    nueva_regla = st.text_area("Agregar instrucción:", placeholder="Ej. Priorizar comunicados de CENACE o excluir notas de opinión.", height=80)
    if st.button("Guardar regla", use_container_width=True):
        if nueva_regla.strip():
            st.session_state.reglas_aprendidas.append(nueva_regla.strip())
            st.rerun()

# --- ENCABEZADO CORPORATIVO ---
st.markdown(f'<div class="banner-acclaim"><div><h1>Acclaim Energy IA Agent</h1><p>Inteligencia de medios externos sobre {EMPRESA} y el Sector Eléctrico</p><div class="tagline-acclaim">innovation. expertise. results.</div></div></div>', unsafe_allow_html=True)

st.info(f"**Módulo activo:** {especialidad} | **Fecha de consulta:** {ahora_mx.strftime('%d/%m/%Y %H:%M')} hrs")

# --- CONSULTAS RÁPIDAS ---
c1, c2, c3 = st.columns(3)
if c1.button("Reportes SENER / CNE / CENACE", use_container_width=True):
    st.session_state.consulta_rapida = "Últimos reportes técnicos, comunicados y acuerdos operativos publicados"
if c2.button("Cambios Regulatorios y Normas", use_container_width=True):
    st.session_state.consulta_rapida = "Nuevas regulaciones, normas oficiales y disposiciones del mercado eléctrico"
if c3.button("Panorama y Noticias Hoy", use_container_width=True):
    st.session_state.consulta_rapida = "Principales noticias, inversiones y demanda eléctrica en México"

pregunta = st.text_input("Consulta personalizada:", value=st.session_state.consulta_rapida, placeholder="Escribe tu consulta sobre organismos, regulaciones, noticias o Acclaim Energy...")

def llamar_gemini(prompt_texto):
    for modelo in ["gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"]:
        try:
            resp = client.models.generate_content(model=modelo, contents=prompt_texto, config=types.GenerateContentConfig(temperature=0.2))
            return resp.text
        except Exception as err:
            ultimo = err
    raise ultimo

if st.button("Investigar ahora", type="primary"):
    if not pregunta.strip():
        st.warning("Por favor escribe una consulta o selecciona una opción rápida.")
    else:
        estado = st.status(f"Consultando fuentes prioritarias y oficiales ({ahora_mx.strftime('%d/%m/%Y')})...", expanded=True)
        try:
            reglas = st.session_state.reglas_aprendidas
            filtro_extra = " ".join(reglas) if reglas else ""
            
            estado.write("1/2 Rastreando medios especializados y portales institucionales...")
            limpias = ejecutar_rastreo_especializado(tavily, especialidad, pregunta, anio_mes, filtro_extra)
            
            if not limpias:
                estado.update(label="Sin hallazgos recientes", state="complete", expanded=False)
                st.info("No se encontraron publicaciones recientes para esta consulta. Intenta con términos más amplios.")
            else:
                contexto = ("\n\n" + "=" * 20 + "\n\n").join(limpias)
                aprendizaje = ("\nREGLAS APRENDIDAS OBLIGATORIAS:\n" + "\n".join(f"- {r}" for r in reglas)) if reglas else ""
                estado.write("2/2 Redactando reporte ejecutivo actualizado...")
                
                prompt = f"""Eres un analista senior de inteligencia regulatoria y energética en México.
Fecha actual de la consulta: {ahora_mx.strftime('%d/%m/%Y')}.
Módulo especializado activo: {especialidad}.
Redacta un reporte COMPLETO, DETALLADO y VIGENTE basado únicamente en las fuentes proporcionadas.{aprendizaje}

REGLAS ESTRICTAS:
1) PRIORIDAD DE VIGENCIA: Da prioridad a los hechos, acuerdos, reportes y noticias más recientes cercanos a {ahora_mx.strftime('%d/%m/%Y')}. Indica claramente la fecha de cada hecho o publicación si aparece en la fuente.
2) ENLACES INCRUSTADOS: NO pongas lista de fuentes al final. Incrusta cada enlace Markdown [Nombre del Medio u Organismo](URL) directamente dentro del párrafo o viñeta donde citas la información.
3) RIGOR INSTITUCIONAL: Si el módulo es de Organismos Gubernamentales o Regulaciones, especifica qué dependencia (SENER, CNE, CRE, CENACE, CFE, INEEL, CONUEE, SEMARNAT, CNSNS, COFECE, SE, etc.) emitió el reporte o norma y su impacto en el mercado eléctrico.
4) CERO INVENCIONES: No inventes cifras, fechas ni acuerdos que no estén en las fuentes.

FUENTES RECOPILADAS:
{contexto}

CONSULTA DEL USUARIO: {pregunta}"""
                
                reporte = llamar_gemini(prompt)
                estado.update(label="Reporte actualizado listo", state="complete", expanded=False)
                st.markdown(f'<div class="tarjeta-reporte">{reporte}</div>', unsafe_allow_html=True)
                st.download_button("Descargar reporte (.md)", data=reporte, file_name=f"reporte_electrico_{ahora_mx.strftime('%Y%m%d')}.md", mime="text/markdown")
        except Exception as e:
            estado.update(label="Error en la búsqueda", state="error")
            st.error(f"Ocurrió un error: {e}")
