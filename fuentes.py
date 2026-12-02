from tavily import TavilyClient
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

def buscar_con_prioridad(tavily: TavilyClient, queries: list):
    resultados = []
    # Nivel 1: Búsqueda prioritaria en los 25 medios y portales oficiales
    for q in queries:
        res_p = tavily.search(
            query=q,
            search_depth="advanced",
            max_results=6,
            include_domains=SITIOS_PRIORITARIOS,
            exclude_domains=DOMINIOS_EXCLUIDOS
        )
        resultados.extend(res_p.get('results', []))
    
    # Nivel 2: Búsqueda complementaria en medios externos confiables generales
    for q in queries:
        res_g = tavily.search(
            query=q,
            search_depth="advanced",
            max_results=4,
            exclude_domains=DOMINIOS_EXCLUIDOS
        )
        resultados.extend(res_g.get('results', []))

    vistas, limpias = set(), []
    for r in resultados:
        if r['url'] not in vistas and r.get('score', 0) >= 0.25:
            vistas.add(r['url'])
            limpias.append(f"TÍTULO: {r['title']}\nURL: {r['url']}\nCONTENIDO: {r['content'][:1200]}")
    return limpias

def rastrear_vista_actual(tavily: TavilyClient, vista: str, enfoque: str, organismo: str, pregunta: str, fecha_vigencia: str, filtro_extra: str):
    queries = []
    if vista == "Inicio":
        if enfoque in ["Todo (Acclaim Energy + Sector Eléctrico)", "Solo Acclaim Energy y Vocera"]:
            queries.append(f"Acclaim Energy Mexico Latinoamerica {pregunta} {fecha_vigencia} {filtro_extra}")
            queries.append(f"Maria Jose Trevino Acclaim Energy {pregunta} {fecha_vigencia} {filtro_extra}")
        if enfoque in ["Todo (Acclaim Energy + Sector Eléctrico)", "Solo Sector Eléctrico (General)"]:
            queries.append(f"sector electrico energia Mexico Latinoamerica {pregunta} {fecha_vigencia} {filtro_extra}")
    elif vista == "Organismos":
        org_query = ORGANISMOS_GOB if organismo == "Todos los organismos" else organismo
        queries.append(f"({org_query}) reportes comunicados analisis mercado electrico Mexico {pregunta} {fecha_vigencia} {filtro_extra}")
    elif vista == "Regulaciones":
        queries.append(f"regulacion normativa acuerdos leyes NOM mercado electrico Mexico CNE CRE SENER CENACE {pregunta} {fecha_vigencia} {filtro_extra}")
    elif vista == "Noticias":
        queries.append(f"noticias sector electrico energia Mexico industria inversion {pregunta} {fecha_vigencia} {filtro_extra}")
        
    return buscar_con_prioridad(tavily, queries)
