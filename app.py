import os
from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
from google import genai
from google.genai import types
from tavily import TavilyClient
from estilos import aplicar_identidad_acclaim, mostrar_logo_sidebar
from fuentes import rastrear_vista_actual
from vistas import renderizar_interfaz_vista

@st.cache_resource
def iniciar_clientes():
    g_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={'timeout': 25000})
    t_client = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])
    return g_client, t_client

client, tavily = iniciar_clientes()
EMPRESA = "Acclaim Energy"

st.set_page_config(page_title="Acclaim Energy IA Agent", layout="wide", initial_sidebar_state="expanded")
aplicar_identidad_acclaim()

if "vista_actual" not in st.session_state:
    st.session_state.vista_actual = "Inicio"
if "reglas_aprendidas" not in st.session_state:
    st.session_state.reglas_aprendidas = []
if "consulta_rapida" not in st.session_state:
    st.session_state.consulta_rapida = ""

ahora_mx = datetime.now(ZoneInfo("America/Mexico_City"))
fecha_str = ahora_mx.strftime("%d/%m/%Y")
anio_mes = ahora_mx.strftime("%Y %B")

def cambiar_vista(nueva_vista):
    st.session_state.vista_actual = nueva_vista
    st.session_state.consulta_rapida = ""

with st.sidebar:
    mostrar_logo_sidebar()
    st.divider()
    st.markdown("**Buscadores Especializados**")
    if st.button("Inicio (Buscador Principal)", use_container_width=True, type="primary" if st.session_state.vista_actual == "Inicio" else "secondary"):
        cambiar_vista("Inicio")
        st.rerun()
    if st.button("Organismos Gubernamentales", use_container_width=True, type="primary" if st.session_state.vista_actual == "Organismos" else "secondary"):
        cambiar_vista("Organismos")
        st.rerun()
    if st.button("Regulaciones del Mercado", use_container_width=True, type="primary" if st.session_state.vista_actual == "Regulaciones" else "secondary"):
        cambiar_vista("Regulaciones")
        st.rerun()
    if st.button("Noticias del Sector Eléctrico", use_container_width=True, type="primary" if st.session_state.vista_actual == "Noticias" else "secondary"):
        cambiar_vista("Noticias")
        st.rerun()
    st.caption(f"Vigencia automática: **{fecha_str}**")
    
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

st.markdown(f'<div class="banner-acclaim"><div><h1>Acclaim Energy IA Agent</h1><p>Inteligencia de medios externos sobre {EMPRESA} y el Sector Eléctrico</p><div class="tagline-acclaim">innovation. expertise. results.</div></div></div>', unsafe_allow_html=True)

enfoque, organismo, pregunta = renderizar_interfaz_vista(st.session_state.vista_actual, fecha_str)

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
        estado = st.status(f"Rastreando fuentes prioritarias y oficiales ({fecha_str})...", expanded=True)
        try:
            reglas = st.session_state.reglas_aprendidas
            filtro_extra = " ".join(reglas) if reglas else ""
            estado.write("1/2 Consultando medios especializados y portales institucionales...")
            limpias = rastrear_vista_actual(tavily, st.session_state.vista_actual, enfoque, organismo, pregunta, anio_mes, filtro_extra)
            
            if not limpias:
                estado.update(label="Sin hallazgos recientes", state="complete", expanded=False)
                st.info("No se encontraron publicaciones recientes para esta consulta. Intenta con términos más amplios.")
            else:
                contexto = ("\n\n" + "=" * 20 + "\n\n").join(limpias)
                aprendizaje = ("\nREGLAS APRENDIDAS OBLIGATORIAS:\n" + "\n".join(f"- {r}" for r in reglas)) if reglas else ""
                estado.write("2/2 Redactando reporte ejecutivo actualizado...")
                prompt = f"""Eres analista senior de inteligencia corporativa y regulatoria del sector energético en México.
Fecha de consulta: {fecha_str}. Módulo activo: {st.session_state.vista_actual} ({enfoque} / {organismo}).
Redacta un reporte COMPLETO, DETALLADO y VIGENTE basado únicamente en estas fuentes.{aprendizaje}
REGLAS:
1) Prioriza los hechos y reportes más recientes cercanos a {fecha_str} e indica la fecha de publicación si aparece.
2) Incrusta cada enlace Markdown [Nombre del Medio u Organismo](URL) directamente dentro del párrafo donde lo citas (no hagas lista de fuentes al final).
3) Detalla qué dependencia emitió cada reporte/regulación y su impacto en el mercado eléctrico.
4) No inventes datos ni cifras.

FUENTES:
{contexto}

CONSULTA: {pregunta}"""
                reporte = llamar_gemini(prompt)
                estado.update(label="Reporte listo", state="complete", expanded=False)
                st.markdown(f'<div class="tarjeta-reporte">{reporte}</div>', unsafe_allow_html=True)
                st.download_button("Descargar reporte (.md)", data=reporte, file_name=f"reporte_{st.session_state.vista_actual.lower()}_{ahora_mx.strftime('%Y%m%d')}.md", mime="text/markdown")
        except Exception as e:
            estado.update(label="Error en la búsqueda", state="error")
            st.error(f"Ocurrió un error: {e}")

