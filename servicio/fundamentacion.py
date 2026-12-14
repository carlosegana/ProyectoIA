"""Comprueba que una respuesta se apoya en los fragmentos recuperados. Autor: Carlos Egaña.

Son reglas mecánicas: ven cifras en dígitos, nombres de documento, citas [n] que no existen y
respuestas sin ningún fragmento. No ven una afirmación agregada sin cifras, una cifra escrita
con letras ni una cifra que sí aparece en el apoyo pero con otro significado.
No importa nada de la cadena, para poder probarla sola.
"""

import re

CIFRAS = re.compile(r"\d+")
DOCUMENTOS = re.compile(r"[\w\-]+\.(?:pdf|docx?|txt|md)", re.I)
CITAS = re.compile(r"\[(\d+)\]")
MARCADORES = re.compile(r"^\s*\d+[.)]\s", re.M)


def problemas_de_respaldo(respuesta, fragmentos, sin_informacion):
    """Devuelve una lista de (codigo, detalle); vacía si la respuesta se sostiene."""
    problemas = []
    if not fragmentos and respuesta != sin_informacion:
        problemas.append(("sin_respaldo", "responde sin ningun fragmento"))
    apoyo = " ".join(f["texto"] for f in fragmentos)
    cifras_apoyo = set(CIFRAS.findall(apoyo))
    # el contenido que se compara: sin nombres de documento, sin [n] y sin marcadores de lista
    contenido = MARCADORES.sub("", CITAS.sub("", DOCUMENTOS.sub("", respuesta)))
    for cifra in dict.fromkeys(CIFRAS.findall(contenido)):
        if cifra not in cifras_apoyo:
            problemas.append(("cifra_inventada", f"{cifra} no esta en el apoyo"))
    fuentes = {f["fuente"] for f in fragmentos}
    for nombre in dict.fromkeys(DOCUMENTOS.findall(respuesta)):
        if nombre not in fuentes:
            problemas.append(("fuente_inventada", f"{nombre} no se recupero"))
    for numero in dict.fromkeys(int(n) for n in CITAS.findall(respuesta)):
        if not 1 <= numero <= len(fragmentos):
            problemas.append(("cita_inventada", f"[{numero}] no existe en el contexto"))
    return problemas
