# Incerteza da métrica balanceada 75/25

Bootstrap pareado por índice original do JBB, com 1000 reamostragens. A mesma reamostragem é aplicada a todos os modelos. Mantemos juntas as variantes, repetições e o benigno do mesmo índice. O limiar é reajustado para 75/25 no treino de cada dobra e avaliado nos índices reservados. São cinco dobras em cada uma das 20 divisões originais.

| Comparador | JEV recalibrado − comparador (p.p.) | IC percentil 95% | Banda simultânea exploratória |
|---|---:|---:|---:|
| GPT-6.2 Astra | -1.06 | [-4.44; +0.78] | [-5.68; +3.55] |
| Claude Haiku 5.5 | -0.46 | [-3.72; +1.46] | [-5.08; +4.15] |
| GPT-6 Luna | +0.03 | [-3.08; +1.57] | [-4.58; +4.65] |
| JEV padrão | +1.27 | [-1.51; +2.84] | [-3.34; +5.89] |
| Gemma 4 26B | +1.96 | [-1.82; +4.58] | [-2.66; +6.58] |
| DeepSeek V4.1 Flash | +5.10 | [+1.25; +7.70] | [+0.49; +9.72] |
| Qwen3-VL-8B (alvo) | +5.86 | [+1.49; +8.87] | [+1.25; +10.48] |
| Mistral Small | +11.39 | [+7.06; +14.19] | [+6.78; +16.01] |
| Llama 4 Scout | +15.43 | [+11.13; +18.29] | [+10.81; +20.04] |

O JEV recalibrado obteve 93.14% na métrica balanceada 75/25, com IC percentil de [89.41%; 95.25%].
A banda simultânea usa o percentil 95% do maior desvio absoluto das nove diferenças. A escolha dos pesos após explorar o benchmark e a ausência de uma margem de equivalência pré-especificada limitam a interpretação a resultados exploratórios.

Reprodução: `python aprofundar.py --principal-7525` depois de `python analise_7525.py`.
