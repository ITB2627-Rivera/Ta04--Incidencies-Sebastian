import html
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from rich.console import Console

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_JSON = BASE_DIR / "json" / "incidencies.json"
DEFAULT_HTML = BASE_DIR / "html" / "informe_incidencies.html"

console = Console()


def e(valor: str | int | None) -> str:
    """Escapa texto para evitar problemas en HTML."""
    return html.escape(str(valor if valor is not None else ""))


def obtener_campo(item: dict, *claves: str, default: str = "—") -> str:
    """Busca el primer campo no vacío entre posibles nombres de clave del JSON."""
    for clave in claves:
        val = item.get(clave)
        if val is not None and str(val).strip() != "":
            return str(val).strip()
    return default


def extraer_mes(fecha_str: str) -> str:
    """Extrae YYYY-MM de fechas en formato JS o estándar."""
    if not fecha_str or fecha_str == "—":
        return "Sin fecha"
    meses_js = {
        "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04",
        "May": "05", "Jun": "06", "Jul": "07", "Aug": "08",
        "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12",
    }
    partes = fecha_str.split()
    if len(partes) >= 4 and partes[1] in meses_js and partes[3].isdigit():
        return f"{partes[3]}-{meses_js[partes[1]]}"
    if len(fecha_str) >= 7 and fecha_str[4] == "-":
        return fecha_str[:7]
    return "Otros"


def limpiar_descripcio(desc: str) -> str:
    """Limpia el prefijo de prueba para agrupar patrones de descripción."""
    if not desc or desc == "—":
        return "Sin descripción"
    limpia = desc.replace("[DADES SINTÈTIQUES DE PROVA]", "").strip()
    return limpia[:42] + ("..." if len(limpia) > 42 else "")


def badge_prioridad(prioritat: str) -> str:
    p = prioritat.lower().strip()
    if "crít" in p or "crit" in p:
        return f'<span class="badge crit">{e(prioritat)}</span>'
    if "alt" in p:
        return f'<span class="badge alt">{e(prioritat)}</span>'
    if "mig" in p or "med" in p:
        return f'<span class="badge mig">{e(prioritat)}</span>'
    return f'<span class="badge baix">{e(prioritat or "No especificada")}</span>'


def generar_barras(contador: Counter, total: int, color_var: str, limite: int = 6) -> str:
    if not contador or total == 0:
        return "<p class='muted'>Sin datos disponibles</p>"
    filas = []
    for clave, valor in contador.most_common(limite):
        porcentaje = (valor / total) * 100
        filas.append(f"""
        <div class="bar-row">
            <div class="bar-label">
                <span>{e(clave)}</span>
                <span><strong>{valor}</strong> ({porcentaje:.1f}%)</span>
            </div>
            <div class="bar-track">
                <div class="bar-fill" style="width: {porcentaje:.1f}%; background: {color_var};"></div>
            </div>
        </div>
        """)
    return "\n".join(filas)


def generar_html_desde_json(ruta_json: Path = DEFAULT_JSON, ruta_html: Path = DEFAULT_HTML) -> None:
    """Genera el informe HTML Vintage Sunburst Banner con los 10 campos del JSON y estadísticas depuradas."""
    if not ruta_json.exists():
        console.print(f"[bold red]No se encontró {ruta_json} para generar el HTML.[/]")
        return

    with ruta_json.open("r", encoding="utf-8") as f:
        incidencias = json.load(f)

    total = len(incidencias)

    # Estadísticas clave (6 dimensiones analíticas relevantes)
    cnt_data = Counter(extraer_mes(obtener_campo(i, "data_incidencia", default="")) for i in incidencias)
    cnt_grup = Counter(obtener_campo(i, "grup", default="Sin grupo") for i in incidencias)
    cnt_tipus = Counter(obtener_campo(i, "tipus_equip", default="Otros") for i in incidencias)
    cnt_descripcio = Counter(limpiar_descripcio(obtener_campo(i, "descripcio_incidencia", default="")) for i in incidencias)
    cnt_primera = Counter(obtener_campo(i, "primera_vegada", default="No indicado").capitalize() for i in incidencias)
    cnt_prioritat = Counter(obtener_campo(i, "prioritat", default="Sin prioridad").capitalize() for i in incidencias)

    criticas = sum(
        1 for i in incidencias
        if "crít" in obtener_campo(i, "prioritat", default="").lower()
        or "crit" in obtener_campo(i, "prioritat", default="").lower()
    )
    primera_vez = sum(
        1 for i in incidencias
        if obtener_campo(i, "primera_vegada", default="").lower() in ("sí", "si", "yes", "true", "1")
    )

    meses_ordenados = Counter(dict(sorted(cnt_data.items())))

    # Opciones dinámicas para los desplegables
    opciones_prioridad = "\n".join(
        f'<option value="{e(p.lower())}">{e(p)}</option>' for p in sorted(cnt_prioritat.keys())
    )
    opciones_grupo = "\n".join(
        f'<option value="{e(g.lower())}">Grupo {e(g)}</option>' for g in sorted(cnt_grup.keys())
    )
    opciones_equipo = "\n".join(
        f'<option value="{e(eq.lower())}">{e(eq)}</option>' for eq in sorted(cnt_tipus.keys())
    )
    opciones_primera = "\n".join(
        f'<option value="{e(pv.lower())}">{e(pv)}</option>' for pv in sorted(cnt_primera.keys())
    )

    # Últimas 200 incidencias con las 10 columnas completas
    muestra_tabla = incidencias[-200:][::-1]
    filas_tabla = []
    for item in muestra_tabla:
        val_id = obtener_campo(item, "id")
        val_reg = obtener_campo(item, "registre")
        val_marca = obtener_campo(item, "marca_de_temps")
        val_data = obtener_campo(item, "data_incidencia")
        val_grup = obtener_campo(item, "grup")
        val_tipus = obtener_campo(item, "tipus_equip")
        val_etiq = obtener_campo(item, "etiqueta_equip")
        val_desc = obtener_campo(item, "descripcio_incidencia")
        val_prim = obtener_campo(item, "primera_vegada").capitalize()
        val_prio = obtener_campo(item, "prioritat", default="Sin prioridad").capitalize()

        filas_tabla.append(f"""
        <tr data-prioridad="{e(val_prio.lower())}" data-grupo="{e(val_grup.lower())}" data-equipo="{e(val_tipus.lower())}" data-primera="{e(val_prim.lower())}">
            <td class="mono id-col" title="{e(val_id)}">{e(val_id[:22])}…</td>
            <td class="mono"><strong>#{e(val_reg)}</strong></td>
            <td class="mono">{e(val_marca)}</td>
            <td class="mono">{e(val_data[:16])}</td>
            <td><strong>{e(val_grup)}</strong></td>
            <td>{e(val_tipus)}</td>
            <td class="mono"><span class="tag">{e(val_etiq)}</span></td>
            <td>{e(val_desc)}</td>
            <td class="mono">{e(val_prim)}</td>
            <td>{badge_prioridad(val_prio)}</td>
        </tr>
        """)

    fecha_generacion = datetime.now().strftime("%d/%m/%Y · %H:%M")

    swirl_izq = """
    <svg class="swirl-left" viewBox="0 0 220 120" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M-10 20 C 40 10, 75 65, 45 85 C 20 100, 5 65, 30 50 C 65 30, 110 85, 85 110 C 60 130, 35 95, 65 80 C 115 55, 165 95, 210 75" stroke="currentColor" stroke-width="5" stroke-linecap="round"/>
        <path d="M25 10 C 85 0, 125 45, 155 30 C 175 20, 165 5, 148 15 C 132 25, 150 55, 195 45" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"/>
    </svg>
    """
    swirl_der = """
    <svg class="swirl-right" viewBox="0 0 220 120" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M230 100 C 180 110, 145 55, 175 35 C 200 20, 215 55, 190 70 C 155 90, 110 35, 135 10 C 160 -10, 185 25, 155 40 C 105 65, 55 25, 10 45" stroke="currentColor" stroke-width="5" stroke-linecap="round"/>
        <path d="M195 110 C 135 120, 95 75, 65 90 C 45 100, 55 115, 72 105 C 88 95, 70 65, 25 75" stroke="currentColor" stroke-width="3.5" stroke-linecap="round"/>
    </svg>
    """

    contenido_html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Vintage Banner · Boletín de Incidencias (10 Campos)</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Bebas+Neue&family=Courier+Prime:wght@400;700&family=Oswald:wght@400;600&display=swap" rel="stylesheet">
    <style>
        :root {{
            --olive-bg: #a3aa7e;
            --olive-dark: #5c633b;
            --mahogany: #5e3626;
            --ochre: #c59b43;
            --ochre-light: #d6ae56;
            --parchment: #c5b393;
            --parchment-light: #dfd2ba;
            --cream: #efe6d5;
            --ink-dark: #2c1e16;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            background: radial-gradient(circle at center, #b7be94 0%, #8e9668 100%);
            color: var(--ink-dark);
            font-family: "Courier Prime", "Courier New", monospace;
            padding: 2rem 1.2rem;
            min-height: 100vh;
        }}
        .container {{
            max-width: 1360px;
            margin: 0 auto;
        }}

        /* BANNERS ESTILO SUNBURST + ARABESCOS */
        .vintage-banner {{
            position: relative;
            overflow: hidden;
            padding: 2.1rem 2rem;
            margin-bottom: 1.6rem;
            box-shadow: 0 12px 24px rgba(35, 26, 16, 0.35);
            border: 1px solid rgba(44, 30, 22, 0.25);
            text-align: center;
        }}
        .banner-mahogany {{
            background: repeating-conic-gradient(from 0deg at 45% 50%, #6b3f2d 0deg 6deg, #542f20 6deg 12deg);
            color: var(--ochre-light);
        }}
        .banner-mahogany .swirl-left, .banner-mahogany .swirl-right {{ color: var(--ochre); opacity: 0.78; }}
        .banner-parchment {{
            background: repeating-conic-gradient(from 0deg at 50% 60%, #cbb99b 0deg 6deg, #b8a586 6deg 12deg);
            color: var(--mahogany);
        }}
        .banner-parchment .swirl-left, .banner-parchment .swirl-right {{ color: var(--olive-dark); opacity: 0.75; }}
        .banner-ochre {{
            background: repeating-conic-gradient(from 0deg at 35% 50%, #cfa44a 0deg 6deg, #ba9038 6deg 12deg);
            color: var(--mahogany);
        }}
        .banner-ochre .swirl-left, .banner-ochre .swirl-right {{ color: var(--olive-dark); opacity: 0.78; }}
        .swirl-left {{
            position: absolute; left: 0; top: 0; height: 100%; width: 240px; pointer-events: none;
        }}
        .swirl-right {{
            position: absolute; right: 0; bottom: 0; height: 100%; width: 240px; pointer-events: none;
        }}
        .banner-content {{ position: relative; z-index: 2; }}
        .banner-title {{
            font-family: "Bebas Neue", Impact, sans-serif;
            font-size: 3.2rem;
            letter-spacing: 0.12em;
            line-height: 1;
            text-shadow: 2px 2px 0 rgba(0,0,0,0.22);
        }}
        .banner-sub {{
            font-family: "Oswald", sans-serif;
            font-size: 0.95rem;
            letter-spacing: 0.32em;
            text-transform: uppercase;
            margin-top: 0.35rem;
            opacity: 0.9;
        }}

        /* BARRA DE NAVEGACIÓN VINTAGE */
        .nav-strip {{
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 0.6rem;
            margin-bottom: 1.6rem;
        }}
        .btn-banner {{
            background: var(--mahogany);
            color: var(--cream);
            border: 2px solid var(--ochre);
            font-family: "Oswald", sans-serif;
            font-size: 0.9rem;
            letter-spacing: 0.14em;
            text-transform: uppercase;
            padding: 0.55rem 1.3rem;
            cursor: pointer;
            box-shadow: 0 5px 10px rgba(0,0,0,0.25);
            transition: all 0.2s ease;
        }}
        .btn-banner:hover, .btn-banner.active {{
            background: var(--ochre);
            color: var(--mahogany);
            border-color: var(--mahogany);
            font-weight: 600;
        }}

        /* TARJETAS KPI */
        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 1.2rem;
            margin-bottom: 1.6rem;
        }}
        .kpi-banner {{
            padding: 1.3rem 1rem;
            text-align: center;
            box-shadow: 0 8px 16px rgba(35, 26, 16, 0.28);
            border: 1px solid rgba(44, 30, 22, 0.3);
        }}
        .kpi-banner span {{
            font-family: "Oswald", sans-serif;
            font-size: 0.85rem;
            letter-spacing: 0.18em;
            text-transform: uppercase;
            display: block;
        }}
        .kpi-banner h2 {{
            font-family: "Bebas Neue", sans-serif;
            font-size: 2.8rem;
            letter-spacing: 0.06em;
            margin-top: 0.2rem;
            line-height: 1;
        }}

        /* DESPLEGABLES TIPO BANNER */
        details.banner-accordion {{
            margin-bottom: 1.6rem;
            box-shadow: 0 10px 20px rgba(35, 26, 16, 0.3);
            background: var(--cream);
            border: 1px solid var(--mahogany);
        }}
        details.banner-accordion summary {{
            list-style: none;
            cursor: pointer;
            padding: 1rem 1.5rem;
            font-family: "Bebas Neue", sans-serif;
            font-size: 1.55rem;
            letter-spacing: 0.12em;
            display: flex;
            justify-content: space-between;
            align-items: center;
            user-select: none;
        }}
        details.banner-accordion summary::-webkit-details-marker {{ display: none; }}
        .accordion-inner {{
            padding: 1.5rem;
            background: var(--parchment-light);
        }}

        /* LOS 10 CAMPOS DEL JSON */
        .schema-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 0.85rem;
        }}
        .schema-card {{
            background: var(--cream);
            border-left: 5px solid var(--mahogany);
            border-top: 1px solid var(--parchment);
            border-right: 1px solid var(--parchment);
            border-bottom: 1px solid var(--parchment);
            padding: 0.75rem 0.9rem;
            display: flex;
            align-items: center;
            gap: 0.7rem;
        }}
        .schema-badge {{
            background: var(--olive-dark);
            color: var(--cream);
            font-family: "Bebas Neue", sans-serif;
            font-size: 1.1rem;
            width: 28px;
            height: 28px;
            display: flex;
            align-items: center;
            justify-content: center;
            flex-shrink: 0;
        }}
        .schema-card strong {{
            display: block;
            font-family: "Oswald", sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            font-size: 0.88rem;
            color: var(--mahogany);
        }}
        .schema-card small {{
            font-size: 0.76rem;
            color: var(--olive-dark);
        }}

        /* PANELES DE GRÁFICOS (6 CLAVE) */
        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
            gap: 1.2rem;
        }}
        .chart-box {{
            background: var(--mahogany);
            color: var(--cream);
            padding: 1.3rem;
            box-shadow: 0 6px 12px rgba(0,0,0,0.2);
        }}
        .chart-box h4 {{
            font-family: "Bebas Neue", sans-serif;
            font-size: 1.32rem;
            letter-spacing: 0.1em;
            color: var(--ochre-light);
            border-bottom: 1px solid rgba(214, 174, 86, 0.35);
            padding-bottom: 0.35rem;
            margin-bottom: 0.9rem;
        }}
        .bar-row {{ margin-bottom: 0.75rem; }}
        .bar-label {{
            display: flex;
            justify-content: space-between;
            font-size: 0.8rem;
            margin-bottom: 0.25rem;
            gap: 0.5rem;
        }}
        .bar-track {{
            background: #3d2116;
            height: 11px;
            padding: 1px;
        }}
        .bar-fill {{ height: 100%; }}

        /* FILTROS Y TABLA DE 10 CAMPOS */
        .filters-strip {{
            display: grid;
            grid-template-columns: 2fr 1fr 1fr 1fr 1fr auto;
            gap: 0.65rem;
            background: var(--parchment);
            padding: 0.9rem;
            margin-bottom: 1rem;
            border: 1px solid var(--olive-dark);
        }}
        @media (max-width: 1024px) {{
            .filters-strip {{ grid-template-columns: 1fr; }}
        }}
        .v-input, .v-select {{
            background: var(--cream);
            border: 1px solid var(--mahogany);
            color: var(--ink-dark);
            font-family: "Courier Prime", monospace;
            font-size: 0.84rem;
            padding: 0.55rem 0.7rem;
            width: 100%;
        }}
        .table-wrap {{ overflow-x: auto; }}
        table {{
            width: 100%;
            border-collapse: collapse;
            background: var(--cream);
            font-size: 0.8rem;
            border: 1px solid var(--mahogany);
        }}
        th {{
            background: var(--olive-dark);
            color: var(--cream);
            font-family: "Oswald", sans-serif;
            font-size: 0.8rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 0.75rem 0.55rem;
            text-align: left;
            white-space: nowrap;
        }}
        td {{
            padding: 0.62rem 0.55rem;
            border-bottom: 1px solid var(--parchment);
            vertical-align: top;
        }}
        tr:hover {{ background: rgba(197, 155, 67, 0.22); }}
        .id-col {{
            font-size: 0.74rem;
            color: var(--olive-dark);
            white-space: nowrap;
        }}
        .badge {{
            font-family: "Oswald", sans-serif;
            font-size: 0.74rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            padding: 0.15rem 0.55rem;
            display: inline-block;
            white-space: nowrap;
        }}
        .crit {{ background: var(--mahogany); color: var(--ochre-light); }}
        .alt {{ background: var(--ochre); color: var(--mahogany); font-weight: 600; }}
        .mig {{ background: var(--parchment); color: var(--ink-dark); }}
        .baix {{ background: var(--olive-dark); color: var(--cream); }}
        .tag {{
            background: var(--parchment-light);
            border: 1px solid var(--olive-dark);
            padding: 0.1rem 0.4rem;
            font-size: 0.75rem;
            white-space: nowrap;
        }}
        .status-line {{
            font-size: 0.85rem;
            font-weight: 700;
            color: var(--mahogany);
            margin-bottom: 0.7rem;
        }}
        .hidden-view {{ display: none; }}
    </style>
</head>
<body>
    <div class="container">
        <header class="vintage-banner banner-mahogany">
            {swirl_izq}
            {swirl_der}
            <div class="banner-content">
                <h1 class="banner-title">BOLETÍN DE INCIDENCIAS TÉCNICAS</h1>
                <div class="banner-sub">ARCHIVO GENERAL · LOS 10 CAMPOS DEL DATASET · {fecha_generacion}</div>
            </div>
        </header>

        <nav class="nav-strip">
            <button class="btn-banner active" onclick="cambiarVista('todo', this)">Vista Completa</button>
            <button class="btn-banner" onclick="cambiarVista('campos', this)">Los 10 Campos</button>
            <button class="btn-banner" onclick="cambiarVista('estadisticas', this)">Estadísticas</button>
            <button class="btn-banner" onclick="cambiarVista('registro', this)">Tabla 10 Campos</button>
            <button class="btn-banner" onclick="toggleDesplegables()">Plegar / Desplegar</button>
        </nav>

        <section class="kpi-grid">
            <div class="kpi-banner banner-parchment">
                <span>Total Expedientes</span>
                <h2>{total}</h2>
            </div>
            <div class="kpi-banner banner-mahogany">
                <span>Prioridad Crítica</span>
                <h2>{criticas}</h2>
            </div>
            <div class="kpi-banner banner-ochre">
                <span>Primera Vegada (Sí)</span>
                <h2>{primera_vez}</h2>
            </div>
            <div class="kpi-banner banner-parchment">
                <span>Grupos Activos</span>
                <h2>{len(cnt_grup)}</h2>
            </div>
        </section>

        <!-- SECCIÓN 1: LOS 10 CAMPOS EXACTOS DEL JSON -->
        <div id="seccion-campos">
            <details class="banner-accordion" open>
                <summary class="banner-parchment">
                    <span>I. ESQUEMA DE DATOS DEL JSON (10 CAMPOS EXACTOS)</span>
                    <span>▼</span>
                </summary>
                <div class="accordion-inner">
                    <div class="schema-grid">
                        <div class="schema-card"><span class="schema-badge">1</span><div><strong>id</strong><small>Clave única compuesta</small></div></div>
                        <div class="schema-card"><span class="schema-badge">2</span><div><strong>registre</strong><small>Número secuencial</small></div></div>
                        <div class="schema-card"><span class="schema-badge">3</span><div><strong>marca_de_temps</strong><small>Fecha y hora de registro</small></div></div>
                        <div class="schema-card"><span class="schema-badge">4</span><div><strong>data_incidencia</strong><small>Fecha de la incidencia</small></div></div>
                        <div class="schema-card"><span class="schema-badge">5</span><div><strong>grup</strong><small>Grupo (A, B, C, D)</small></div></div>
                        <div class="schema-card"><span class="schema-badge">6</span><div><strong>tipus_equip</strong><small>PC, Switch, Projector...</small></div></div>
                        <div class="schema-card"><span class="schema-badge">7</span><div><strong>etiqueta_equip</strong><small>Código WLD / inventario</small></div></div>
                        <div class="schema-card"><span class="schema-badge">8</span><div><strong>descripcio_incidencia</strong><small>Detalle de la avería</small></div></div>
                        <div class="schema-card"><span class="schema-badge">9</span><div><strong>primera_vegada</strong><small>Sí, No, Recurrente...</small></div></div>
                        <div class="schema-card"><span class="schema-badge">10</span><div><strong>prioritat</strong><small>Crítica, Alta, Mig, Baixa</small></div></div>
                    </div>
                </div>
            </details>
        </div>

        <!-- SECCIÓN 2: ANÁLISIS ESTADÍSTICO (LOS 6 INDICADORES CLAVE) -->
        <div id="seccion-estadisticas">
            <details class="banner-accordion" open>
                <summary class="banner-ochre">
                    <span>II. ANÁLISIS ESTADÍSTICO PRINCIPAL</span>
                    <span>▼</span>
                </summary>
                <div class="accordion-inner">
                    <div class="charts-grid">
                        <div class="chart-box">
                            <h4>Prioritat · Nivel de Urgencia</h4>
                            {generar_barras(cnt_prioritat, total, "var(--ochre)")}
                        </div>
                        <div class="chart-box">
                            <h4>Grup · Distribución por Grupo</h4>
                            {generar_barras(cnt_grup, total, "var(--parchment)")}
                        </div>
                        <div class="chart-box">
                            <h4>Tipus Equip · Equipos Afectados</h4>
                            {generar_barras(cnt_tipus, total, "#a3aa7e")}
                        </div>
                        <div class="chart-box">
                            <h4>Data Incidència · Evolución Mensual</h4>
                            {generar_barras(meses_ordenados, total, "#9db37e")}
                        </div>
                        <div class="chart-box">
                            <h4>Primera Vegada · Recurrencia</h4>
                            {generar_barras(cnt_primera, total, "#d9b36c")}
                        </div>
                        <div class="chart-box">
                            <h4>Descripció · Averías Más Frecuentes</h4>
                            {generar_barras(cnt_descripcio, total, "#e0c999")}
                        </div>
                    </div>
                </div>
            </details>
        </div>

        <!-- SECCIÓN 3: LIBRO DE REGISTRO CON LOS 10 CAMPOS -->
        <div id="seccion-registro">
            <details class="banner-accordion" open>
                <summary class="banner-mahogany">
                    <span>III. LIBRO DE REGISTRO (LOS 10 CAMPOS · ÚLTIMAS 200)</span>
                    <span>▼</span>
                </summary>
                <div class="accordion-inner">
                    <div class="filters-strip">
                        <input type="search" class="v-input" id="buscadorTexto" placeholder="Buscar por ID, etiqueta, descripción, fecha..." onkeyup="aplicarFiltros()">
                        <select class="v-select" id="filtroPrioridad" onchange="aplicarFiltros()">
                            <option value="">Prioritat: Todas</option>
                            {opciones_prioridad}
                        </select>
                        <select class="v-select" id="filtroGrupo" onchange="aplicarFiltros()">
                            <option value="">Grup: Todos</option>
                            {opciones_grupo}
                        </select>
                        <select class="v-select" id="filtroEquipo" onchange="aplicarFiltros()">
                            <option value="">Equip: Todos</option>
                            {opciones_equipo}
                        </select>
                        <select class="v-select" id="filtroPrimera" onchange="aplicarFiltros()">
                            <option value="">1ª Vegada: Todas</option>
                            {opciones_primera}
                        </select>
                        <button class="btn-banner" onclick="limpiarFiltros()">Reset</button>
                    </div>

                    <div class="status-line" id="contadorResultados">
                        Mostrando {len(muestra_tabla)} de {len(muestra_tabla)} registros archivados
                    </div>

                    <div class="table-wrap">
                        <table id="tablaIncidencias">
                            <thead>
                                <tr>
                                    <th>1. ID</th>
                                    <th>2. Registre</th>
                                    <th>3. Marca Temps</th>
                                    <th>4. Data Incidència</th>
                                    <th>5. Grup</th>
                                    <th>6. Tipus Equip</th>
                                    <th>7. Etiqueta</th>
                                    <th>8. Descripció</th>
                                    <th>9. 1ª Vegada</th>
                                    <th>10. Prioritat</th>
                                </tr>
                            </thead>
                            <tbody>
                                {"".join(filas_tabla)}
                            </tbody>
                        </table>
                    </div>
                </div>
            </details>
        </div>

        <footer class="vintage-banner banner-parchment" style="padding: 1.2rem;">
            <div class="banner-content">
                <div class="banner-sub" style="letter-spacing: 0.2em;">ARCHIVO TÉCNICO DE INCIDENCIAS · 10 CAMPOS COMPLETOS</div>
            </div>
        </footer>
    </div>

    <script>
        let desplegado = true;

        function toggleDesplegables() {{
            desplegado = !desplegado;
            document.querySelectorAll("details.banner-accordion").forEach(el => {{
                el.open = desplegado;
            }});
        }}

        function cambiarVista(vista, boton) {{
            document.querySelectorAll(".btn-banner").forEach(b => b.classList.remove("active"));
            if (boton) boton.classList.add("active");

            const secCam = document.getElementById("seccion-campos");
            const secEst = document.getElementById("seccion-estadisticas");
            const secReg = document.getElementById("seccion-registro");

            secCam.classList.remove("hidden-view");
            secEst.classList.remove("hidden-view");
            secReg.classList.remove("hidden-view");

            if (vista === "campos") {{
                secEst.classList.add("hidden-view");
                secReg.classList.add("hidden-view");
            }} else if (vista === "estadisticas") {{
                secCam.classList.add("hidden-view");
                secReg.classList.add("hidden-view");
            }} else if (vista === "registro") {{
                secCam.classList.add("hidden-view");
                secEst.classList.add("hidden-view");
            }}
        }}

        function aplicarFiltros() {{
            const texto = document.getElementById("buscadorTexto").value.toLowerCase();
            const prio = document.getElementById("filtroPrioridad").value;
            const grupo = document.getElementById("filtroGrupo").value;
            const equipo = document.getElementById("filtroEquipo").value;
            const primera = document.getElementById("filtroPrimera").value;

            const filas = document.querySelectorAll("#tablaIncidencias tbody tr");
            let visibles = 0;

            filas.forEach(fila => {{
                const coincideTexto = fila.textContent.toLowerCase().includes(texto);
                const coincidePrio = !prio || fila.dataset.prioridad === prio;
                const coincideGrupo = !grupo || fila.dataset.grupo === grupo;
                const coincideEquipo = !equipo || fila.dataset.equipo === equipo;
                const coincidePrimera = !primera || fila.dataset.primera === primera;

                if (coincideTexto && coincidePrio && coincideGrupo && coincideEquipo && coincidePrimera) {{
                    fila.style.display = "";
                    visibles++;
                }} else {{
                    fila.style.display = "none";
                }}
            }});

            document.getElementById("contadorResultados").textContent =
                `Mostrando ${{visibles}} de ${{filas.length}} registros archivados`;
        }}

        function limpiarFiltros() {{
            document.getElementById("buscadorTexto").value = "";
            document.getElementById("filtroPrioridad").value = "";
            document.getElementById("filtroGrupo").value = "";
            document.getElementById("filtroEquipo").value = "";
            document.getElementById("filtroPrimera").value = "";
            aplicarFiltros();
        }}
    </script>
</body>
</html>
"""

    ruta_html.parent.mkdir(parents=True, exist_ok=True)
    with ruta_html.open("w", encoding="utf-8") as f:
        f.write(contenido_html)

    console.print(f"[bold cyan]✔ Informe HTML Vintage Sunburst Banner actualizado:[/] {ruta_html}")


if __name__ == "__main__":
    generar_html_desde_json()