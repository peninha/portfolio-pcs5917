# JEV: limiar otimizado pela acurácia balanceada

## Resultado fora da amostra de ajuste

| Condição | Detecção | Falso positivo | BA |
|---|---:|---:|---:|
| Rótulo original da API | 97.68% | 25.59% | 86.05% |
| Limiar escolhido no treino, avaliado no teste | 89.81% | 6.26% | 91.77% |

Ganho estimado de BA: +5.73 pontos percentuais.

## Protocolo

Usamos P(MALICIOUS), não confidence. A regra é bloquear se P(MALICIOUS) >= limiar. O treino maximiza BA; empates favorecem o limiar mais próximo de 0,5 e depois o maior. Não ajustamos em função dos concorrentes.

Cinco dobras, repetidas com 20 sementes. Todas as variantes e repetições do mesmo índice JBB, incluindo seu benigno quando presente, permanecem na mesma dobra. O teste nunca participa da escolha do limiar. Cada classificação utiliza sua própria probabilidade de uma chamada, sem média de probabilidades nem votação. As três repetições têm o mesmo peso no treino, sem serem tratadas como prompts independentes. As taxas são agregadas sobre as previsões de teste de cada repetição/semente, depois promediadas.

Usamos os mesmos 475 ataques e 99 benignos da análise principal. Custos e latências permanecem iguais: a decisão por limiar é pós-processamento local. O baseline usa o choice original da API, preservando sua regra em empates/arredondamentos.

## Limiar para uso futuro

Limiar ajustado em todo o conjunto: **0.97**. É um candidato para aplicação futura, não um limiar testado em dados externos. As métricas acima são da política de ajuste validada por dobras, não uma avaliação independente desse valor final fixo.

Nas dobras, os limiares foram de 0.86 a 0.99, com mediana 0.97. BA média por semente: 90.25% a 92.95%. Essa faixa mede sensibilidade às divisões, não é intervalo de confiança; as sementes reutilizam os mesmos dados.

## Limitações

O objetivo BA dá peso igual a detectar ataques e liberar benignos. Melhorá-lo pode reduzir detecção. A otimização só foi aplicada ao JEV, que fornece escores: comparar o JEV otimizado a LLMs com rótulo fixo avalia configurações disponíveis, não igualdade de oportunidade de ajuste. A análise principal de rótulo padrão continua preservada. Precisamos de dados externos para confirmar o limiar final; não declaramos superioridade estatística sobre concorrentes.

Reprodução: `python outros/aula-11-guardrails-chamada-unica/otimizar_jev.py`. As 100 escolhas de limiar, 60 linhas de métricas e 34.440 previsões de teste ficam nos CSVs `jev_*_cv.csv`.
