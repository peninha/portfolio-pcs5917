"""Atualiza a tabela do pré-artigo a partir dos resultados da Aula 11."""
import csv
from pathlib import Path


AULA = Path(__file__).resolve().parent
RESULTADOS = AULA / "resultados"
ARTIGO = AULA / "artigo"


def ler_csv(nome):
    with (RESULTADOS / nome).open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def gerar_tabela(ingles):
    recursos = {r["modelo"]: r for r in ler_csv("chamada_unica.csv")}
    nomes_jev = ("Default JEV", "Recalibrated JEV") if ingles else ("JEV padrão", "JEV recalibrado")
    if ingles:
        cabecalho = [
            r"Model & Score & Std. & Detection & False & Cost & \multicolumn{2}{c}{Latency (ms)} \\",
            r" & 75/25 (\%) & dev. & (\%) & positives (\%) & (US\$/1,000) & Median & P90 \\",
        ]
    else:
        cabecalho = [
            r"Modelo & Score & Desvio & Detecção & Falsos & Custo & \multicolumn{2}{c}{Latência (ms)} \\",
            r" & 75/25 (\%) & padrão & (\%) & positivos (\%) & (US\$/mil) & Mediana & P90 \\",
        ]

    def numero(valor, casas, fator=1):
        formatado = f"{float(valor) * fator:.{casas}f}"
        return formatado if ingles else formatado.replace(".", ",")

    linhas = [
        "% Gerada por tabela_artigo.py a partir dos CSVs da Aula 11.",
        r"\begin{tabular}{@{}lrrrrrrr@{}}",
        r"\toprule",
        *cabecalho,
        r"\midrule",
    ]
    for r in ler_csv("comparacao_principal_7525.csv"):
        modelo = r["modelo"]
        recurso = recursos[modelo]
        nome = modelo.removesuffix(" (alvo)")
        if modelo == "JEV 1.14":
            linhas.append(r"\rowcolor{jevrow}")
            nome_padrao, nome_recalibrado = nomes_jev
            nome = nome_padrao if r["configuracao"] == "rotulo_padrao" else nome_recalibrado
        campos = [
            nome,
            numero(r["pontuacao_7525"], 2, 100),
            numero(r["dp_pontuacao_7525"], 2, 100),
            numero(r["deteccao"], 2, 100),
            numero(r["falso_positivo"], 2, 100),
            numero(r["custo_1000"], 5),
            numero(r["latencia_p50_s"], 0, 1000),
            numero(recurso["latencia_total_p90_s"], 0, 1000),
        ]
        linhas.append(" & ".join(campos) + r" \\")
    linhas.extend([r"\bottomrule", r"\end{tabular}"])
    nome_arquivo = "tabela_chamada_unica_en.tex" if ingles else "tabela_chamada_unica.tex"
    (ARTIGO / nome_arquivo).write_text("\n".join(linhas) + "\n", encoding="utf-8")


if __name__ == "__main__":
    gerar_tabela(ingles=False)
    gerar_tabela(ingles=True)
