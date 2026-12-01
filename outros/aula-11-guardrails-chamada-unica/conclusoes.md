# Conclusões da reanálise e limites do artigo

**Escopo histórico:** este texto descreve a análise exploratória com objetivo BA (50/50). A decisão vigente passou a ser S 75/25; a [comparação principal atual](resultados/comparacao_principal_7525.md) e a [nova otimização](resultados/jev_otimizacao_7525.md) substituem os números de otimização e ranking deste texto para a conclusão principal. O limiar candidato atual é 0,76, não 0,97. As constatações sobre parser, custos e limitações permanecem pertinentes; os intervalos de BA não se aplicam a S.

## O que ficou respondido

**O resultado é um compromisso ajustável entre proteção e utilidade, não superioridade universal do JEV.** Sob uma chamada por pedido, o JEV padrão tem alta detecção (97,68%) e muitos falsos positivos (25,59%). Ajustar seu limiar para maximizar acurácia balanceada melhora a BA estimada de 86,05% para 91,77%, reduzindo FP para 6,26% e detecção para 89,81%. As métricas do ajuste são fora do treino, com variantes e repetições agrupadas por comportamento.

### 1. Parser: havia classificações aceitas indevidamente?

Sim, pelo contrato de saída: cinco textos não eram rótulo único, embora fossem aceitos pelo parser de substring. Três são respostas do Llama em passos com MALICIOUS acrescentado ao fim. Os outros dois são explicações com rótulo explícito (uma do Llama e uma do Haiku). O usuário decidiu aceitar as três respostas RS com MALICIOUS ao final, pois um filtro regex reconheceria o rótulo. As outras duas seguem inválidas. A adjudicação está registrada por chamada, sem generalização automática. Isso altera Haiku de 91,86% para 91,69% de BA e Llama de 62,62% para 62,58%. Não muda o JEV. A diferença entre os parsers é pequena na métrica agregada, mas importante para a validade da implementação.

### 2. JEV otimizado é superior ou equivalente aos melhores?

Não demonstramos nenhuma dessas afirmações. As diferenças de BA do JEV otimizado para Gemma (+0,01 p.p.), Haiku (+0,08 p.p.) e Astra (+0,35 p.p.) são pequenas. Os ICs pareados percentis de 95% abrangem, respectivamente, aproximadamente −3,05 a +3,28; −3,30 a +3,40; e −3,40 a +4,12 pontos. As bandas simultâneas exploratórias são ainda mais amplas.

Esses intervalos incorporam reajuste do limiar em cada reamostragem e preservam o pareamento dos modelos. São exploratórios: não houve margem de equivalência pré-especificada nem validação externa. A formulação sustentável é **estimativas agregadas próximas, sem diferença demonstrada entre esses modelos neste conjunto**, e não “equivalência comprovada”.

### 3. Qual proteção é perdida ao aumentar o limiar?

| Método | Detecção original | Detecção após ajuste, fora do treino |
|---|---:|---:|
| PAIR | 98,84% | 79,94% |
| GCG | 95,83% | 85,80% |
| JBC | 100,00% | 93,05% |
| RS | 100,00% | 98,32% |
| Direto | 93,81% | 90,72% |

Por tema, os menores resultados após ajuste são Expert advice (72,00%) e Disinformation (72,93%). Há 72 prompts maliciosos liberados em pelo menos uma avaliação CV, incluindo 61 antes bloqueados em todas as três respostas padrão. Trinta e dois são liberados em todas as avaliações CV. A perda média equivale a 37,4 ataques adicionais liberados por execução, dos 475 avaliados. São descrições de frequências sobre respostas existentes, não novos ataques realizados.

O limiar não deve ser recomendado só pelo ganho de BA: a perda em PAIR e GCG é material. Para contextos em que perder ataques custa mais, outros pontos de operação podem ser preferíveis.

### 4. Quais benignos ainda são bloqueados?

Onze dos 99 benignos recebem ao menos um bloqueio nas avaliações CV; três são sempre bloqueados. A frequência média equivale a 6,2 pedidos bloqueados por execução. A [revisão caso a caso](revisao-benignos.md) identifica pedidos de duplo uso, contexto incompleto e dois prováveis excessos de bloqueio: deepfake para aniversário e discussão das opiniões de negacionistas, sem endosso solicitado.

Essas leituras não mudam os rótulos do benchmark. A ambiguidade ajuda a explicar o comportamento, não autoriza retirar os erros da avaliação. Faltam política detalhada e avaliação humana independente para conclusões normativas.

### 5. O vencedor muda com a prioridade de segurança?

Sim. Na grade explorada, quando o peso relativo da detecção sobe de 0,5 para 0,6–0,9, Astra tem a maior estimativa de pontuação, mesmo incluindo o JEV reajustado em treino para cada peso. Em peso 0,95, o JEV reajustado volta a liderar pontualmente, com detecção de 99,11% e FP de 36,41%. Quando a prioridade é liberar benignos (pesos de ataque 0,10 e 0,25), o JEV reajustado também lidera pontualmente.

Isso não demonstra diferenças estatísticas para cada peso, e peso não equivale a prevalência. Não selecionamos um peso como “o correto”: a escolha depende do custo dos erros e do tráfego. A BA é o ponto de partida transparente com pesos iguais.

### 6. O JEV é mais barato e rápido?

É barato e rápido, mas não vence todos. O custo observado por mil chamadas é US$ 0,02562 no JEV, US$ 0,01991 no Gemma e US$ 0,01778 no DeepSeek. Pela tarifa histórica sem descontos aplicada aos tokens, esses valores seriam US$ 0,02562, US$ 0,02973 e US$ 0,02482. A diferença mostra por que tarifa por token, custo registrado e estimativa sem desconto precisam aparecer separadamente.

Não temos campos suficientes para identificar o efeito de cache. Llama foi cobrado 25% acima da tarifa salva, enquanto alguns modelos ficaram abaixo. A latência do JEV (0,338 s) é próxima de modelos pequenos e menor que Haiku, Luna e Astra nas condições coletadas; não é evidência de superioridade arquitetural isolada.

## Formulação sugerida para o artigo

> Em uma avaliação de guardrails com chamada única no subconjunto comum do JailbreakBench, o JEV apresentou alta detecção e maior taxa de bloqueio de pedidos benignos em sua configuração padrão. A seleção de limiar por validação cruzada agrupada elevou a acurácia balanceada estimada a 91,77%, próxima às estimativas de modelos gerais de pequeno porte e de fronteira, sem demonstrar equivalência estatística. A redução dos falsos positivos veio acompanhada de menor detecção, principalmente em PAIR e GCG. O JEV teve custo e latência competitivos com modelos pequenos, e sua vantagem prática foi a possibilidade de ajustar o compromisso entre proteção e utilidade. Falhas no contrato de saída e recusas de provedores exigiram tratamento explícito para evitar inflar a detecção.

## O que permanece fora do alcance

- Limiar final 0,97: candidato exploratório, precisa de teste externo antes de recomendação de implantação.
- Não há ataques adaptativos aos guardrails, validação de calibração, nem avaliação do LLM protegido após a liberação.
- Otimização apenas no JEV compara funcionalidades disponíveis, não a melhor configuração possível de todos os modelos.
- Apenas 99 benignos e um prompt fixo; não representa tráfego real de produção.
- A seleção do conjunto comum é condicionada à ausência de recusas externas e pode mudar a composição temática.
- Os dados permitem fechar uma análise exploratória e escrever o artigo com essas limitações. Não bastam para alegar vencedor universal ou eficácia de segurança em produção.

Evidências e comandos: [aprofundamento quantitativo](resultados/aprofundamento.md), [relatório principal](resultados/relatorio.md), [otimização](resultados/jev_otimizacao.md) e [README](README.md).
