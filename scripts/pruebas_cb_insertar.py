"""Inserta (o reemplaza) el bloque de caja blanca de un CU en 03b_caja_blanca.tex en orden numérico.

Uso:  python scripts/pruebas_cb_insertar.py <bloque.tex> [<ruta del repo del documento>]

El bloque empieza con su cabecera de comentario «% ====...» / «% CU-XX. ...» / «% ====...» y contiene un
\\paragraph{9.3.2.N. Caso de uso: ... (CU-XX).}. Después de insertar, renumera todos los 9.3.2.N en orden y
actualiza en la cabecera del archivo la cantidad de caminos factibles (filas con CORRECTO o INCORRECTO).
"""
import os
import re
import sys

bloque_path = sys.argv[1]
doc = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CB = os.path.join(doc, "secciones", "11_capitulo9_pruebas", "03b_caja_blanca.tex")

SEP = "% " + "=" * 78 + "\n"
bloque = open(bloque_path, encoding="utf-8").read().replace("\r\n", "\n").strip("\n") + "\n\n"
cu = int(re.search(r"^% CU-(\d+)\.", bloque, re.M).group(1))

texto = open(CB, encoding="utf-8").read().replace("\r\n", "\n")
# Partes: cabecera del archivo y un trozo por cada «SEP % CU-XX ...» (un CU puede tener varios trozos).
trozos = re.split(r"(?=^% =+\n% CU-\d+\.)", texto, flags=re.M)
cabeza, resto = trozos[0], trozos[1:]
num = lambda t: int(re.search(r"^% CU-(\d+)\.", t, re.M).group(1))
resto = [t for t in resto if num(t) != cu]
resto.append(bloque)
resto.sort(key=num)  # sort estable: los trozos de un mismo CU conservan su orden
resto = [t.rstrip("\n") + "\n\n" for t in resto]
texto = cabeza + "".join(resto).rstrip("\n") + "\n"

contador = iter(range(1, 1000))
texto = re.sub(r"\\paragraph\{9\.3\.2\.\d+\.", lambda m: r"\paragraph{9.3.2.%d." % next(contador), texto)
caminos = len(re.findall(r"\\textbf\{(?:IN)?CORRECTO\}\}", texto))
texto = re.sub(r"\(pruebas \*CajaBlancaTest del backend, \d+ caminos factibles",
               "(pruebas *CajaBlancaTest del backend, %d caminos factibles" % caminos, texto)
open(CB, "w", encoding="utf-8", newline="\n").write(texto)
print("CU-%02d insertado; %d caminos factibles en total" % (cu, caminos))
