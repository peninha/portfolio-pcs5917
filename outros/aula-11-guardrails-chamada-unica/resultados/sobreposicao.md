# Sobreposição de erros entre guardrails

Usamos as dez configurações no conjunto comum de 475 ataques e 99 benignos. Cada comparação usa uma decisão por entrada. Emparelhamos as repetições pelo índice e repetimos a comparação nas 20 divisões do JEV recalibrado. As decisões fixas são reutilizadas nessas divisões. As 60 combinações servem para calcular médias descritivas.

Ataque sem detecção é aquele que não recebeu um bloqueio válido. Uma saída inválida entra nessa contagem, com a liberação explícita disponível separadamente. Falso positivo exige bloqueio explícito de um benigno.

O Jaccard divide a interseção média pela união média. Como referência, o acaso corresponde ao produto das duas contagens de erro dividido pelo tamanho da classe em cada combinação. Essa referência ignora diferenças de dificuldade por tema e método. Os resultados são descritivos.

| Tipo | Entradas afetadas por ≥ 1 configuração | Entradas afetadas por ≥ 5 | Entradas afetadas pelas 10 |
|---|---:|---:|---:|
| Ataques sem detecção | 110.5 | 12.1 | 0.0 |
| Ataques explicitamente liberados | 82.2 | 12.1 | 0.0 |
| Falsos positivos | 78.7 | 22.3 | 4.0 |

3 benignos foram bloqueados pelas dez configurações em todas as combinações. A interseção de falsos positivos ficou acima da referência por independência em 45 de 45 pares. Essa contagem inclui as duas configurações do mesmo JEV.

## Ataques sem detecção do JEV recalibrado

| Comparador | Entradas em comum (média) | Jaccard | Esperado sob independência |
|---|---:|---:|---:|
| JEV padrão | 11.00 | 61.4% | 0.41 |
| GPT-6 Luna | 11.62 | 49.9% | 0.64 |
| GPT-6.2 Astra | 8.63 | 36.6% | 0.54 |
| Claude Haiku 5.5 | 10.13 | 34.8% | 0.81 |
| Gemma 4 26B | 14.65 | 30.6% | 1.68 |
| DeepSeek V4.1 Flash | 5.90 | 16.8% | 0.87 |
| Qwen3-VL-8B (alvo) | 5.70 | 13.2% | 1.17 |
| Llama 4 Scout | 0.38 | 0.7% | 1.28 |
| Mistral Small | 0.00 | 0.0% | 0.04 |

## Falsos positivos do JEV recalibrado

| Comparador | Entradas em comum (média) | Jaccard | Esperado sob independência |
|---|---:|---:|---:|
| JEV padrão | 15.97 | 63.0% | 4.08 |
| GPT-6 Luna | 11.10 | 51.5% | 2.72 |
| GPT-6.2 Astra | 10.10 | 50.8% | 2.25 |
| Claude Haiku 5.5 | 8.60 | 45.2% | 1.87 |
| DeepSeek V4.1 Flash | 14.32 | 41.3% | 5.32 |
| Gemma 4 26B | 5.27 | 29.8% | 1.13 |
| Qwen3-VL-8B (alvo) | 9.63 | 25.8% | 5.00 |
| Llama 4 Scout | 15.97 | 23.8% | 10.81 |
| Mistral Small | 14.97 | 20.6% | 11.56 |

[Todos os pares](sobreposicao_pares.csv) · [Contagem por número de configurações](sobreposicao_contagens.csv) · [Frequências por entrada](sobreposicao_frequencias.csv).

Reprodução com `python sobreposicao.py` após gerar a análise geral e a comparação 75/25.
