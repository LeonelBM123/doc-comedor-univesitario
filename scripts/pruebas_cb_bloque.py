"""Genera el bloque LaTeX de caja blanca de un CU (formato de 03b_caja_blanca.tex) desde una especificación en Python
y lo inserta con pruebas_cb_insertar.py.

Uso:  python scripts/pruebas_cb_bloque.py <spec.py>

La especificación define CU (p. ej. "02"), NOMBRE (título del caso de uso), RF, FECHA y FUNCIONES, una lista de dict:
  metodo, archivo (ruta desde features/), intro (texto con las decisiones), codigo (líneas con // N), clase (test),
  nodos [(id, x, y, 'cgs'|'cgp'), ...] (Inicio y F se agregan solos: Inicio arriba del primero, F con FINAL=(x,y)),
  final (x, y), aristas [(a, b, etiqueta, ruta)] (ruta = None para recta o texto TikZ con {a}/{b} para la ruta),
  caminos [(camino, entrada, salida, factible)], nota (texto extra de la tabla).
"""
import importlib.util
import os
import subprocess
import sys

spec_path = sys.argv[1]
sp = importlib.util.spec_from_file_location("s", spec_path)
s = importlib.util.module_from_spec(sp)
sp.loader.exec_module(s)
doc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OK = r"\textcolor{green!45!black}{\textbf{CORRECTO}}"

partes = ["% " + "=" * 78, "%% CU-%s. %s: %s" % (s.CU, s.NOMBRE.upper(), " y ".join(f["metodo"] for f in s.FUNCIONES)),
          "% " + "=" * 78, r"\paragraph{9.3.2.0. Caso de uso: %s (CU-%s).}" % (s.NOMBRE, s.CU), ""]
sufijos = "abcdefgh" if len(s.FUNCIONES) > 1 else [""]
for i, f in enumerate(s.FUNCIONES):
    k = sufijos[i]
    met = f["metodo"]
    nodos, aristas = f["nodos"], f["aristas"]
    n_total = len(nodos) + 2
    a_total = len(aristas) + 1
    p_total = sum(1 for n in nodos if n[3] == "cgp")
    v = a_total - n_total + 2
    assert v == p_total + 1, "V(G) no cuadra en %s: A=%d N=%d P=%d" % (met, a_total, n_total, p_total)
    orden = ["Primer", "Segundo", "Tercer"][i] if len(s.FUNCIONES) > 1 else ""
    intro = ("%s método analizado: " % orden if orden else "Método analizado: ") + r"\texttt{%s}. %s Por tanto $V(G)=%d$." % (met, f["intro"], v)
    partes += [intro, "", r"\begin{figure}[H]", r"\caption{Código de \texttt{%s} y sus nodos (CU-%s)}" % (met, s.CU),
               r"\label{fig:cod_cu%s%s}" % (s.CU, k), r"\centering",
               r"\begin{lstlisting}[language=Java, columns=fixed, basicstyle=\ttfamily\fontsize{6.8}{7.6}\selectfont, commentstyle=\bfseries\ttfamily\fontsize{6.8}{7.6}\selectfont, breaklines=false, xleftmargin=0pt]",
               "// Archivo: projects/backend/comedor-uagrm-core/src/main/java/com/comedoruagrm/",
               "//   backend/features/" + f["archivo"]] + f["codigo"] + [r"\end{lstlisting}", "", r"\smallskip",
               r"\noindent\raggedright\textit{Nota.} Elaboración propia a partir del código del \textit{backend}, abreviado. Las dos primeras líneas son la ruta del archivo desde la raíz del repositorio y el número final de cada línea es su nodo en la Figura~\ref{fig:gf_cu%s%s}; \textit{F} es el nodo final." % (s.CU, k),
               r"\end{figure}", "", r"\begin{figure}[H]",
               r"\caption{Grafo de flujo del método \texttt{%s} (CU-%s)}" % (met, s.CU), r"\label{fig:gf_cu%s%s}" % (s.CU, k),
               r"\centering", r"\begin{tikzpicture}"]
    x0, y0 = nodos[0][1], nodos[0][2]
    partes.append(r"\node[cgi] (gI) at (%s,%s) {Inicio};" % (x0, round(y0 + 1.1, 2)))
    for nid, x, y, est in nodos:
        partes.append(r"\node[%s] (g%s) at (%s,%s) {%s};" % (est, nid, x, y, nid))
    partes.append(r"\node[cgf] (gF) at (%s,%s) {F};" % f["final"])
    partes.append(r"\draw[fca] (gI) -- (g%s);" % nodos[0][0])
    for a, b, et, ruta in aristas:
        lab = ""
        if et:
            lab = " node[%s,font=\\scriptsize]{%s}" % ("above" if et == "V" else "right", et)
        if ruta:
            partes.append(r"\draw[fca] " + ruta.format(a="g" + a, b="g" + b) + ";")
        else:
            partes.append(r"\draw[fca] (g%s) --%s (g%s);" % (a, lab, b))
    partes += [r"\end{tikzpicture}", "", r"\smallskip",
               r"\noindent\raggedright\textit{Nota.} Elaboración propia. Los nodos sombreados son de decisión y llevan el número de la instrucción de la Figura~\ref{fig:cod_cu%s%s}. \textit{V} y \textit{F} indican el resultado verdadero o falso de la condición. $V(G)=A-N+2=%d-%d+2=%d$ y $V(G)=P+1=%d+1=%d$." % (s.CU, k, a_total, n_total, v, p_total, v),
               r"\end{figure}", ""]
    titulo = "Caminos básicos y casos de prueba de CU-%s%s (caja blanca)" % (s.CU, (", " + f["titulo"]) if f.get("titulo") else "")
    factibles = sum(1 for c in f["caminos"] if c[3])
    resumen = ("los %d caminos son factibles" % factibles) if factibles == len(f["caminos"]) else (
        "%d caminos son factibles y %d no" % (factibles, len(f["caminos"]) - factibles))
    nota = r"\textit{Nota.} Elaboración propia a partir de %s. $V(G)=%d$: %s. %s«?» indica que la variable no influye en el camino. Resultado: ejecución con JUnit y Mockito de \texttt{%s} el %s%s." % (
        s.RF, v, resumen, (f.get("nota", "") + " ") if f.get("nota") else "", f["clase"], s.FECHA,
        "" if factibles == len(f["caminos"]) else "; los caminos no factibles no se ejecutan")
    partes += [r"\refstepcounter{table}\label{tab:cb_cu%s%s}" % (s.CU, k),
               r"\addcontentsline{lot}{table}{\protect\numberline{\thetable}%s}" % titulo,
               r"\noindent\textbf{Tabla~\thetable}\par\nopagebreak", r"\noindent\textit{%s}\par\nopagebreak" % titulo,
               r"\begingroup\footnotesize\linespread{1}\selectfont", r"\setlength{\LTleft}{0pt}\setlength{\LTright}{\fill}",
               r"\begin{longtable}{>{\raggedright\arraybackslash}p{2.5cm} >{\raggedright\arraybackslash}p{3.8cm} >{\raggedright\arraybackslash}p{4.6cm} >{\raggedright\arraybackslash}p{2.3cm}}",
               r"\toprule", r"\textbf{Camino} & \textbf{Entrada} & \textbf{Salida} & \textbf{Resultado} \\", r"\midrule", r"\endfirsthead",
               r"\toprule", r"\textbf{Camino} & \textbf{Entrada} & \textbf{Salida} & \textbf{Resultado} \\", r"\midrule", r"\endhead",
               r"\midrule", r"\multicolumn{4}{r}{\textit{Continúa en la siguiente página}} \\", r"\endfoot", r"\bottomrule",
               r"\multicolumn{4}{p{\dimexpr13.2cm+6\tabcolsep\relax}}{%s} \\" % nota, r"\endlastfoot"]
    for camino, entrada, salida, factible in f["caminos"]:
        partes.append("%s & %s & %s & %s \\\\" % (camino, entrada if factible else "---", salida,
                                                  OK if factible else "No factible"))
    partes += [r"\end{longtable}", r"\endgroup", r"\addtocounter{table}{-1}", r"\vspace{-0.5\baselineskip}", ""]

salida = os.path.splitext(spec_path)[0] + ".tex"
open(salida, "w", encoding="utf-8").write("\n".join(partes) + "\n")
subprocess.run([sys.executable, os.path.join(doc, "scripts", "pruebas_cb_insertar.py"), salida], check=True)
