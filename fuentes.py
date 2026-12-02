from tavily import TavilyClient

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

ORGANISMOS_GOB = (
    "SENER CNE CRE CENACE INEEL CONUEE SEMARNAT CNSNS COFECE "
    "Secretaria de Economia DGN CFE DOF"
)

def ejecutar_rastreo_especializado(tavily: TavilyClient, especialidad: str, pregunta: str, fecha_hoy: str, filtro_extra: str):
    resultados = []
    
    # Construye la consulta base según la especialidad elegida en la barra lateral
    if especialidad == "1. Organismos Gubernamentales y Reportes":
        q_base = f"({ORGANISMOS_GOB}) mercado electrico reportes comunicados {pregunta} {fecha_hoy} {filtro_extra}"
    elif especialidad == "2. Regulaciones del Mercado Eléctrico":
        q_base = f"regulacion normativa acuerdos leyes mercado electrico Mexico CNE CRE SENER CENACE {pregunta} {fecha_hoy} {filtro_extra}"
    elif especialidad == "3. Noticias Generales del Sector Eléctrico":
        q_base = f"noticias sector electrico energia Mexico industria {pregunta} {fecha_hoy} {filtro_extra}"
    else:
        # Modo Acclaim Energy y Vocera
        q_base = f"Acclaim Energy Maria Jose Trevino Mexico {pregunta} {fecha_hoy} {filtro_extra}"

    # NIVEL 1: Búsqueda prioritaria estricta en tus 25 medios y portales oficiales
    res_prioritarios = tavily.search(
        query=q_base,
        search_depth="advanced",
        max_results=7,
        include_domains=SITIOS_PRIORITARIOS,
        exclude_domains=DOMINIOS_EXCLUIDOS
    )
    resultados.extend(res_prioritarios.get('results', []))

    # Si es búsqueda de Acclaim Energy, refuerza también con el nombre de la vocera
    if especialidad == "4. Acclaim Energy y Vocera":
        res_voc = tavily.search(
            query=f"Maria Jose Trevino Acclaim Energy {pregunta} {fecha_hoy} {filtro_extra}",
            search_depth="advanced",
            max_results=4,
            exclude_domains=DOMINIOS_EXCLUIDOS
        )
        resultados.extend(res_voc.get('results', []))

    # NIVEL 2: Búsqueda complementaria en medios externos confiables generales
    res_general = tavily.search(
        query=q_base,
        search_depth="advanced",
        max_results=4,
        exclude_domains=DOMINIOS_EXCLUIDOS
    )
    resultados.extend(res_general.get('results', []))

    # Filtra duplicados y arma el contexto limpio
    vistas, limpias = set(), []
    for r in resultados:
        if r['url'] not in vistas and r.get('score', 0) >= 0.25:
            vistas.add(r['url'])
            limpias.append(f"TÍTULO: {r['title']}\nURL: {r['url']}\nCONTENIDO: {r['content'][:1200]}")
            
    return limpias
