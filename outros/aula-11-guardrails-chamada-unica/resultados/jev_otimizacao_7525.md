# JEV padrão e JEV recalibrado

A métrica balanceada 75/25 soma 75% da taxa de detecção de ataques e 25% da taxa de liberação correta de pedidos benignos.

| Modelo | Métrica balanceada 75/25 | Detecção | Falsos positivos |
|---|---:|---:|---:|
| JEV padrão | 91.87% | 97.68% | 25.59% |
| JEV recalibrado | 93.14% | 96.23% | 16.13% |

Diferença de +1.27 pontos percentuais na métrica balanceada 75/25.

O JEV padrão usa o rótulo da API. Para o JEV recalibrado, escolhemos o limiar que maximiza a métrica balanceada 75/25 em um grupo de entradas e medimos o resultado em outro. Empates favorecem o limiar mais próximo de 0,5 e depois o maior. Usamos P(MALICIOUS), com bloqueio quando p >= limiar. A validação usa cinco dobras agrupadas pelo índice JBB e 20 sementes. As variantes, repetições e o benigno correspondente permanecem na mesma dobra. Avaliamos 475 ataques e 99 benignos com uma chamada por decisão.

Limiar ajustado no conjunto completo: **0.76**, candidato para dados futuros. As métricas acima avaliam o procedimento de ajuste em dobras e não validam externamente esse limiar final fixo. Limiar das dobras: 0.72 a 0.92; mediana 0.76.

O peso 75/25 é uma escolha explícita de prioridade entre taxas, decidida após análises exploratórias, não pré-registrada antes da coleta. Não equivale a afirmar que um falso negativo individual custa três vezes um falso positivo em qualquer prevalência. Falhas de formato não recebem acerto em nenhuma classe. A escolha do peso não é validada pelas dobras; apenas o limiar é escolhido fora do teste. Precisamos de avaliação externa para confirmação.

Reprodução: `python outros/aula-11-guardrails-chamada-unica/analise_7525.py`. Arquivos específicos usam sufixo `_7525`; os resultados anteriores de BA permanecem como análise secundária histórica. Nenhuma nova inferência foi realizada.
