import json
import xml.etree.ElementTree as ET
from pathlib import Path
from rich.console import Console
from rich.panel import Panel

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_XML = BASE_DIR / "xml" / "incidencies.xml"
DEFAULT_JSON = BASE_DIR / "json" / "incidencies.json"

console = Console()


def limpiar(texto: str | None) -> str:
    return texto.strip() if texto else ""


def leer_incidencias_xml(ruta_xml: Path) -> list[dict]:
    """Lee el XML y prepara cada incidencia con un ID único."""
    if not ruta_xml.exists():
        raise FileNotFoundError(f"No se encuentra el archivo XML: {ruta_xml}")

    raiz = ET.parse(ruta_xml).getroot()
    incidencias = []

    for indice, elem in enumerate(raiz.findall(".//incidencia"), start=1):
        marca_temps = limpiar(elem.findtext("marca_de_temps"))
        data_inc = limpiar(elem.findtext("data_incidencia"))
        grup = limpiar(elem.findtext("grup"))
        tipus_equip = limpiar(elem.findtext("tipus_equip"))
        etiqueta = limpiar(elem.findtext("etiqueta_equip"))
        descripcio = limpiar(elem.findtext("descripcio_incidencia"))
        primera = limpiar(elem.findtext("primera_vegada"))
        prioritat = limpiar(elem.findtext("prioritat"))

        # ID único para evitar duplicados al añadir nuevas incidencias
        id_unico = f"{marca_temps}_{data_inc}_{etiqueta}_{descripcio[:25]}"

        incidencias.append({
            "id": id_unico,
            "registre": indice,
            "marca_de_temps": marca_temps,
            "data_incidencia": data_inc,
            "grup": grup,
            "tipus_equip": tipus_equip,
            "etiqueta_equip": etiqueta,
            "descripcio_incidencia": descripcio,
            "primera_vegada": primera,
            "prioritat": prioritat,
        })

    return incidencias


def guardar_json(incidencias: list[dict], ruta_json: Path = DEFAULT_JSON) -> None:
    """Crea o actualiza incidencies.json controlando si ya existe."""
    ruta_json.parent.mkdir(parents=True, exist_ok=True)

    # Caso 1: El archivo NO existe -> lo crea directamente
    if not ruta_json.exists():
        with ruta_json.open("w", encoding="utf-8") as f:
            json.dump(incidencias, f, ensure_ascii=False, indent=4)
        console.print(
            f"[bold green]✔ Archivo JSON creado correctamente:[/] {ruta_json} "
            f"({len(incidencias)} incidencias)"
        )
        return

    # Caso 2: El archivo YA existe -> pregunta qué hacer
    console.print(Panel(
        f"[bold yellow]El archivo '{ruta_json.name}' ya existe.[/]\n"
        "¿Qué deseas hacer?\n"
        "  [bold cyan][1][/] Sobreescribirlo (borra el contenido anterior y escribe todo de nuevo)\n"
        "  [bold cyan][2][/] Añadir solo las nuevas incidencias (conserva existentes y evita duplicados)",
        title="EXPORTACIÓN A JSON",
        border_style="yellow",
    ))

    opcion = input("Elige una opción (1 o 2): ").strip()

    if opcion == "1":
        with ruta_json.open("w", encoding="utf-8") as f:
            json.dump(incidencias, f, ensure_ascii=False, indent=4)
        console.print(
            f"[bold green]✔ Archivo sobreescrito:[/] {len(incidencias)} incidencias guardadas."
        )

    elif opcion == "2":
        try:
            with ruta_json.open("r", encoding="utf-8") as f:
                existentes = json.load(f)
                if not isinstance(existentes, list):
                    existentes = []
        except (json.JSONDecodeError, OSError):
            existentes = []

        ids_existentes = {item.get("id") for item in existentes if isinstance(item, dict)}
        añadidas = 0

        for item in incidencias:
            if item["id"] not in ids_existentes:
                existentes.append(item)
                ids_existentes.add(item["id"])
                añadidas += 1

        with ruta_json.open("w", encoding="utf-8") as f:
            json.dump(existentes, f, ensure_ascii=False, indent=4)

        console.print(
            f"[bold green]✔ Actualización completada:[/] Se han añadido [bold]{añadidas}[/] "
            f"incidencias nuevas (Total en JSON: {len(existentes)})."
        )
    else:
        console.print("[bold red]Opción no válida. No se realizaron cambios en el JSON.[/]")


def exportar_desde_xml(ruta_xml: Path = DEFAULT_XML, ruta_json: Path = DEFAULT_JSON) -> None:
    """Función principal lista para ejecutar sola o importar desde otro script."""
    incidencias = leer_incidencias_xml(ruta_xml)
    guardar_json(incidencias, ruta_json)


if __name__ == "__main__":
    exportar_desde_xml()