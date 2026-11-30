"""Pasa los casos de caja negra de un CU (docs/pruebas-caja-negra/CUxx - Nombre.md del software) al documento.

Uso:  python scripts/pruebas_cn_a_latex.py <ruta del .md> [<ruta del repo del documento>]

* Copia cada captura referenciada a images/ como JPG con el número siguiente al último
  (NNN_CN_CU-XX_<Caso>_<nombre>.jpg), igual que las de Mauro.
* Genera el \\paragraph del CU con una longtable por caso (misma estructura que 03a_caja_negra.tex) y lo inserta
  en orden numérico; si el CU ya estaba, lo reemplaza (las imágenes viejas de ese CU se reutilizan por nombre).
* Agrega o actualiza la fila del CU en la tabla resumen tab:cn_resumen de 03_pruebas_realizadas.tex.
"""
import glob
import os
import re
import sys

from PIL import Image

md_path = sys.argv[1]
doc = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CN = os.path.join(doc, "secciones", "11_capitulo9_pruebas", "03a_caja_negra.tex")
RES = os.path.join(doc, "secciones", "11_capitulo9_pruebas", "03_pruebas_realizadas.tex")
IMG = os.path.join(doc, "images")
md_dir = os.path.dirname(md_path)


def tex(s):
    """Escapa texto del md a LaTeX: `código`, **negrita**, <br>, caracteres especiales."""
    partes = re.split(r"(`[^`]*`)", s)
    out = []
    for p in partes:
        if p.startswith("`") and p.endswith("`"):
            c = p[1:-1]
            c = c.replace("\\", r"\textbackslash{}").replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")
            c = c.replace("#", r"\#").replace("$", r"\$").replace("{", r"\{").replace("}", r"\}")
            c = c.replace("/", r"/\allowbreak{}")
            out.append(r"\texttt{%s}" % c)
        else:
            p = p.replace("\\", r"\textbackslash{}")
            for a, b in (("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("$", r"\$"), ("_", r"\_"),
                         ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")):
                p = p.replace(a, b)
            p = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", p)
            p = p.replace("<br>", r"\newline ")
            out.append(p)
    return "".join(out)


def figuras(celda, cu, caso_letra, numeros):
    """Convierte las imágenes ![x](ruta) de la celda en minipage con \\fcolorbox, copiando cada una a images/."""
    rutas = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", celda)
    if not rutas:
        return "{" + tex(celda) + "}"
    bloques = []
    for r in rutas:
        nombre = os.path.splitext(os.path.basename(r))[0].replace("-", "_")
        base = "CN_%s_%s" % (cu, nombre)
        existentes = glob.glob(os.path.join(IMG, "*_" + base + ".jpg"))
        if existentes:
            destino = existentes[0]
        else:
            numeros[0] += 1
            destino = os.path.join(IMG, "%03d_%s.jpg" % (numeros[0], base))
        im = Image.open(os.path.join(md_dir, r.replace("%20", " ")))
        if im.mode in ("RGBA", "P"):
            fondo = Image.new("RGB", im.size, "white")
            fondo.paste(im.convert("RGBA"), mask=im.convert("RGBA").split()[-1])
            im = fondo
        im.convert("RGB").save(destino, "JPEG", quality=88)
        bloques.append(r"\fcolorbox{gray}{white}{\includegraphics[width=0.93\linewidth,height=4.8cm,"
                       r"keepaspectratio]{images/%s}}\vspace{2pt}" % os.path.basename(destino))
    return ("{\\begin{minipage}[t]{\\linewidth}\\strut\\par\\vspace{3pt}" + "\\par\\vspace{3pt}".join(bloques)
            + "\\end{minipage}}")


texto = open(md_path, encoding="utf-8").read()
titulo = re.search(r"^# (CU-\d+)\. (.+)$", texto, re.M)
cu, nombre_cu = titulo.group(1), titulo.group(2).strip()
nn = cu.split("-")[1]
casos = re.split(r"^### Caso ([A-Z])\s*$", texto, flags=re.M)[1:]

ultimos = [int(os.path.basename(f)[:3]) for f in glob.glob(os.path.join(IMG, "[0-9][0-9][0-9]_*"))]
numeros = [max(ultimos)]

bloque = [r"\paragraph{%s. %s.}\label{sec:cn_cu%s} " % (cu, tex(nombre_cu), nn), ""]
veredictos = []
for i in range(0, len(casos), 2):
    letra, cuerpo = casos[i], casos[i + 1]
    filas = {}
    for linea in cuerpo.splitlines():
        m = re.match(r"^\| ([^|]+?) \| (.*) \|\s*$", linea)
        if m and m.group(1) not in ("Campo", "---"):
            filas[m.group(1).strip()] = m.group(2).strip()
    nombre_caso = tex(filas["Nombre del caso de prueba"])
    veredicto = "INCORRECTO" if "incorrecto" in filas["Resultado de prueba"].lower() else "CORRECTO"
    veredictos.append(veredicto)
    color = "red!70!black" if veredicto == "INCORRECTO" else "green!45!black"
    etq = "tab:cn_cu%s_%s" % (nn, letra.lower())
    celdas = []
    for campo in ("Nombre del caso de prueba", "Descripción", "Precondición", "Datos de entrada",
                  "Condición de ejecución", "Captura de imagen inicial", "Pasos", "Resultado esperado",
                  "Resultado obtenido", "Captura de imagen final"):
        valor = filas.get(campo, "No aplica")
        if campo.startswith("Captura"):
            celdas.append("%s & %s \\\\" % (campo, figuras(valor, cu, letra, numeros)))
        else:
            celdas.append("%s & {%s} \\\\" % (campo, tex(valor)))
    celdas.append("Resultado de prueba & {\\textcolor{%s}{\\textbf{%s}}} \\\\" % (color, veredicto))
    bloque += [
        r"\refstepcounter{table}\label{%s}" % etq,
        r"\addcontentsline{lot}{table}{\protect\numberline{\thetable}%s}" % nombre_caso,
        r"\noindent\textbf{Tabla~\thetable}\par\nopagebreak",
        r"\noindent\textit{%s}\par\nopagebreak" % nombre_caso,
        r"\begingroup\footnotesize\linespread{1}\selectfont",
        r"\setlength{\LTleft}{0pt}\setlength{\LTright}{\fill}",
        r"\begin{longtable}{>{\raggedright\arraybackslash}p{3.6cm} >{\raggedright\arraybackslash}p{11.4cm}}",
        r"\toprule", r"\textbf{Campo} & \textbf{Contenido} \\", r"\midrule", r"\endfirsthead",
        r"\toprule", r"\textbf{Campo} & \textbf{Contenido} \\", r"\midrule", r"\endhead",
        r"\midrule", r"\multicolumn{2}{r}{\textit{Continúa en la siguiente página}} \\", r"\endfoot",
        r"\bottomrule",
        r"\multicolumn{2}{l}{\textit{Nota.} Elaboración propia a partir de la ejecución de la prueba.} \\",
        r"\endlastfoot",
    ] + celdas + [r"\end{longtable}", r"\endgroup", r"\addtocounter{table}{-1}", r"\vspace{-0.5\baselineskip}", ""]
bloque_txt = "\n".join(bloque) + "\n"

# Inserta o reemplaza el bloque del CU en orden numérico.
cn = open(CN, encoding="utf-8").read()
partes = re.split(r"(?=^\\paragraph\{CU-\d+\.)", cn, flags=re.M)
cabeza, cus = partes[0], partes[1:]
cus = [p for p in cus if not p.startswith(r"\paragraph{%s." % cu)]
cus.append(bloque_txt)
cus.sort(key=lambda p: int(re.match(r"\\paragraph\{CU-(\d+)", p).group(1)))
cus = [p if p.endswith("\n\n") else p.rstrip("\n") + "\n\n" for p in cus]
open(CN, "w", encoding="utf-8", newline="\n").write(cabeza + "".join(cus).rstrip("\n") + "\n")

# Tabla resumen.
res = open(RES, encoding="utf-8").read()
n = len(veredictos)
ok = veredictos.count("CORRECTO")
resultado = ("%d correctos" % ok) if ok == n else ("%d correctos, %d incorrectos" % (ok, n - ok))
fila = "%s & %s & %d & %s \\\\" % (cu, tex(nombre_cu), n, resultado)
ini = res.index(r"\label{tab:cn_resumen}")
mid = res.index(r"\midrule", ini) + len(r"\midrule") + 1
fin = res.index(r"\midrule", mid)
filas = [f for f in res[mid:fin].splitlines() if f.strip() and not f.startswith(cu + " &")]
filas.append(fila)
filas.sort(key=lambda f: int(re.match(r"CU-(\d+)", f).group(1)))
total_casos = sum(int(f.split("&")[2]) for f in filas)
total_ok = sum(int(re.search(r"(\d+) correctos", f).group(1)) for f in filas)
res = res[:mid] + "\n".join(filas) + "\n" + res[fin:]
res = re.sub(r"\\textbf\{Total\} & & \\textbf\{\d+\} & \\textbf\{[^}]*\}",
             lambda m: r"\textbf{Total} & & \textbf{%d} & \textbf{%s}" % (
                 total_casos, ("%d correctos" % total_ok) if total_ok == total_casos
                 else "%d correctos, %d incorrectos" % (total_ok, total_casos - total_ok)), res)
open(RES, "w", encoding="utf-8", newline="\n").write(res)
print("%s: %d casos (%s); imágenes hasta %03d" % (cu, n, resultado, numeros[0]))
