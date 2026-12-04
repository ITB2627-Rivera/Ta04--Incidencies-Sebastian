import csv
import xml.etree.ElementTree as ET
from pathlib import Path

# Archivos de entrada y salida
archivo_csv = "dades/incidencies.csv"
archivo_xml = "xml/incidencies.xml"

# Traducción de los encabezados del CSV a etiquetas XML válidas
nombres_xml = {
    "Marca de temps": "marca_de_temps",
    "Nom complert de qui reporta.": "nom_reporta",
    "Email o telèfon": "email_telefon",
    "Grup": "grup",
    "Data de l'incidencia": "data_incidencia",
    "Hora de l'incidencia": "hora_incidencia",
    "Tipus d'equip (PC, impressora, projector...)": "tipus_equip",
    "Etiqueta de l'equip": "etiqueta_equip",
    "Descripció de l'incidencia": "descripcio_incidencia",
    "¿Es la primera vegada que ocurreix? ": "primera_vegada",
    "Prioritat de l'incidencia ": "prioritat"
}

# Crear el elemento raíz del XML
raiz = ET.Element("incidencies")

total_incidencies = 0

# Abrir y leer el CSV
with open(archivo_csv, mode="r", encoding="utf-8-sig", newline="") as fitxer:
    lector = csv.DictReader(fitxer, delimiter=",")

    # Comprobar que los encabezados del CSV son los esperados
    if lector.fieldnames is None:
        raise ValueError("El archivo CSV está vacío o no tiene encabezados.")

    encabezados_desconocidos = [
        nombre for nombre in lector.fieldnames
        if nombre not in nombres_xml
    ]

    encabezados_faltantes = [
        nombre for nombre in nombres_xml
        if nombre not in lector.fieldnames
    ]

    if encabezados_desconocidos or encabezados_faltantes:
        raise ValueError(
            "Los encabezados del CSV no coinciden con los esperados.\n"
            f"Encabezados desconocidos: {encabezados_desconocidos}\n"
            f"Encabezados que faltan: {encabezados_faltantes}"
        )

    # Convertir cada fila del CSV en una incidencia XML
    for fila in lector:
        incidencia = ET.SubElement(raiz, "incidencia")

        for nombre_csv, valor in fila.items():
            etiqueta = nombres_xml[nombre_csv]

            campo = ET.SubElement(incidencia, etiqueta)
            campo.text = valor if valor is not None else ""

        total_incidencies += 1

# Crear el árbol XML
arbol = ET.ElementTree(raiz)

# Aplicar sangría para que el XML sea legible
ET.indent(arbol, space="    ")

# Guardar el archivo XML con declaración y codificación UTF-8
arbol.write(
    archivo_xml,
    encoding="utf-8",
    xml_declaration=True
)

# Comprobar que el XML generado se puede leer correctamente
arbol_comprovat = ET.parse(archivo_xml)
arrel = arbol_comprovat.getroot()

# Mostrar el resultado de la conversión
print("Conversión realizada correctamente.")
print(f"Incidencias convertidas: {total_incidencies}")
print(f"Incidencias en el XML: {len(arrel.findall('incidencia'))}")

if len(arrel.findall("incidencia")) == total_incidencies:
    print("Comprobación correcta: todas las incidencias se han guardado.")
else:
    print("Error: el número de incidencias no coincide.")

print(f"Archivo generado: {archivo_xml}")