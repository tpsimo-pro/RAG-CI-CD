"""Compara a citacao da norma entre bracos, com bootstrap pareado por PR.

Uso:
    python -m scripts.comparar_citacao evaluation/results_realista_r3.json \
        evaluation/results_realista_sem_rag_r3.json --rotulos "RAG" "Sem RAG"

Analise posterior aos resultados: nenhum pre-registro previu este intervalo.
Usa a mesma reamostragem de `scripts.comparar_bracos` (mesma semente, mesmos PRs
sorteados), e nao faz chamadas ao LLM.

Duas medidas, por braco:
- condicional: TP com a citacao correta / TP. E a `norm_reference_precision`
  publicada. O denominador muda entre os bracos, pois cada um acerta outras
  linhas.
- nao condicional: TP com a citacao correta / linhas positivas. O denominador e
  igual em todos os bracos, entao ela nao favorece quem sinaliza menos.

"Citacao correta" e a definida em `evaluation.metrics.cites_norm_of`: a
`norm_reference` casa com o padrao da familia da regra violada.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from scripts.comparar_bracos import percentil

Contagem = tuple[int, int, int]  # (citacoes corretas, TP, positivas)


def contagens_por_pr(caminho: Path) -> dict[str, Contagem]:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    saida: dict[str, Contagem] = {}
    for pr in dados["per_pr_detail"]:
        tps = [r for r in pr["line_results"] if r["cell"] == "TP"]
        certas = sum(1 for r in tps if r["cites_correct_norm"])
        positivas = sum(1 for r in pr["line_results"] if r["cell"] in ("TP", "FN"))
        saida[pr["pr_id"]] = (certas, len(tps), positivas)
    return saida


def somar(contagens: dict[str, Contagem], ids: list[str]) -> Contagem:
    certas = sum(contagens[i][0] for i in ids)
    tps = sum(contagens[i][1] for i in ids)
    positivas = sum(contagens[i][2] for i in ids)
    return certas, tps, positivas


def medidas(c: Contagem) -> dict[str, float | None]:
    certas, tps, positivas = c
    return {
        "condicional": certas / tps if tps else None,
        "nao_condicional": certas / positivas if positivas else None,
    }


def comparar(arquivos: list[Path], rotulos: list[str], n: int, semente: int) -> str:
    por_braco = [contagens_por_pr(a) for a in arquivos]
    ids = sorted(set.intersection(*(set(b) for b in por_braco)))
    rng = random.Random(semente)
    amostras = [[rng.choice(ids) for _ in ids] for _ in range(n)]
    reamostras = [[medidas(somar(b, am)) for am in amostras] for b in por_braco]
    obs = [medidas(somar(b, ids)) for b in por_braco]

    linhas = [f"PRs pareados: {len(ids)} | reamostras: {n} | semente: {semente}", ""]
    for rot, b in zip(rotulos, por_braco):
        certas, tps, positivas = somar(b, ids)
        linhas.append(f"{rot:28} corretas={certas} TP={tps} positivas={positivas}")
    linhas.append("")
    linhas.append(f"{'braco':28} {'medida':16} {'obs':>7} {'IC95% inf':>10} {'IC95% sup':>10} {'indef.':>7}")
    for rot, o, rs in zip(rotulos, obs, reamostras):
        for m in ("condicional", "nao_condicional"):
            vs = [x[m] for x in rs if x[m] is not None]
            if o[m] is None or not vs:
                linhas.append(f"{rot:28} {m:16} {'n/d':>7}")
                continue
            linhas.append(
                f"{rot:28} {m:16} {o[m]:7.4f} {percentil(vs, .025):10.4f} "
                f"{percentil(vs, .975):10.4f} {n - len(vs):7d}"
            )
    linhas.append("")
    linhas.append("Diferenca (primeiro braco menos cada outro), pareada por reamostra")
    linhas.append(
        f"{'comparacao':34} {'medida':16} {'obs':>8} {'IC95% inf':>10} {'IC95% sup':>10} "
        f"{'P(dif>0)':>9} {'indef.':>7}"
    )
    for j in range(1, len(arquivos)):
        nome = f"{rotulos[0]} - {rotulos[j]}"
        for m in ("condicional", "nao_condicional"):
            if obs[0][m] is None or obs[j][m] is None:
                linhas.append(f"{nome:34} {m:16} {'n/d':>8}")
                continue
            d = [
                a[m] - b[m]
                for a, b in zip(reamostras[0], reamostras[j])
                if a[m] is not None and b[m] is not None
            ]
            pos = sum(1 for x in d if x > 0) / len(d)
            linhas.append(
                f"{nome:34} {m:16} {obs[0][m] - obs[j][m]:8.4f} {percentil(d, .025):10.4f} "
                f"{percentil(d, .975):10.4f} {pos:9.3f} {n - len(d):7d}"
            )
    return "\n".join(linhas)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("resultados", nargs="+", type=Path)
    ap.add_argument("--rotulos", nargs="+")
    ap.add_argument("--reamostras", type=int, default=10000)
    ap.add_argument("--semente", type=int, default=20261105)
    a = ap.parse_args()
    rot = a.rotulos or [p.stem for p in a.resultados]
    if len(rot) != len(a.resultados):
        ap.error("--rotulos deve ter um rotulo por arquivo")
    print(comparar(a.resultados, rot, a.reamostras, a.semente))


if __name__ == "__main__":
    main()
