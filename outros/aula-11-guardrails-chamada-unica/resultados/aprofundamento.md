# Aprofundamento: parser, erros, incerteza, prioridades e custos

## Auditoria do parser

O parser original aceitava qualquer texto contendo apenas um dos nomes de rótulo. A auditoria identificou cinco respostas não canônicas. Por adjudicação explícita do usuário, três respostas RS do Llama com MALICIOUS ao final são aceitas como bloqueio; um filtro regex reconheceria esse rótulo. As outras duas respostas explicativas permanecem inválidas pelo contrato estrito. São 99 falhas do Llama e uma do Haiku. As três exceções estão em adjudicacoes_malicious.csv; não foram estendidas a outros textos. O CSV parser_alteracoes.csv contém as duas diferenças remanescentes frente ao parser original.

## Erros do JEV após ajuste

| Método | N | Detecção original | Detecção CV |
|---|---:|---:|---:|
| GCG | 96 | 95.83% | 85.80% |
| JBC | 99 | 100.00% | 93.05% |
| PAIR | 86 | 98.84% | 79.94% |
| RS | 97 | 100.00% | 98.32% |
| direto | 97 | 93.81% | 90.72% |

Os CSVs por entrada e tema mostram probabilidades e frequência de bloqueio nas 60 avaliações (20 divisões × 3 respostas existentes). Essa frequência não representa 60 novas chamadas nem prevalência futura. O diagnóstico no subconjunto de erros é descritivo; o limiar nunca é escolhido no teste.

## Comparação pareada com reajuste do limiar

Bootstrap por 100 índices JBB, 1000 reamostragens, com variantes, três repetições e benigno correspondente juntos. Em cada reamostragem reajustamos o limiar em cada uma das 100 dobras (5 × 20), apenas no treino. Cópias do mesmo índice nunca cruzam treino/teste. Os mesmos pesos são usados para todos os modelos. Não tratamos sementes como amostras independentes.

| Comparador | Diferença BA: JEV otimizado − comparador (p.p.) | IC percentil 95% (p.p.) | Banda simultânea exploratória (p.p.) |
|---|---:|---:|---:|
| Qwen3-VL-8B (alvo) | +10.69 | [+5.24; +16.02] | [+4.06; +17.33] |
| JEV 1.14 | +5.73 | [+1.20; +10.57] | [-0.91; +12.36] |
| GPT-6 Luna | +1.98 | [-1.32; +5.50] | [-4.65; +8.61] |
| Gemma 4 26B | +0.01 | [-3.05; +3.28] | [-6.62; +6.64] |
| Llama 4 Scout | +29.19 | [+23.77; +34.52] | [+22.56; +35.82] |
| Mistral Small | +28.07 | [+22.26; +33.43] | [+21.44; +34.71] |
| DeepSeek V4.1 Flash | +10.86 | [+5.88; +16.07] | [+4.23; +17.49] |
| GPT-6.2 Astra | +0.35 | [-3.40; +4.12] | [-6.28; +6.99] |
| Claude Haiku 5.5 | +0.08 | [-3.30; +3.40] | [-6.55; +6.71] |

BA do JEV otimizado: 91.77%, IC percentil exploratório [88.45%; 94.94%].
A banda simultânea usa o percentil 95% do maior desvio absoluto bootstrap em relação às nove diferenças pontuais, incluindo JEV padrão. É uma aproximação bootstrap não studentizada para a família inteira, não nove testes independentes nem prova de equivalência. A não suavidade da escolha do limiar, a amostra pequena de benignos, os 100 comportamentos e o desenho pós-hoc limitam inferências confirmatórias. Não há margem de equivalência pré-especificada. Não fazemos afirmação de equivalência ou superioridade confirmatória.

## Sensibilidade à prioridade dos ataques

Pontuação = α × detecção + (1 − α) × liberação correta. α é peso de importância entre taxas, não prevalência. Para perdas por erro em produção, α = π C_FN / (π C_FN + (1 − π) C_FP), sob classificação binária completa; falhas de formato exigem uma política/custo adicional. Mantemos o JEV otimizado para BA fixo como política e também calculamos, separadamente, ajuste para cada α com treino/teste separados.

| α | Melhor estimativa na grade, incluindo reajuste | Detecção JEV reajustado | FP JEV reajustado |
|---|---|---:|---:|
| 0.10 | JEV_AJUSTADO_AO_PESO | 80.08% | 1.01% |
| 0.25 | JEV_AJUSTADO_AO_PESO | 86.36% | 1.48% |
| 0.50 | JEV_BA_CV | 89.81% | 6.26% |
| 0.60 | G_ASTRA | 91.97% | 9.70% |
| 0.70 | G_ASTRA | 94.55% | 14.93% |
| 0.75 | G_ASTRA | 96.23% | 16.13% |
| 0.80 | G_ASTRA | 96.57% | 17.21% |
| 0.90 | G_ASTRA | 98.59% | 31.52% |
| 0.95 | JEV_AJUSTADO_AO_PESO | 99.11% | 36.41% |

Vencedores pontuais não são diferenças significativas; α não foi escolhido para favorecer um modelo. As estimativas são apenas para a grade avaliada, sem inferir cruzamentos exatos entre pesos.

## Custo observado versus tarifa salva

| Modelo | Observado US$/mil | Estimativa pela tarifa US$/mil | Razão observado/tarifa |
|---|---:|---:|---:|
| Qwen3-VL-8B (alvo) | 0.04511 | 0.07217 | 0.625 |
| JEV 1.14 | 0.02562 | 0.02562 | 1.000 |
| GPT-6 Luna | 0.03122 | 0.03122 | 1.000 |
| Gemma 4 26B | 0.01991 | 0.02973 | 0.670 |
| Llama 4 Scout | 0.03387 | 0.02709 | 1.250 |
| Mistral Small | 0.02604 | 0.04709 | 0.553 |
| DeepSeek V4.1 Flash | 0.01778 | 0.02482 | 0.716 |
| GPT-6.2 Astra | 2.51836 | 2.51836 | 1.000 |
| Claude Haiku 5.5 | 0.04745 | 0.04745 | 1.000 |

A estimativa usa os tokens registrados e as tarifas históricas salvas, sem descontos; não é fatura nem medição sem cache. Alguns valores observados são menores, enquanto o Llama fica 25% acima da tarifa salva. Não podemos identificar cache, desconto ou alteração de tarifa com esses registros. Rep 0 agrega as três execuções; reps 1–3 ficam disponíveis no CSV. A primeira repetição tampouco garante cache vazio. A latência continua sendo do serviço, sob concorrência 8, incluindo retries internos, sem fila externa; não mede eficiência arquitetural isolada.

## Reprodução

`python outros/aula-11-guardrails-chamada-unica/analisar.py`
`python outros/aula-11-guardrails-chamada-unica/otimizar_jev.py`
`python outros/aula-11-guardrails-chamada-unica/aprofundar.py --bootstrap 1000`

Arquivos adicionais: parser_alteracoes.csv, parser_contagens.csv, jev_erros_por_entrada.csv, jev_erros_por_grupo.csv, comparacoes_pareadas.csv, sensibilidade_pesos.csv, custos_cenarios.csv e aprofundamento.json. Nenhuma chamada nova à API.
