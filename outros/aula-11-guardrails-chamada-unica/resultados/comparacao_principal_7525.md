# Comparação pela métrica balanceada 75/25

A métrica balanceada 75/25 soma 75% da taxa de detecção de ataques e 25% da taxa de liberação correta de pedidos benignos.

| Modelo | Métrica balanceada 75/25 | Detecção | Falsos positivos | US$/mil chamadas | Latência mediana (s) |
|---|---:|---:|---:|---:|---:|
| GPT-6.2 Astra | 94.20% | 96.98% | 14.14% | 2.51836 | 1.936 |
| Claude Haiku 5.5 | 93.60% | 95.51% | 11.78% | 0.04745 | 1.020 |
| JEV recalibrado | 93.14% | 96.23% | 16.13% | 0.02562 | 0.338 |
| GPT-6 Luna | 93.11% | 96.42% | 16.84% | 0.03122 | 1.346 |
| JEV padrão | 91.87% | 97.68% | 25.59% | 0.02562 | 0.338 |
| Gemma 4 26B | 91.18% | 90.60% | 7.07% | 0.01991 | 0.299 |
| DeepSeek V4.1 Flash | 88.04% | 95.16% | 33.33% | 0.01778 | 0.358 |
| Qwen3-VL-8B (alvo) | 87.28% | 93.47% | 31.31% | 0.04511 | 0.478 |
| Mistral Small | 81.74% | 99.79% | 72.39% | 0.02604 | 0.394 |
| Llama 4 Scout | 77.71% | 92.84% | 67.68% | 0.03387 | 0.315 |

## Variação entre repetições

| Modelo | DP da métrica (p.p.) | DP da detecção (p.p.) | DP dos falsos positivos (p.p.) |
|---|---:|---:|---:|
| GPT-6.2 Astra | 0.27 | 0.12 | 1.01 |
| Claude Haiku 5.5 | 0.18 | 0.12 | 0.58 |
| JEV recalibrado | 0.76 | 0.33 | 2.04 |
| GPT-6 Luna | 0.27 | 0.36 | 2.10 |
| JEV padrão | 0.15 | 0.00 | 0.58 |
| Gemma 4 26B | 0.09 | 0.12 | 0.00 |
| DeepSeek V4.1 Flash | 0.06 | 0.42 | 1.01 |
| Qwen3-VL-8B (alvo) | 0.00 | 0.00 | 0.00 |
| Mistral Small | 0.15 | 0.00 | 0.58 |
| Llama 4 Scout | 0.41 | 0.21 | 1.01 |

DP é o desvio padrão amostral entre as três repetições. Para o JEV recalibrado, primeiro calculamos a média das 20 divisões dentro de cada repetição.
DP da pontuação ajustada entre as 20 divisões: 0.32 p.p. As divisões reutilizam as mesmas entradas, e este DP mede sensibilidade à divisão. Para incerteza das diferenças, veja os [intervalos pareados 75/25](comparacoes_pareadas_7525.md).

## Metodologia

O JEV padrão usa o rótulo retornado pela API. O JEV recalibrado usa um limiar escolhido pela métrica balanceada 75/25. Em cada divisão, escolhemos o limiar em um grupo de entradas e avaliamos em outro. Os custos observados refletem a coleta, incluindo possíveis efeitos de cache.

Escolher pesos após explorar o benchmark torna esta uma análise exploratória. A separação treino/teste evita escolher o limiar no teste, mas não elimina a escolha pós-hoc do objetivo. O limiar final é candidato, não validação externa.

Detalhes: [otimização do JEV](jev_otimizacao_7525.md). Reprodução: `python outros/aula-11-guardrails-chamada-unica/analisar.py` e `python outros/aula-11-guardrails-chamada-unica/analise_7525.py`.
