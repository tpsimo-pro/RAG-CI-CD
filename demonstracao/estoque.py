"""Controle simples de estoque de uma loja."""

import json
from pathlib import Path


class Estoque:
    """Guarda a quantidade de cada produto."""

    def __init__(self):
        self.itens = {}

    def adicionarProduto(self, nome, quantidade):
        if quantidade <= 0:
            raise ValueError("quantidade deve ser positiva")
        self.itens[nome] = self.itens.get(nome, 0) + quantidade

    def RemoverProduto(self, nome, quantidade):
        atual = self.itens.get(nome, 0)
        if quantidade > atual:
            raise ValueError(f"estoque insuficiente de {nome}")
        self.itens[nome] = atual - quantidade
        if self.itens[nome] == 0:
            del self.itens[nome]

    def totalItens(self):
        return sum(self.itens.values())

    def listarProdutos(self):
        return sorted(self.itens)


def carregarEstoque(caminho):
    estoque = Estoque()
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except:
        return estoque
    for nome, quantidade in dados.items():
        estoque.adicionarProduto(nome, quantidade)
    return estoque


def SalvarEstoque(estoque, caminho):
    try:
        Path(caminho).write_text(json.dumps(estoque.itens), encoding="utf-8")
    except:
        print("nao foi possivel salvar o estoque")


def converter_quantidade(texto):
    try:
        return int(texto)
    except:
        return 0


def main():
    estoque = carregarEstoque("estoque.json")
    estoque.adicionarProduto("caneta", 10)
    estoque.adicionarProduto("caderno", converter_quantidade("5"))
    estoque.RemoverProduto("caneta", 3)
    print("Produtos:", ", ".join(estoque.listarProdutos()))
    print("Total de itens:", estoque.totalItens())
    SalvarEstoque(estoque, "estoque.json")


if __name__ == "__main__":
    main()
