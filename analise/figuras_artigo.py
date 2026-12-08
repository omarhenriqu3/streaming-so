#!/usr/bin/env python3
"""Figuras e tabelas do artigo (formato SBC) para duas rodadas analisadas separadamente.

Uso:
    python3 analise/figuras_artigo.py --rodadas 7 8 --saida latex/figuras
    # coleta definitiva (30 repetições, uma única rodada):
    python3 analise/figuras_artigo.py --rodadas 9 --saida latex/figuras

Gera: fig_espera.pdf, fig_p99.pdf, fig_custo_p99.pdf, fig_timeline.pdf (e .png) e as tabelas
tab_espera.tex, tab_p99.tex, tab_custo.tex, tab_degrau.tex (decimais com vírgula).
Cada rodada é tratada separadamente (sem agregar). Células: mediana [Q1; Q3] entre execuções.
"""
import argparse
import glob
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

RAIZ = pathlib.Path(__file__).resolve().parent.parent
MODOS = ["sem_isolamento", "affinity", "cgroup", "prioridade", "adaptativo"]
ROT = {"sem_isolamento": "Sem isolamento", "affinity": "Afinidade", "cgroup": "cgroups",
       "prioridade": "Prioridade", "adaptativo": "Adaptativo"}
COR = {"sem_isolamento": "#2a78d6", "affinity": "#eb6834", "cgroup": "#1baf7a", "prioridade": "#b07d00",
       "adaptativo": "#8f4fd6"}
MARC = {"sem_isolamento": "o", "affinity": "s", "cgroup": "^", "prioridade": "D", "adaptativo": "P"}
plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e6e5e1", "grid.linewidth": .6, "axes.axisbelow": True})


def virg(x, nd=2):
    return "--" if pd.isna(x) else f"{x:.{nd}f}".replace(".", ",")


def carregar(r):
    arqs = sorted(glob.glob(str(RAIZ / f"resultados/brutos/rodada{r}_*.csv")))
    arqs = [a for a in arqs if not a.endswith("_meta.json")]
    d = pd.concat([pd.read_csv(a) for a in arqs], ignore_index=True)
    return d[d.descartada != "sim"].copy()


def tri(x):
    x = np.asarray(x, float)
    return np.median(x), np.percentile(x, 25), np.percentile(x, 75)


def figura_nivel(dados, col, ylabel, nome, saida, log=False):
    fig, axs = plt.subplots(1, len(dados), figsize=(3.5 * len(dados), 2.5), sharey=True)
    axs = np.atleast_1d(axs)
    for ax, (r, d) in zip(axs, dados.items()):
        niveis = sorted(d.nivel_contencao.unique())
        for i, m in enumerate(MODOS):
            xs, med, lo, hi = [], [], [], []
            for n in niveis:
                v = d[(d.modo == m) & (d.nivel_contencao == n)][col].dropna()
                if v.empty:
                    continue
                a, b, c = tri(v)
                xs.append(n + (i - 2) * 0.07 * max(niveis) / 8)
                med.append(a), lo.append(a - b), hi.append(c - a)
            ax.errorbar(xs, med, yerr=[lo, hi], color=COR[m], marker=MARC[m], ms=4, lw=1.1, capsize=2,
                        label=ROT[m])
        ax.set_title(f"Rodada {r}" if len(dados) > 1 else "", loc="left", fontsize=9)
        ax.set_xlabel("Processos do stress-ng")
        ax.set_xticks(niveis)
        if log:
            ax.set_yscale("log")
    axs[0].set_ylabel(ylabel)
    axs[-1].legend(frameon=False, fontsize=7, loc="upper left")
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(saida / f"{nome}.{ext}", dpi=200)
    plt.close(fig)


def tabela_larga(dados, col, nd, legenda, rotulo, saida, arq):
    niveis = sorted(next(iter(dados.values())).nivel_contencao.unique())
    L = [r"\begin{table*}[t]", r"\centering", r"\footnotesize",
         rf"\caption{{{legenda}}}", rf"\label{{{rotulo}}}",
         (r"\begin{tabular}{llcccc}" if len(dados) > 1 else r"\begin{tabular}{lcccc}"), r"\toprule",
         r"\textbf{Modo} & " + (r"\textbf{Rod.} & " if len(dados) > 1 else "") + " & ".join(rf"\textbf{{{n} proc.}}" for n in niveis) + r" \\",
         r"\midrule"]
    for m in MODOS:
        for k, (r, d) in enumerate(dados.items()):
            cel = []
            for n in niveis:
                v = d[(d.modo == m) & (d.nivel_contencao == n)][col].dropna()
                if v.empty:
                    cel.append("--")
                    continue
                a, b, c = tri(v)
                cel.append(f"{virg(a, nd)} [{virg(b, nd)}; {virg(c, nd)}]")
            nome = ROT[m] if k == 0 else ""
            L.append((f"{nome} & R{r} & " if len(dados) > 1 else f"{nome} & ") + " & ".join(cel) + r" \\")
        if m != MODOS[-1]:
            L.append(r"\addlinespace[2pt]")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table*}"]
    (saida / arq).write_text("\n".join(L) + "\n")


def tabela_custo(dados, nivel, saida):
    L = [r"\begin{table*}[t]", r"\centering", r"\footnotesize",
         rf"\caption{{CPU obtida pela carga concorrente (n\'ucleos) e vaz\~ao (req/s) no n\'ivel {nivel}. "
         r"C\'elulas: mediana [Q1; Q3] entre execu\c{c}\~oes.}",
         r"\label{tab:custo}", (r"\begin{tabular}{lcccc}" if len(dados) > 1 else r"\begin{tabular}{lccc}"), r"\toprule",
         r"\textbf{Modo} & " + (r"\textbf{Rod.} & " if len(dados) > 1 else "") + r"\textbf{P99 (ms)} & \textbf{CPU da carga} & \textbf{Vaz\~ao (req/s)} \\",
         r"\midrule"]
    for m in MODOS:
        for k, (r, d) in enumerate(dados.items()):
            x = d[(d.modo == m) & (d.nivel_contencao == nivel)]
            f = lambda c, nd: "{} [{}; {}]".format(*[virg(v, nd) for v in tri(x[c].dropna())])
            L.append(f"{ROT[m] if k == 0 else ''} & {('R' + str(r) + ' & ') if len(dados) > 1 else ''}{f('lat_p99_ms', 2)} & {f('cpu_carga_cpus', 2)} & "
                     f"{f('thr_req_s', 1)} " + r"\\")
        if m != MODOS[-1]:
            L.append(r"\addlinespace[2pt]")
    L += [r"\bottomrule", r"\end{tabular}", r"\end{table*}"]
    (saida / "tab_custo.tex").write_text("\n".join(L) + "\n")


def fig_custo_p99(dados, nivel, saida):
    fig, axs = plt.subplots(1, len(dados), figsize=(3.5 * len(dados), 2.6), sharey=True)
    axs = np.atleast_1d(axs)
    for ax, (r, d) in zip(axs, dados.items()):
        for m in MODOS:
            x = d[(d.modo == m) & (d.nivel_contencao == nivel)]
            ax.scatter(x.cpu_carga_cpus, x.lat_p99_ms, color=COR[m], marker=MARC[m], s=22, alpha=.85,
                       label=ROT[m])
        ax.set_title(f"Rodada {r}" if len(dados) > 1 else "", loc="left", fontsize=9)
        ax.set_xlabel("CPU obtida pela carga (núcleos)")
    axs[0].set_ylabel(f"P99 (ms), nível {nivel}")
    axs[-1].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(saida / f"fig_custo_p99.{ext}", dpi=200)
    plt.close(fig)


def fig_timeline(dados, saida, run_id=None):
    cand = None
    for r, d in dados.items():
        c = d[(d.modo == "adaptativo") & (d.nivel_contencao == d.nivel_contencao.max()) & (d.ctl_acoes > 0)]
        if run_id:
            c = c[c.run_id == run_id]
        if not c.empty:
            cand = c.iloc[0]
            break
    if cand is None:
        return
    f = RAIZ / f"resultados/brutos/controlador/{cand.run_id}.csv"
    c = pd.read_csv(f)
    mt = glob.glob(str(RAIZ / f"resultados/brutos/rodada{int(cand.rodada)}_*_meta.json"))
    ar = json.load(open(mt[0]))["args"] if mt else {}
    aq = ar.get("warmup", 2)
    alto, baixo = ar.get("ctl_alto", 0.02) * 1000, ar.get("ctl_baixo", 0.005) * 1000
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(3.4, 3.0), sharex=True, gridspec_kw={"height_ratios": [3, 1.4]})
    for a in (a1, a2):
        a.axvline(aq, color="#999", lw=1, ls="--")
    a1.plot(c.t_s, c.sinal * 1000, color=COR["adaptativo"], lw=1.2)
    a1.axhline(alto, color="#999", lw=.8, ls=":")
    a1.axhline(baixo, color="#999", lw=.8, ls=":")
    tr = a1.get_yaxis_transform()
    a1.text(1.015, alto, f"alto ({alto:g})", transform=tr, ha="left", va="center", fontsize=6, color="#555", clip_on=False)
    a1.text(1.015, baixo, f"baixo ({baixo:g})", transform=tr, ha="left", va="center", fontsize=6, color="#555", clip_on=False)
    a1.text(aq - .3, a1.get_ylim()[1] * .97, "cliente inicia", fontsize=6.5, color="#555", rotation=90, ha="right", va="top")
    a1.set_ylabel("Espera (ms/s)")
    a2.step(c.t_s, c.passo, where="post", color="#222", lw=1.3)
    a2.set_ylabel("Degrau")
    a2.set_yticks(sorted(c.passo.unique()))
    a2.set_xlabel("Tempo desde o início da execução (s)")
    fig.tight_layout(rect=[0, 0, 0.88, 1])
    for ext in ("pdf", "png"):
        fig.savefig(saida / f"fig_timeline.{ext}", dpi=200)
    plt.close(fig)
    print("timeline:", cand.run_id, "nivel", int(cand.nivel_contencao))


def tabela_degrau(dados, saida):
    d = pd.concat(dados.values(), ignore_index=True)
    a = d[(d.modo == "adaptativo") & (d.nivel_contencao >= 2)].copy()
    a["passo"] = a.ctl_passo_final.fillna(0).astype(int)
    rot = {0: "0 (sem a\\c{c}\\~ao)", 1: "1 (s\\'o pesos)", 2: "2 (teto 50\\%)", 3: "3 (teto 25\\%)",
           4: "4 (teto 10\\%)"}
    L = [r"\begin{table}[t]", r"\centering", r"\footnotesize",
         r"\caption{Adaptativo: degrau em que o controlador terminou cada execu\c{c}\~ao, por n\'ivel. "
         r"P99 e CPU da carga: medianas. An\'alise explorat\'oria.}", r"\label{tab:degrau}",
         r"\begin{tabular}{clcccc}", r"\toprule",
         r"\textbf{N\'ivel} & \textbf{Degrau} & \textbf{Exec.} & \textbf{P99 (ms)} & \textbf{CPU} & \textbf{Espera} \\",
         r"\midrule"]
    for (n, p), g in a.groupby(["nivel_contencao", "passo"]):
        L.append(f"{n} & {rot[p]} & {len(g)} & {virg(g.lat_p99_ms.median())} & {virg(g.cpu_carga_cpus.median())} & "
                 f"{virg(g.wait_nginx_ms_por_s.median(), 1)} " + r"\\")
    L += [r"\bottomrule", r"\end{tabular}",
          r"\par\vspace{2pt}{\scriptsize CPU em n\'ucleos; espera em ms/s.}", r"\end{table}"]
    (saida / "tab_degrau.tex").write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rodadas", nargs="+", type=int, required=True)
    ap.add_argument("--saida", default="latex/figuras")
    ap.add_argument("--nivel-max", type=int, default=8)
    ap.add_argument("--run-timeline", default=None)
    a = ap.parse_args()
    saida = pathlib.Path(a.saida)
    saida.mkdir(parents=True, exist_ok=True)
    dados = {r: carregar(r) for r in a.rodadas}
    figura_nivel(dados, "wait_nginx_ms_por_s", "Espera do Nginx (ms/s)", "fig_espera", saida)
    figura_nivel(dados, "lat_p99_ms", "P99 da latência (ms)", "fig_p99", saida)
    fig_custo_p99(dados, a.nivel_max, saida)
    fig_timeline(dados, saida, a.run_timeline)
    tabela_larga(dados, "wait_nginx_ms_por_s", 2, "Espera do worker do Nginx na fila (ms/s): mediana [Q1; Q3].",
                 "tab:espera", saida, "tab_espera.tex")
    tabela_larga(dados, "lat_p99_ms", 2, "P99 da lat\\^encia (ms): mediana [Q1; Q3].", "tab:p99", saida,
                 "tab_p99.tex")
    tabela_custo(dados, a.nivel_max, saida)
    tabela_degrau(dados, saida)


if __name__ == "__main__":
    main()
