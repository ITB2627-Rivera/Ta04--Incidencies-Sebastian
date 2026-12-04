#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ANALIZADOR DE INCIDENCIAS TÉCNICAS
Lee incidencies.xml y muestra un informe visual en la terminal.

Instalación:
    python -m pip install rich

Ejecución desde la raíz del proyecto:
    python "Codigo Python/organizar.py"

También puedes indicar otro XML:
    python "Codigo Python/organizar.py" "xml/otro_archivo.xml"
"""

from __future__ import annotations

import argparse
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from typing import Optional

try:
    from rich import box
    from rich.align import Align
    from rich.columns import Columns
    from rich.console import Console, Group
    from rich.panel import Panel
    from rich.table import Table
    from rich.text import Text
except ImportError:
    print(
        "\nFalta la biblioteca 'rich'. Instálala ejecutando:\n"
        "    python -m pip install rich\n"
    )
    raise SystemExit(1)
from exportar_json import exportar_desde_xml

# ───────────────────────── CONFIGURACIÓN ─────────────────────────

console = Console()
BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_XML = BASE_DIR / "xml" / "incidencies.xml"

COLORES_PRIORIDAD = {
    "crítica": "bold white on red",
    "critica": "bold white on red",
    "alta": "bold black on yellow",
    "mig": "bold black on cyan",
    "media": "bold black on cyan",
    "baixa": "bold white on green",
    "baja": "bold white on green",
}
COLORES_GRAFICO = ["bright_cyan", "magenta", "green", "yellow", "blue", "red"]


# ───────────────────────── UTILIDADES ────────────────────────────

def limpiar(valor: Optional[str]) -> str:
    """Normaliza el texto obtenido del XML."""
    return (valor or "").strip()


def normalizar_prioridad(valor: str) -> str:
    """Unifica variantes habituales de las prioridades."""
    valor = valor.strip().lower()
    equivalencias = {
        "critica": "Crítica",
        "crítica": "Crítica",
        "alta": "Alta",
        "mig": "Media",
        "media": "Media",
        "baixa": "Baja",
        "baja": "Baja",
    }
    return equivalencias.get(valor, valor.capitalize() or "Sin especificar")


def leer_fecha(valor: str) -> tuple[Optional[date], bool]:
    """
    Devuelve (fecha, es_futura_sospechosa).
    Soporta el formato JS ('Wed Oct 21 2026 12:00:00...') y formatos estándar.
    """
    if not valor:
        return None, False

    texto = valor.strip()
    fecha = None

    # 1. Intentar formato largo tipo JavaScript: "Wed Oct 21 2026 ..."
    partes = texto.split()
    if len(partes) >= 4:
        cabecera_js = " ".join(partes[:4])  # Ej: "Wed Oct 21 2026"
        try:
            fecha = datetime.strptime(cabecera_js, "%a %b %d %Y").date()
        except ValueError:
            pass

    # 2. Si no era formato JS, probar formatos numéricos estándar (ej: "13/11/2026")
    if fecha is None:
        solo_fecha = partes[0]
        for formato in ("%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d"):
            try:
                fecha = datetime.strptime(solo_fecha, formato).date()
                break
            except ValueError:
                continue

    if fecha is None:
        return None, False

    sospechosa = fecha.year > date.today().year + 1
    return fecha, sospechosa

def barra(valor: int, total: int, ancho: int = 22) -> Text:
    """Crea una barra de progreso con porcentaje."""
    porcentaje = (valor / total * 100) if total else 0
    llenos = round(ancho * porcentaje / 100)
    texto = Text()
    texto.append("█" * llenos, style="bright_cyan")
    texto.append("░" * (ancho - llenos), style="grey35")
    texto.append(f"  {porcentaje:5.1f}%", style="bold white")
    return texto


def panel_titulo(titulo: str, contenido, color: str = "bright_blue") -> Panel:
    return Panel(
        contenido,
        title=f"[bold {color}]{titulo}[/]",
        title_align="left",
        border_style=color,
        box=box.ROUNDED,
        padding=(1, 2),
    )


# ───────────────────────── LECTURA XML ───────────────────────────

def cargar_incidencias(ruta: Path) -> list[dict]:
    """Lee las incidencias del XML y devuelve registros normalizados."""
    if not ruta.exists():
        raise FileNotFoundError(f"No se encuentra el archivo: {ruta}")

    try:
        raiz = ET.parse(ruta).getroot()
    except ET.ParseError as error:
        raise ValueError(f"El XML no tiene un formato válido: {error}") from error

    registros = []
    for elemento in raiz.findall(".//incidencia"):
        registros.append({
            "fecha_texto": limpiar(elemento.findtext("data_incidencia")),
            "prioridad": normalizar_prioridad(
                limpiar(elemento.findtext("prioritat"))
            ),
            "grupo": limpiar(elemento.findtext("grup")) or "Sin grupo",
            "equipo": limpiar(elemento.findtext("tipus_equip")) or "Sin equipo",
            "primera_vez": limpiar(elemento.findtext("primera_vegada")) or "Sin dato",
            "descripcion": limpiar(
                elemento.findtext("descripcio_incidencia")
            ) or "Sin descripción",
        })

    return registros


# ───────────────────────── PROCESAMIENTO ─────────────────────────

def analizar(registros: list[dict]) -> dict:
    """Valida los datos y calcula las estadísticas sin borrar registros."""
    prioridades = Counter()
    grupos = Counter()
    equipos = Counter()
    primera_vez = Counter()
    meses = Counter()
    criticas = []

    total = len(registros)
    fechas_invalidas = 0
    fechas_sospechosas = 0
    incompletas = 0

    for registro in registros:
        fecha, futura = leer_fecha(registro["fecha_texto"])

        # Solo contamos los fallos para la auditoría, sin hacer 'continue'
        if not registro["fecha_texto"] or fecha is None:
            fechas_invalidas += 1
        elif futura:
            fechas_sospechosas += 1
            meses[fecha.strftime("%Y-%m")] += 1
        else:
            meses[fecha.strftime("%Y-%m")] += 1

        campos_obligatorios = (
            registro["prioridad"],
            registro["grupo"],
            registro["equipo"],
        )
        if any(not campo or campo.startswith("Sin ") for campo in campos_obligatorios):
            incompletas += 1

        # Se incluyen TODAS las incidencias en las estadísticas
        prioridades[registro["prioridad"]] += 1
        grupos[registro["grupo"]] += 1
        equipos[registro["equipo"]] += 1
        primera_vez[registro["primera_vez"]] += 1

        if registro["prioridad"].lower() == "crítica" and len(criticas) < 8:
            criticas.append(registro)

    descartadas = fechas_invalidas + fechas_sospechosas + incompletas

    return {
        "total": total,
        "validas": total,  # Mostramos el total de registros en las gráficas
        "fechas_invalidas": fechas_invalidas,
        "fechas_sospechosas": fechas_sospechosas,
        "incompletas": incompletas,
        "descartadas": descartadas,
        "prioridades": prioridades,
        "grupos": grupos,
        "equipos": equipos,
        "primera_vez": primera_vez,
        "meses": meses,
        "criticas": criticas,
    }


# ───────────────────────── COMPONENTES VISUALES ──────────────────

def crear_cabecera() -> Panel:
    titulo = Text("CENTRO DE ANÁLISIS DE INCIDENCIAS", style="bold white", justify="center")
    subtitulo = Text("SISTEMA DE AUDITORÍA · PROCESAMIENTO XML · INFORME ESTADÍSTICO",
                     style="bright_cyan", justify="center")
    return Panel(
        Group(Align.center(titulo), Align.center(subtitulo)),
        border_style="bright_cyan",
        box=box.DOUBLE,
        padding=(1, 2),
    )


def crear_resumen(datos: dict) -> Panel:
    tabla = Table.grid(expand=True, padding=(0, 2))
    tabla.add_column(ratio=1)
    tabla.add_column(ratio=1)
    tabla.add_column(ratio=1)
    tabla.add_column(ratio=1)

    elementos = [
        ("REGISTROS LEÍDOS", datos["total"], "bright_cyan"),
        ("INCIDENCIAS VÁLIDAS", datos["validas"], "bold green"),
        ("DESCARTADAS", datos["descartadas"], "bold red"),
        ("PRIORIDAD CRÍTICA", datos["prioridades"].get("Crítica", 0), "bold yellow"),
    ]
    tabla.add_row(*[
        Group(
            Align.center(Text(str(valor), style=f"bold {color}")),
            Align.center(Text(etiqueta, style="dim")),
        )
        for etiqueta, valor, color in elementos
    ])
    return panel_titulo("01 · RESUMEN EJECUTIVO", tabla, "bright_cyan")


def crear_auditoria(datos: dict) -> Panel:
    tabla = Table(box=box.SIMPLE, expand=True)
    tabla.add_column("CONTROL", style="white")
    tabla.add_column("REGISTROS", justify="right", style="bold")
    tabla.add_column("RESULTADO", ratio=1)

    filas = [
        ("Datos leídos del XML", datos["total"], "bright_cyan"),
        ("Fechas inválidas o vacías", datos["fechas_invalidas"], "red"),
        ("Fechas futuras sospechosas", datos["fechas_sospechosas"], "yellow"),
        ("Registros incompletos", datos["incompletas"], "yellow"),
        ("Registros válidos", datos["validas"], "green"),
    ]
    for nombre, cantidad, color in filas:
        resultado = "Correcto" if nombre == "Registros válidos" else (
            "Detectado" if cantidad else "Sin incidencias"
        )
        tabla.add_row(nombre, str(cantidad), Text(resultado, style=color))

    return panel_titulo("02 · AUDITORÍA Y CALIDAD DE DATOS", tabla, "yellow")


def crear_grafico_barras(titulo: str, contador: Counter, total: int,
                         limite: Optional[int] = None,
                         color_base: str = "bright_cyan") -> Panel:
    tabla = Table(box=None, expand=True, padding=(0, 1))
    tabla.add_column("CATEGORÍA", ratio=2, overflow="fold")
    tabla.add_column("DISTRIBUCIÓN", ratio=4)
    tabla.add_column("Nº", justify="right", style="bold white")

    elementos = contador.most_common(limite)
    maximo = max((cantidad for _, cantidad in elementos), default=1)

    for indice, (nombre, cantidad) in enumerate(elementos):
        color = COLORES_GRAFICO[indice % len(COLORES_GRAFICO)]
        ancho = 20
        relleno = round(ancho * cantidad / maximo) if maximo else 0
        grafico = Text()
        grafico.append("█" * relleno, style=color)
        grafico.append("░" * (ancho - relleno), style="grey35")
        porcentaje = (cantidad / total * 100) if total else 0
        grafico.append(f"  {porcentaje:.1f}%", style="dim")
        tabla.add_row(nombre, grafico, str(cantidad))

    if not elementos:
        tabla.add_row("Sin datos", "—", "0")

    return panel_titulo(titulo, tabla, color_base)


def crear_prioridades(datos: dict) -> Panel:
    tabla = Table(box=box.SIMPLE, expand=True)
    tabla.add_column("NIVEL", ratio=2)
    tabla.add_column("INCIDENCIAS", justify="right")
    tabla.add_column("PORCENTAJE", ratio=3)

    orden = ["Crítica", "Alta", "Media", "Baja"]
    prioridades = datos["prioridades"]

    for prioridad in orden:
        cantidad = prioridades.get(prioridad, 0)
        if cantidad == 0:
            continue
        estilo = COLORES_PRIORIDAD.get(prioridad.lower(), "white")
        tabla.add_row(
            Text(f" {prioridad.upper()} ", style=estilo),
            str(cantidad),
            barra(cantidad, datos["validas"], 24),
        )

    for prioridad, cantidad in prioridades.most_common():
        if prioridad not in orden:
            tabla.add_row(prioridad, str(cantidad), barra(cantidad, datos["validas"], 24))

    if not prioridades:
        tabla.add_row("Sin datos", "0", "—")

    return panel_titulo("03 · DISTRIBUCIÓN DE PRIORIDADES", tabla, "magenta")


def crear_tendencia(datos: dict) -> Panel:
    meses = sorted(datos["meses"].items())
    tabla = Table(box=None, expand=True)
    tabla.add_column("MES", style="cyan")
    tabla.add_column("ACTIVIDAD", ratio=4)
    tabla.add_column("TOTAL", justify="right", style="bold")

    maximo = max((v for _, v in meses), default=1)
    for mes, cantidad in meses[-8:]:
        largo = round(24 * cantidad / maximo) if maximo else 0
        tabla.add_row(
            mes,
            Text("▰" * largo, style="bright_blue"),
            str(cantidad),
        )

    if not meses:
        tabla.add_row("Sin datos", "—", "0")

    return panel_titulo("06 · EVOLUCIÓN MENSUAL (ÚLTIMOS 8 MESES)", tabla, "blue")


def crear_criticas(datos: dict) -> Panel:
    tabla = Table(box=box.SIMPLE, expand=True)
    tabla.add_column("FECHA", style="cyan", no_wrap=True)
    tabla.add_column("GRUPO", style="yellow")
    tabla.add_column("EQUIPO", style="magenta")
    tabla.add_column("DESCRIPCIÓN", ratio=3, overflow="fold")

    for registro in datos["criticas"]:
        descripcion = registro["descripcion"]
        if len(descripcion) > 75:
            descripcion = descripcion[:72] + "..."
        tabla.add_row(
            registro["fecha_texto"],
            registro["grupo"],
            registro["equipo"],
            descripcion,
        )

    if not datos["criticas"]:
        tabla.add_row("—", "—", "—", "No se han detectado incidencias críticas.")

    return panel_titulo("07 · MUESTRA DE INCIDENCIAS CRÍTICAS", tabla, "red")


# ───────────────────────── INFORME PRINCIPAL ────────────────────

def mostrar_informe(datos: dict, ruta: Path) -> None:
    console.clear()
    console.print()
    console.print(crear_cabecera())
    console.print(
        Align.center(
            Text(f"Archivo analizado: {ruta.name}  ·  {datetime.now():%d/%m/%Y %H:%M}",
                 style="dim")
        )
    )
    console.print()

    console.print(crear_resumen(datos))
    console.print(crear_auditoria(datos))
    console.print()

    panel_prioridades = crear_prioridades(datos)
    panel_grupos = crear_grafico_barras(
        "04 · INCIDENCIAS POR GRUPO", datos["grupos"], datos["validas"], color_base="green"
    )
    console.print(Columns([panel_prioridades, panel_grupos], equal=True, expand=True))
    console.print()

    panel_equipos = crear_grafico_barras(
        "05 · TOP 5 EQUIPOS CON MÁS INCIDENCIAS",
        datos["equipos"], datos["validas"], limite=5, color_base="bright_magenta"
    )
    panel_primera = crear_grafico_barras(
        "08 · ¿ES LA PRIMERA VEZ?",
        datos["primera_vez"], datos["validas"], color_base="bright_yellow"
    )
    console.print(Columns([panel_equipos, panel_primera], equal=True, expand=True))
    console.print()
    console.print(crear_tendencia(datos))
    console.print()
    console.print(crear_criticas(datos))
    console.print()

    porcentaje = (datos["validas"] / datos["total"] * 100) if datos["total"] else 0
    console.print(
        Panel(
            Align.center(
                Text(
                    f"CALIDAD GLOBAL DEL DATASET: {porcentaje:.1f}% de registros válidos",
                    style="bold green" if porcentaje >= 90 else "bold yellow",
                )
            ),
            border_style="green" if porcentaje >= 90 else "yellow",
            box=box.ROUNDED,
        )
    )
    console.print(Align.center(Text("Análisis finalizado · Sistema de incidencias técnicas", style="dim")))
    console.print()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Analiza incidencias técnicas almacenadas en un archivo XML."
    )
    parser.add_argument(
        "xml",
        nargs="?",
        type=Path,
        default=DEFAULT_XML,
        help="Ruta del archivo XML (por defecto: xml/incidencies.xml)",
    )
    args = parser.parse_args()
    ruta = args.xml.expanduser()

    try:
        registros = cargar_incidencias(ruta)
        datos = analizar(registros)
        mostrar_informe(datos, ruta)
        exportar_desde_xml(ruta)
        return 0
    except (FileNotFoundError, ValueError, PermissionError) as error:
        console.print(
            Panel(
                f"[bold red]No se ha podido completar el análisis[/]\n\n{error}",
                title="ERROR",
                border_style="red",
            )
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
