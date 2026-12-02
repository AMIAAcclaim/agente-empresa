from tavily import TavilyClient

DOMINIOS_EXCLUIDOS = [
    "acclaimenergy.com", "acclaimenergy.com.mx",
    "://acclaimenergy.com", "://acclaimenergy.com.mx"
]

MEDIOS_MAPA = {
    "Energía a Debate": "energiaadebate.com",
    "Global Energy": "globalenergy.mx",
    "Industry & Energy Magazine": "energymagazine.mx",
    "Revista Energy Management": "e-management.mx",
    "Revista Eléctrica": "electrica.mx",
    "Energía Hoy": "energiahoy.com",
    "El Economista": "eleconomista.com.mx",
    "El Universal": "eluniversal.com.mx",
    "Forbes México": "forbes.com.mx",
    "Business Mexico / Mexicoxport": "businessmexico.com.mx",
    "ASOLMEX": "asolmex.org",
    "AMDEE": "amdee.org",
    "El Financiero": "elfinanciero.com.mx",
    "Milenio": "milenio.com",
    "Expansión": "expansion.mx"
}

SITIOS_PRIORITARIOS = list(MEDIOS_MAPA.values()) + [
    "mexicoxport.com", "cenace.gob.mx", "gob.mx", "cfe.mx", "cofece.mx"
]

ORGANISMOS_GOB = (
    "SENER CNE CRE CENACE INEEL CONUEE SEMARNAT CNSNS COFECE "
    "Secretaria de Economia DGN CFE DOF"
)

def buscar_con_prioridad(tavily: TavilyClient, queries: list, medio_elegido: str = "Todos los sitios prioritarios"):
    resultados = []
    dominios_nivel_1 = [MEDIOS_MAPA[medio_elegido]] if medio_elegido in MEDIOS_MAPA else SITIOS_PRIORITARIOS

    for q in queries:
        res_p = tavily.search(
            query=q,
            search_depth="advanced",
            max_results=6,
            include_domains=dominios_nivel_1,
            exclude_domains=DOMINIOS_EXCLUIDOS
        )
        resultados.extend(res_p.get('results', []))
    
    if medio_elegido == "Todos los sitios prioritarios":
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

def rastrear_vista_actual(tavily: TavilyClient, vista: str, enfoque: str, filtro_especifico: str, pregunta: str, fecha_vigencia: str, filtro_extra: str):
    queries = []
    medio_elegido = "Todos los sitios prioritarios"

    if vista == "Inicio":
        if enfoque in ["Todo (Acclaim Energy + Sector Eléctrico)", "Solo Acclaim Energy y Vocera"]:
            queries.append(f"Acclaim Energy Mexico Latinoamerica {pregunta} {fecha_vigencia} {filtro_extra}")
            queries.append(f"Maria Jose Trevino Acclaim Energy {pregunta} {fecha_vigencia} {filtro_extra}")
        if enfoque in ["Todo (Acclaim Energy + Sector Eléctrico)", "Solo Sector Eléctrico (General)"]:
            queries.append(f"sector electrico energia Mexico Latinoamerica {pregunta} {fecha_vigencia} {filtro_extra}")
    elif vista == "Organismos":
        org_query = ORGANISMOS_GOB if filtro_especifico == "Todos los organismos" else filtro_especifico
        queries.append(f"({org_query}) reportes comunicados analisis mercado electrico Mexico {pregunta} {fecha_vigencia} {filtro_extra}")
    elif vista == "Regulaciones":
        medio_elegido = filtro_especifico
        queries.append(f"regulacion normativa acuerdos leyes NOM mercado electrico Mexico CNE CRE SENER CENACE {pregunta} {fecha_vigencia} {filtro_extra}")
    elif vista == "Noticias":
        medio_elegido = filtro_especifico
        queries.append(f"noticias sector electrico energia Mexico industria inversion {pregunta} {fecha_vigencia} {filtro_extra}")
        
    return buscar_con_prioridad(tavily, queries, medio_elegido)

