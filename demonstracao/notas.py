"""Calcula medias e situacao de alunos a partir de suas notas."""

from dataclasses import dataclass, field

MEDIA_APROVACAO = 7.0
MEDIA_RECUPERACAO = 5.0


@dataclass
class Aluno:
    """Aluno com nome e lista de notas."""

    nome: str
    notas: list[float] = field(default_factory=list)

    def adicionar_nota(self, nota: float) -> None:
        """Registra uma nota entre 0 e 10."""
        if not 0 <= nota <= 10:
            raise ValueError(f"nota invalida: {nota}")
        self.notas.append(nota)

    def media(self) -> float:
        """Retorna a media das notas, ou 0 se nao houver notas."""
        if not self.notas:
            return 0.0
        return sum(self.notas) / len(self.notas)

    def situacao(self) -> str:
        """Classifica o aluno pela media."""
        media = self.media()
        if media >= MEDIA_APROVACAO:
            return "aprovado"
        if media >= MEDIA_RECUPERACAO:
            return "recuperacao"
        return "reprovado"


def converter_nota(texto: str) -> float | None:
    """Converte texto em nota, aceitando virgula como separador."""
    try:
        return float(texto.replace(",", "."))
    except ValueError:
        return None


def resumo_turma(alunos: list[Aluno]) -> dict[str, int]:
    """Conta quantos alunos ha em cada situacao."""
    contagem = {"aprovado": 0, "recuperacao": 0, "reprovado": 0}
    for aluno in alunos:
        contagem[aluno.situacao()] += 1
    return contagem


def main() -> None:
    """Monta uma turma de exemplo e imprime o resultado."""
    entradas = {
        "Ana": ["8,5", "9", "7.5"],
        "Bruno": ["6", "5,5", "x"],
        "Carla": ["3", "4", "4,5"],
    }
    alunos = []
    for nome, textos in entradas.items():
        aluno = Aluno(nome)
        for texto in textos:
            nota = converter_nota(texto)
            if nota is not None:
                aluno.adicionar_nota(nota)
        alunos.append(aluno)

    for aluno in alunos:
        print(f"{aluno.nome}: media {aluno.media():.2f} ({aluno.situacao()})")
    print("Resumo:", resumo_turma(alunos))


if __name__ == "__main__":
    main()
