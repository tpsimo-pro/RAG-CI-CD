"""Audita os numeros da monografia contra os JSON de resultados.

Uso: python -m scripts.auditar_numeros [--tex CAMINHO_DOS_TEXTUAIS]

Recalcula matriz, metricas, total de linhas e proporcao de negativos de cada
rodada a partir de evaluation/results_*.json e confere se os valores citados
nos .tex batem. Sai com codigo 1 se houver divergencia.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVAL = ROOT / "evaluation"

RODADAS = {
    "r1 (com RAG, prompt antigo)": "results_realista.json",
    "r2 (com RAG, prompt antigo)": "results_realista_r2.json",
    "r3 (com RAG, prompt final)": "results_realista_r3.json",
    "sem RAG (prompt antigo)": "results_realista_sem_rag.json",
    "sem RAG (prompt final)": "results_realista_sem_rag_r3.json",
}


def br(x: float, casas: int = 4) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def carregar() -> dict[str, dict]:
    saida = {}
    for nome, arq in RODADAS.items():
        d = json.loads((EVAL / arq).read_text(encoding="utf-8"))
        m = d["published"]["line_confusion_matrix"]
        tp, fp, fn, tn = m["tp"], m["fp"], m["fn"], m["tn"]
        n = tp + fp + fn + tn
        saida[nome] = {
            "tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": n,
            "precisao": tp / (tp + fp), "cobertura": tp / (tp + fn),
            "acuracia": (tp + tn) / n,
            "negativos": fp + tn, "frac_neg": (fp + tn) / n,
            "norma": d["published"]["norm_reference_precision"],
            "arquivo": arq,
        }
        p, r = saida[nome]["precisao"], saida[nome]["cobertura"]
        saida[nome]["f1"] = 2 * p * r / (p + r)
    return saida


def tabela(res: dict[str, dict]) -> None:
    print(f"{'rodada':30} {'n':>5} {'neg':>5} {'%neg':>6} {'P':>7} {'C':>7} {'F1':>7} {'acur':>7}")
    for nome, r in res.items():
        print(f"{nome:30} {r['n']:>5} {r['negativos']:>5} {100*r['frac_neg']:>5.1f}% "
              f"{br(r['precisao']):>7} {br(r['cobertura']):>7} {br(r['f1']):>7} {br(r['acuracia']):>7}")


def conferir_tex(res: dict[str, dict], tex_dir: Path) -> int:
    texto = "\n".join(p.read_text(encoding="utf-8") for p in sorted(tex_dir.glob("*.tex")))
    pre = tex_dir.parent / "pre-textuais"
    texto += "\n".join(p.read_text(encoding="utf-8") for p in sorted(pre.glob("*.tex")))
    erros = 0

    def exige(rotulo: str, valor: str) -> None:
        nonlocal erros
        if valor not in texto:
            erros += 1
            print(f"[DIVERGENCIA] {rotulo}: '{valor}' nao aparece no texto")

    r3, b3 = res["r3 (com RAG, prompt final)"], res["sem RAG (prompt final)"]
    for rot, r in (("r3", r3), ("sem RAG r3", b3)):
        exige(f"{rot} precisao", br(r["precisao"]))
        exige(f"{rot} cobertura", br(r["cobertura"]))
        exige(f"{rot} F1", br(r["f1"]))
    exige("acuracia r3", br(r3["acuracia"]))
    exige("total de linhas na matriz", str(r3["n"]))
    exige("negativos", str(r3["negativos"]))
    exige("total da rodada 1", str(res["r1 (com RAG, prompt antigo)"]["n"]))
    exige("total da rodada 1", str(res["r1 (com RAG, prompt antigo)"]["n"]))
    exige("precisao da referencia r3", br(r3["norma"]))

    # afirmacoes que o calculo desmente
    pct = round(100 * r3["frac_neg"])
    for padrao, msg in (
        (r"cerca de 80\s*\\?%", f"proporcao de negativos citada como ~80%, o calculo da {pct}%"),
    ):
        for m in re.finditer(padrao, texto):
            ctx = texto[max(0, m.start() - 60): m.end() + 40].replace("\n", " ")
            print(f"[DIVERGENCIA] {msg}: ...{ctx}...")
            erros += 1
    return erros


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tex", type=Path,
                    default=ROOT.parent / "artigo" / "textuais")
    args = ap.parse_args()
    res = carregar()
    tabela(res)
    r3 = res["r3 (com RAG, prompt final)"]
    print(f"\nNegativos no conjunto final: {r3['negativos']}/{r3['n']} = {100*r3['frac_neg']:.1f}%")
    print(f"Rodada 1: {res['r1 (com RAG, prompt antigo)']['n']} linhas "
          f"(antes de acrescentar {r3['n'] - res['r1 (com RAG, prompt antigo)']['n']} linhas de docstring).")
    erros = conferir_tex(res, args.tex)
    print(f"\n{erros} divergencia(s).")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
