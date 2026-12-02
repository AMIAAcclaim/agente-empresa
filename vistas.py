import streamlit as st
from fuentes import MEDIOS_MAPA

def renderizar_interfaz_vista(vista: str, fecha_str: str):
    enfoque = "Todo (Acclaim Energy + Sector Eléctrico)"
    filtro_especifico = "Todos los sitios prioritarios"
    opciones_medios = ["Todos los sitios prioritarios"] + list(MEDIOS_MAPA.keys())

    if vista == "Inicio":
        enfoque = st.radio(
            "Enfoque de la investigación:",
            ["Todo (Acclaim Energy + Sector Eléctrico)", "Solo Acclaim Energy y Vocera", "Solo Sector Eléctrico (General)"],
            horizontal=True
        )
        st.caption("Consultas rápidas sugeridas:")
        c1, c2, c3 = st.columns(3)
        if c1.button("Noticias Acclaim y Vocera 2026", use_container_width=True):
            st.session_state.consulta_rapida = "Noticias recientes, entrevistas y menciones en prensa en 2026"
        if c2.button("Actualidad Sector Eléctrico México", use_container_width=True):
            st.session_state.consulta_rapida = "Noticias recientes del sector eléctrico mexicano, CENACE, CFE y regulación energética"
        if c3.button("Tendencias y Tarifas Eléctricas", use_container_width=True):
            st.session_state.consulta_rapida = "Tendencias del mercado eléctrico mayorista, tarifas industriales y energías limpias"
        placeholder = "Escribe el tema sobre Acclaim Energy o el sector eléctrico que deseas investigar..."

    elif vista == "Organismos":
        st.subheader("Módulo de Organismos Gubernamentales y Reportes Oficiales")
        st.caption(f"Rastreo institucional vigente ({fecha_str}) en dependencias reguladoras y operativas de México.")
        filtro_especifico = st.selectbox(
            "Filtrar por dependencia u organismo:",
            [
                "Todos los organismos", "SENER (Secretaría de Energía)",
                "CNE / CRE (Comisión Nacional / Reguladora de Energía)",
                "CENACE (Centro Nacional de Control de Energía)",
                "CFE (Comisión Federal de Electricidad)", "CONUEE", "INEEL",
                "SEMARNAT", "COFECE", "Secretaría de Economía (DGN)", "CNSNS"
            ]
        )
        c1, c2, c3 = st.columns(3)
        if c1.button("Reportes y Comunicados Recientes", use_container_width=True):
            st.session_state.consulta_rapida = "Últimos reportes técnicos, comunicados oficiales y boletines publicados"
        if c2.button("Balances y Capacidad del SEN", use_container_width=True):
            st.session_state.consulta_rapida = "Reportes operativos del Sistema Eléctrico Nacional, demanda, reservas y generación"
        if c3.button("Permisos y Resoluciones", use_container_width=True):
            st.session_state.consulta_rapida = "Nuevos permisos de generación, resoluciones y acuerdos publicados"
        placeholder = "Ej. Reporte de confiabilidad del CENACE o comunicados de la SENER..."

    elif vista == "Regulaciones":
        st.subheader("Módulo de Regulaciones del Mercado Eléctrico")
        st.caption(f"Seguimiento normativo vigente ({fecha_str}) con prioridad en medios especializados y portales oficiales.")
        filtro_especifico = st.selectbox("Priorizar medio o fuente:", opciones_medios)
        c1, c2, c3 = st.columns(3)
        if c1.button("Código de Red y Cumplimiento", use_container_width=True):
            st.session_state.consulta_rapida = "Actualizaciones, criterios y obligaciones del Código de Red para centros de carga"
        if c2.button("Normas Oficiales (NOM) y DGN", use_container_width=True):
            st.session_state.consulta_rapida = "Nuevas Normas Oficiales Mexicanas (NOM) y disposiciones técnicas del sector eléctrico"
        if c3.button("Reglas del MEM y Generación", use_container_width=True):
            st.session_state.consulta_rapida = "Cambios regulatorios en el Mercado Eléctrico Mayorista, autoabasto y generación distribuida"
        placeholder = "Ej. Modificaciones a las disposiciones de generación distribuida o tarifas reguladas..."

    else:
        st.subheader("Módulo de Noticias Generales del Sector Eléctrico")
        st.caption(f"Cobertura periodística especializada vigente ({fecha_str}) en México y Latinoamérica.")
        filtro_especifico = st.selectbox("Priorizar medio periodístico:", opciones_medios)
        c1, c2, c3 = st.columns(3)
        if c1.button("Inversión y Nearshoring Eléctrico", use_container_width=True):
            st.session_state.consulta_rapida = "Inversiones en infraestructura eléctrica, parques industriales y demanda por nearshoring"
        if c2.button("Energías Limpias y Almacenamiento", use_container_width=True):
            st.session_state.consulta_rapida = "Proyectos solares, eólicos y sistemas de almacenamiento en baterías (BESS) en México"
        if c3.button("Transmisión y Distribución", use_container_width=True):
            st.session_state.consulta_rapida = "Noticias sobre redes de transmisión, distribución eléctrica y subestaciones"
        placeholder = "Ej. Proyectos fotovoltaicos aprobados o inversión en redes de transmisión..."

    pregunta = st.text_input("Consulta personalizada:", value=st.session_state.consulta_rapida, placeholder=placeholder)
    return enfoque, filtro_especifico, pregunta
