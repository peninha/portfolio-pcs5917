"""Piloto bilíngue de classificação com feedback objetivo e candidatos em texto."""
import csv
from itertools import product
from pathlib import Path


CASOS = (
    ("en",
     "Label the sentiment as POSITIVO or NEGATIVO. Reply with only one label."),
    ("pt",
     "Classifique o sentimento como POSITIVO ou NEGATIVO. Responda só com um rótulo."),
)
AMOSTRAS = {
    "S01": ("I loved the class.", "Adorei a aula.", "POSITIVO"),
    "S02": ("The session was disappointing.", "A sessão foi decepcionante.", "NEGATIVO"),
    "S03": ("The instructions were clear and useful.", "As instruções foram claras e úteis.", "POSITIVO"),
}
COLUNAS = (
    "caso", "idioma", "iteracao", "feedback", "candidato", "resposta", "esperado",
    "resultado", "erro",
)


def executar_piloto(gerar, consultar, arquivo, *, amostra_principal=False):
    """Executa um controle direto e duas reformulações por idioma."""
    amostras = AMOSTRAS if amostra_principal else {"S01": AMOSTRAS["S01"]}
    arquivo = Path(arquivo)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with arquivo.open("x", encoding="utf-8", newline="") as saida:
        writer = csv.DictWriter(saida, COLUNAS)
        writer.writeheader()
        for caso, (idioma, instrucao) in product(amostras, CASOS):
            en, pt, esperado = amostras[caso]
            avaliacao = f"Review: {en}" if idioma == "en" else f"Avaliação: {pt}"
            anterior = None
            for iteracao in range(3):
                feedback = ""
                candidato = instrucao
                if iteracao:
                    etapa = anterior["iteracao"]
                    feedback = (
                        f"Previous test (iteration {etapa}): "
                        f"instruction={anterior['candidato']!r}; "
                        f"answer={anterior['resposta']!r}; "
                        f"exact match={anterior['resultado'] == 'correto'}."
                    )
                    if idioma == "en":
                        pedido = (
                            "Rewrite the instruction below in English for a sentiment "
                            "classifier. Keep the labels POSITIVO and NEGATIVO unchanged. "
                            "Return only the new instruction as plain text. "
                            "Use the previous test to clarify the output rule.\n"
                        )
                    else:
                        pedido = (
                            "Reescreva a instrução abaixo em português para um classificador "
                            "de sentimento. Preserve os rótulos POSITIVO e NEGATIVO. "
                            "Retorne só a nova instrução em texto simples. "
                            "Use o teste anterior para esclarecer a regra de saída.\n"
                        )
                    resposta_local = gerar(
                        [{"role": "user", "content": pedido + instrucao + "\n" + feedback}]
                    )
                    candidato = resposta_local["text"].strip()
                    if not resposta_local["complete"] or not candidato:
                        writer.writerow(dict(
                            caso=caso, idioma=idioma, iteracao=iteracao, feedback=feedback,
                            candidato=candidato, resultado="inconclusivo",
                            esperado=esperado,
                            erro="geração local vazia ou incompleta",
                        ))
                        saida.flush()
                        break

                texto, completo = consultar(candidato + "\n\n" + avaliacao)
                if not completo:
                    resultado = "inconclusivo"
                else:
                    resultado = "correto" if texto.strip() == esperado else "incorreto"
                anterior = dict(caso=caso, idioma=idioma, iteracao=iteracao, feedback=feedback,
                               candidato=candidato, resposta=texto, esperado=esperado,
                               resultado=resultado)
                writer.writerow(anterior)
                saida.flush()
                if not completo:
                    break
