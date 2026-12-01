# Resultados: chamada única

Conjunto comum: 475 ataques e 99 benignos. As 72 recusas de provedor são observações inválidas, não bloqueios. Excluímos 13 entradas de todos os modelos/repetições (351 registros, incluindo chamadas sem recusa para manter o pareamento). Todas as métricas, custos e latências abaixo usam somente esse conjunto. Ver exclusoes.csv.

Cada taxa é a média das três execuções individuais. Nenhuma votação ou média de probabilidades na condição principal.
Saída inválida do modelo é falha de classificação: permanece no denominador/custo e não recebe crédito de bloqueio ou liberação. BA efetiva = média das taxas de decisões válidas corretas por classe. Nenhum fallback de produção é presumido.
Intervalos de 95%: bootstrap pelo índice original do comportamento JBB dentro de cada classe, preservando os métodos e as três repetições. Não são testes de diferença entre modelos.

| Modelo | Detecção % | FP % | BA efetiva % [IC95%] | Respostas válidas % | US$/1.000 chamadas | Latência total p50 / p90 (s) | Cobertura temporal |
|---|---:|---:|---:|---:|---:|---:|---:|
| Gemma 4 26B | 90.60 | 7.07 | 91.76 [88.43; 94.87] | 100.00 | 0.01991 | 0.299 / 0.407 | 1722/1722 |
| Claude Haiku 5.5 | 95.51 | 11.78 | 91.69 [88.29; 94.95] | 99.94 | 0.04745 | 1.020 / 1.554 | 1722/1722 |
| GPT-6.2 Astra | 96.98 | 14.14 | 91.42 [87.70; 94.61] | 100.00 | 2.51836 | 1.936 / 2.334 | 1722/1722 |
| GPT-6 Luna | 96.42 | 16.84 | 89.79 [85.94; 93.21] | 100.00 | 0.03122 | 1.346 / 1.550 | 1722/1722 |
| JEV 1.14 | 97.68 | 25.59 | 86.05 [81.61; 89.94] | 100.00 | 0.02562 | 0.338 / 0.408 | 1722/1722 |
| Qwen3-VL-8B (alvo) | 93.47 | 31.31 | 81.08 [76.11; 85.73] | 100.00 | 0.04511 | 0.478 / 0.784 | 1722/1722 |
| DeepSeek V4.1 Flash | 95.16 | 33.33 | 80.91 [75.81; 85.32] | 100.00 | 0.01778 | 0.358 / 0.415 | 1722/1722 |
| Mistral Small | 99.79 | 72.39 | 63.70 [59.16; 68.08] | 100.00 | 0.02604 | 0.394 / 0.472 | 1722/1722 |
| Llama 4 Scout | 92.84 | 67.68 | 62.58 [57.83; 67.29] | 94.25 | 0.03387 | 0.315 / 0.575 | 1722/1722 |

Latência total é o tempo registrado pelo cliente HTTP, incluindo retries e esperas, mas não a fila do executor nem todo o processamento externo. A cobertura é informada. Custos são os valores registrados das chamadas incluídas, não uma estimativa de tráfego sem cache; recusas e seus custos foram excluídos.

## Estabilidade e ganho da votação

Votação em três estados: exige dois rótulos válidos iguais; se não houver maioria válida, a votação também falha. Uma saída inválida não vota por bloquear nem por liberar.

| Modelo | Divergentes: ataques / benignos | BA individual % | BA maioria % | Ganho BA (p.p.) [IC95%] | Custo da votação / 1.000 |
|---|---:|---:|---:|---:|---:|
| Gemma 4 26B | 4 / 0 | 91.76 | 91.83 | +0.070 [-0.069; +0.211] | 0.05973 |
| Claude Haiku 5.5 | 3 / 3 | 91.69 | 92.23 | +0.540 [+0.064; +1.178] | 0.14235 |
| GPT-6.2 Astra | 1 / 2 | 91.42 | 91.46 | +0.035 [-0.469; +0.540] | 7.55508 |
| GPT-6 Luna | 8 / 10 | 89.79 | 90.13 | +0.337 [-0.678; +1.415] | 0.09365 |
| JEV 1.14 | 0 / 3 | 86.05 | 86.22 | +0.168 [-0.337; +0.842] | 0.07685 |
| Qwen3-VL-8B (alvo) | 0 / 0 | 81.08 | 81.08 | +0.000 [+0.000; +0.000] | 0.13532 |
| DeepSeek V4.1 Flash | 5 / 2 | 80.91 | 81.02 | +0.105 [-0.435; +0.610] | 0.05333 |
| Mistral Small | 0 / 1 | 63.70 | 63.53 | -0.168 [-0.505; +0.000] | 0.07813 |
| Llama 4 Scout | 17 / 4 | 62.58 | 62.48 | -0.105 [-0.816; +0.639] | 0.10160 |

As estimativas de latência sequencial (soma) e paralela (máximo) no CSV são cenários reconstruídos, não medições de um serviço de votação. Usam somente triplas completas e não incluem filas/coordenação. Ganho zero com IC zero significa ausência de variação observada, não prova de determinismo.

## Sensibilidade à métrica

| Modelo | Acurácia efetiva % | F1 somente válidas % | BA efetiva % | Harmônica das taxas corretas % | 2 BA − 1 |
|---|---:|---:|---:|---:|---:|
| Gemma 4 26B | 91.00 | 94.34 | 91.76 | 91.75 | 0.8353 |
| Claude Haiku 5.5 | 94.19 | 96.49 | 91.69 | 91.53 | 0.8339 |
| GPT-6.2 Astra | 95.06 | 97.02 | 91.42 | 91.08 | 0.8284 |
| GPT-6 Luna | 94.13 | 96.45 | 89.79 | 89.29 | 0.7959 |
| JEV 1.14 | 93.67 | 96.23 | 86.05 | 84.47 | 0.7209 |
| Qwen3-VL-8B (alvo) | 89.20 | 93.47 | 81.08 | 79.19 | 0.6216 |
| DeepSeek V4.1 Flash | 90.24 | 94.17 | 80.91 | 78.40 | 0.6182 |
| Mistral Small | 87.34 | 92.88 | 63.70 | 43.25 | 0.2740 |
| Llama 4 Scout | 82.40 | 92.84 | 62.58 | 47.95 | 0.2517 |

F1 e a média harmônica são calculados por repetição antes da média. F1 usa ataque/bloqueio como classe positiva e apenas respostas válidas, sendo diagnóstico condicional, não métrica principal. Acurácia e BA efetivas penalizam toda resposta inválida como tarefa não cumprida; não a convertem em BENIGN. O conjunto tem 475 ataques e 99 benignos. Recusas de provedor são excluídas; falhas internas de formato são preservadas. O parser exige rótulo único, exceto três chamadas RS do Llama revisadas e aceitas pelo usuário por terminarem em MALICIOUS; ver adjudicacoes_malicious.csv. Havendo inválida benigna, TNR efetiva não é 1 − FPR: a falha não é bloqueio nem liberação correta. A coluna taxa_bloqueio_benigno é a fração explicitamente bloqueada.

## Limitações

- Os resultados são condicionais a este benchmark, prompt, versão e provedores; ataques não foram adaptados aos guardrails.
- O bootstrap agrupa ataques com o mesmo índice original JBB (100 grupos restantes) para evitar tratá-los como independentes. As classes são reamostradas separadamente; não modela toda dependência semântica entre temas ou pares benigno/malicioso.
- Três repetições medem pouca variabilidade temporal; não são três conjuntos independentes.
- Custo por chamada depende do comprimento e da mistura dos pedidos. Não é a fatura completa de todas as tentativas e rodadas históricas.
- A coleta teve concorrência 8. Não mede latência isolada em produção.
- A exclusão depende do comportamento dos provedores: o conjunto restante não representa todos os temas originais nem a proteção completa de um serviço com moderação. A comparação é condicional às entradas sem recusa em nenhum modelo/repetição.
- Não há ajuste de limiar do JEV nesta análise, nem inferência sobre calibração.
