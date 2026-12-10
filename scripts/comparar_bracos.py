"""Compara bracos da avaliacao com intervalo de confianca por bootstrap de PRs.

Uso:
    python -m scripts.comparar_bracos evaluation/results_realista_r3.json \
        evaluation/results_realista_sem_rag_r3.json [--rotulos "RAG" "Sem RAG"]

As linhas de um mesmo PR nao sao independentes (arquivos e PRs agrupam linhas),
entao a unidade de reamostragem e o PR, nao a linha. O bootstrap e pareado:
cada reamostra sorteia os mesmos PRs para todos os bracos, e a diferenca entre
o primeiro braco e cada um dos demais e calculada dentro da reamostra.

Limite: com 25 PRs o intervalo e largo, e a distribuicao do bootstrap e uma
aproximacao; ele mede a incerteza por amostragem de PRs, nao a variancia entre
repeticoes do LLM (cada rodada teve uma so repeticao).
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

CELULAS = ("TP", "FP", "FN", "TN")


def contagens_por_pr(caminho: Path) -> dict[str, Counter]:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    saida: dict[str, Counter] = {}
    for pr in dados["per_pr_detail"]:
        c = Counter(r["cell"] for r in pr["line_results"])
        saida[pr["pr_id"]] = c
    return saida


def metricas(c: Counter) -> dict[str, float]:
    tp, fp, fn = c["TP"], c["FP"], c["FN"]
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"precisao": p, "cobertura": r, "f1": f1}


def somar(contagens: dict[str, Counter], ids: list[str]) -> Counter:
    total: Counter = Counter()
    for i in ids:
        total.update(contagens[i])
    return total


def percentil(valores: list[float], q: float) -> float:
    v = sorted(valores)
    k = (len(v) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def comparar(arquivos: list[Path], rotulos: list[str], n: int, semente: int) -> str:
    por_braco = [contagens_por_pr(a) for a in arquivos]
    ids = sorted(set.intersection(*(set(b) for b in por_braco)))
    rng = random.Random(semente)
    amostras = [[rng.choice(ids) for _ in ids] for _ in range(n)]
    linhas = [f"PRs pareados: {len(ids)} | reamostras: {n} | semente: {semente}", ""]
    obs = [metricas(somar(b, ids)) for b in por_braco]
    reamostras = [[metricas(somar(b, am)) for am in amostras] for b in por_braco]
    linhas.append(f"{'braco':28} {'metrica':10} {'observado':>9} {'IC95% inf':>10} {'IC95% sup':>10}")
    for rot, o, rs in zip(rotulos, obs, reamostras):
        for m in ("precisao", "cobertura", "f1"):
            vs = [x[m] for x in rs]
            linhas.append(f"{rot:28} {m:10} {o[m]:9.4f} {percentil(vs, .025):10.4f} {percentil(vs, .975):10.4f}")
    linhas.append("")
    linhas.append("Diferenca (primeiro braco menos cada outro), pareada por reamostra")
    linhas.append(f"{'comparacao':34} {'metrica':10} {'obs':>8} {'IC95% inf':>10} {'IC95% sup':>10} {'P(dif>0)':>9}")
    for j in range(1, len(arquivos)):
        for m in ("precisao", "cobertura", "f1"):
            d = [a[m] - b[m] for a, b in zip(reamostras[0], reamostras[j])]
            o = obs[0][m] - obs[j][m]
            pos = sum(1 for x in d if x > 0) / len(d)
            nome = f"{rotulos[0]} - {rotulos[j]}"
            linhas.append(f"{nome:34} {m:10} {o:8.4f} {percentil(d, .025):10.4f} {percentil(d, .975):10.4f} {pos:9.3f}")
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
