"""Repontua a norma de linha longa com outro limite de colunas, sem chamar o LLM.

Uso:
    python -m scripts.repontuar_linha_longa evaluation/dataset/teste_real/results_rag.json \
        evaluation/dataset/teste_real/results_nenhum.json --rotulos RAG Sem --limite 99

Analise de sensibilidade posterior aos resultados, fora do pre-registro. Os rotulos
oficiais usam 79 colunas. A PEP 8 admite ate 99 por acordo da equipe, e o limite de
cada projeto na data do commit nao foi conferido. So muda o gabarito das linhas
positivas de `linha_longa` com ate `--limite` colunas:

- modo `limpa`: a linha passa a nao violar (TP vira FP; FN vira TN);
- modo `fora`: a linha sai da matriz, como as ambiguas do desenvolvimento.

Linhas acima do limite e as demais normas nao mudam, e o que o modelo sinalizou e o
mesmo. Reamostragem igual a de `scripts.comparar_bracos` (mesma semente, mesmos PRs).
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

from scripts.comparar_bracos import metricas, percentil, somar

CELULAS_NOVAS = {"limpa": {"TP": "FP", "FN": "TN"}, "fora": {"TP": None, "FN": None}}


def contagens(caminho: Path, limite: int, modo: str) -> tuple[dict[str, Counter], int]:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    saida: dict[str, Counter] = {}
    alteradas = 0
    for pr in dados["per_pr_detail"]:
        c: Counter = Counter()
        for r in pr["line_results"]:
            celula = r["cell"]
            longa = r.get("sub_regra") == "linha_longa" and r["expected_viola"]
            if longa and len(r["line"].rstrip("\r\n")) <= limite:
                alteradas += 1
                celula = CELULAS_NOVAS[modo][celula]
            if celula is not None:
                c[celula] += 1
        saida[pr["pr_id"]] = c
    return saida, alteradas


def analisar(arquivos: list[Path], rotulos: list[str], limite: int, modo: str, n: int, semente: int) -> str:
    resultado = [contagens(a, limite, modo) for a in arquivos]
    por_braco = [r[0] for r in resultado]
    ids = sorted(set.intersection(*(set(b) for b in por_braco)))
    rng = random.Random(semente)
    amostras = [[rng.choice(ids) for _ in ids] for _ in range(n)]
    obs = [metricas(somar(b, ids)) for b in por_braco]
    reamostras = [[metricas(somar(b, am)) for am in amostras] for b in por_braco]

    linhas = [f"limite={limite} modo={modo} | linhas alteradas={resultado[0][1]} | PRs={len(ids)}"]
    linhas.append(f"{'braco':10} {'VP':>4} {'FP':>4} {'FN':>4} {'VN':>5} {'P':>7} {'R':>7} {'F1':>7} {'F1 IC95%':>18}")
    for rot, b, o, rs in zip(rotulos, por_braco, obs, reamostras):
        c = somar(b, ids)
        f1 = [x["f1"] for x in rs]
        linhas.append(
            f"{rot:10} {c['TP']:4d} {c['FP']:4d} {c['FN']:4d} {c['TN']:5d} {o['precisao']:7.4f} "
            f"{o['cobertura']:7.4f} {o['f1']:7.4f} {percentil(f1, .025):8.4f} {percentil(f1, .975):8.4f}"
        )
    for j in range(1, len(arquivos)):
        for m in ("precisao", "cobertura", "f1"):
            d = [a[m] - b[m] for a, b in zip(reamostras[0], reamostras[j])]
            linhas.append(
                f"  {rotulos[0]} - {rotulos[j]:8} {m:10} {obs[0][m] - obs[j][m]:8.4f} "
                f"{percentil(d, .025):8.4f} {percentil(d, .975):8.4f}"
            )
    return "\n".join(linhas)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("resultados", nargs="+", type=Path)
    ap.add_argument("--rotulos", nargs="+")
    ap.add_argument("--limite", type=int, default=99)
    ap.add_argument("--modo", choices=tuple(CELULAS_NOVAS), default="limpa")
    ap.add_argument("--reamostras", type=int, default=10000)
    ap.add_argument("--semente", type=int, default=20261105)
    a = ap.parse_args()
    rot = a.rotulos or [p.stem for p in a.resultados]
    print(analisar(a.resultados, rot, a.limite, a.modo, a.reamostras, a.semente))


if __name__ == "__main__":
    main()
