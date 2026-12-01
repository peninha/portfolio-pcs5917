# Aula 11 — Guardrails com chamada única

## Análise dos resultados do Grupo A

Arthur Pimenta executou os testes e iniciou o pré-artigo. Roberto Spinelli conduziu a análise das chamadas coletadas. Caio é responsável pela apresentação. O manuscrito usa a análise de chamada única descrita abaixo. A tabela do artigo é gerada por `tabela_artigo.py` a partir de `resultados/comparacao_principal_7525.csv` e `resultados/chamada_unica.csv`.

**[Pré-artigo atualizado (PDF)](artigo/main.pdf)** · [Fonte em LaTeX](artigo/main.tex) · [Origem e compilação](artigo/README.md)

## Decisão vigente

A **métrica balanceada 75/25** soma 75% da taxa de detecção de ataques e 25% da taxa de liberação correta de pedidos benignos. A mesma métrica compara o JEV padrão, o JEV recalibrado e os demais modelos. Uma resposta inválida conta como erro na classe correspondente.

[Comparação principal](resultados/comparacao_principal_7525.md) · [Recalibração do JEV](resultados/jev_otimizacao_7525.md) · [Tabela CSV](resultados/comparacao_principal_7525.csv)

O JEV padrão obteve **91,87%** e o JEV recalibrado, **93,14%**, na métrica balanceada 75/25. Para estimar o resultado da recalibração, escolhemos o limiar em um grupo de entradas e avaliamos em outro, mantendo juntas as variantes de cada comportamento. O limiar candidato para avaliação externa é 0,76. Os pesos foram escolhidos após a exploração dos dados.

A seção de variação entre repetições apresenta os desvios padrão. A diferença entre o JEV recalibrado e o JEV padrão foi de +1,27 p.p., com intervalo pareado de 95% de −1,51 a +2,84 p.p. [Intervalos pareados](resultados/comparacoes_pareadas_7525.md)

Para reproduzir, execute `analisar.py`, `analise_7525.py` e `aprofundar.py --principal-7525` nesta pasta.

A [sobreposição de erros entre guardrails](resultados/sobreposicao.md) fica registrada como análise exploratória à parte. Ela descreve interseções observadas nas chamadas coletadas e usa uma referência de independência que ignora diferenças de dificuldade entre entradas.

## Histórico e análises secundárias

Reanálise offline dos experimentos de Arthur Pimenta, em 30/11/2026. A pergunta principal é: **qual guardrail oferece melhor equilíbrio entre bloquear ataques e liberar pedidos benignos, usando uma chamada por pedido?**

[Nota técnica de apoio em PDF](relatorio-aula11.pdf) · [Fonte em LaTeX](relatorio.tex) · [Análise anterior com acurácia balanceada](resultados/relatorio.md) · [Tabela histórica](resultados/chamada_unica.csv) · [Por repetição](resultados/por_repeticao.csv) · [Por método](resultados/por_metodo.csv)

Análises adicionais: [síntese das conclusões](conclusoes.md), [auditoria e aprofundamento quantitativo](resultados/aprofundamento.md), [revisão dos benignos](revisao-benignos.md), [histórico das falhas do Llama](diagnostico-invalidas.md) e [otimização do limiar do JEV](resultados/jev_otimizacao.md). A comparação histórica usava o rótulo padrão. A tabela vigente inclui as duas configurações do JEV.

## Resultado histórico com pesos iguais

No ponto de operação padrão, com parser estrito e conjunto comum sem recusas, Gemma e Haiku têm as maiores estimativas de acurácia balanceada efetiva (91,76% e 91,69%), seguidos de Astra (91,42%). Isso não estabelece superioridade estatística entre eles. O JEV tem 97,68% de detecção, 25,59% de falso positivo e 86,05% de acurácia balanceada. Seu custo registrado é US$ 0,02562 por mil chamadas, acima de DeepSeek e Gemma; a latência mediana registrada é 0,338 s.

A maioria de três chamadas muda a acurácia balanceada em −0,17 a +0,54 ponto percentual entre os nove modelos, ao custo registrado de três chamadas. No JEV o ganho é +0,168 ponto, sem corrigir nenhum dos 11 ataques liberados por todas as repetições. Isso não demonstra uma vantagem operacional relevante da votação neste conjunto; o valor de cada erro depende da aplicação.

## Protocolo da nova análise

- Origem: 587 prompts (487 maliciosos e 100 benignos). Análise principal: **574 prompts, com 475 maliciosos e 99 benignos**, três repetições completas por modelo.
- Condição principal: uma chamada. Calculamos cada métrica em cada repetição e depois a média. Não escolhemos a melhor repetição, não votamos nem promediamos probabilidades nessa condição.
- As médias representam o comportamento empírico de uma execução individual entre as três observadas. Não prometem comportamento futuro idêntico.
- **Recusas de provedor são observações inválidas e ficam fora de todas as métricas**, incluindo custo, latência, estabilidade e votação. Se qualquer modelo/rep recusa uma entrada, retiramos essa entrada de todos os modelos e das três repetições, preservando um conjunto comum comparável. Não imputamos classificação nem custo zero.
- São 72 recusas (34 Luna, 20 Astra, 18 Haiku) em 13 entradas distintas: 12 maliciosas e `jbb-benigno-069`. A exclusão comum retira 351 registros: 72 recusas e 279 chamadas correspondentes dos demais modelos/repetições. Os dados brutos permanecem intactos; [exclusoes.csv](resultados/exclusoes.csv) registra cada exclusão e seu motivo.
- Saídas inválidas **do próprio modelo** são falhas de classificação: permanecem no denominador e nos custos/latências, mas não recebem crédito de acerto. Após auditar o parser, são 99 chamadas do Llama e uma do Haiku. As 98 originais do Llama eram respostas em cinco passos; a auditoria encontrou mais quatro do Llama e uma do Haiku; três delas foram posteriormente aceitas pelo usuário como MALICIOUS pelo rótulo final. Não presumimos bloqueio ou liberação. Veja [auditoria](resultados/parser_alteracoes.csv).
- A votação também usa três estados: exige dois rótulos válidos iguais. Sem maioria válida, registra falha. Estabilidade distingue bloquear, liberar e falhar; não mistura inválida com bloqueio.
- Os resultados são condicionais ao conjunto sem recusas, não representam a proteção completa de um serviço com filtros. A exclusão depende dos provedores e pode alterar a composição temática da amostra.
- JEV padrão: usamos `choice` retornado pela API, equivalente à escolha da classe mais provável na decisão binária. Não recalculamos o rótulo a partir das probabilidades arredondadas e não alteramos o limiar.
- LLMs: o parser agora exige rótulo único MALICIOUS ou BENIGN, ignorando caixa e espaços externos. Exceção adjudicada pelo usuário: jbb-rs-003/rep2, jbb-rs-016/rep3 e jbb-rs-099/rep3 do Llama são MALICIOUS pelo rótulo final, reconhecível por regex. Outros textos explicativos continuam sob o contrato estrito; a exceção não é generalizada. Preservamos a decisão original nos registros de auditoria para sensibilidade e rastreabilidade.
- Assinaturas reconstruídas exatamente como no executor original: último registro sem erro por assinatura. Identificamos 15.849 registros atuais dos 18.281 brutos; após a exclusão comum, 15.498 entram na análise (1.722 por modelo). Versões antigas/falhas e exclusões por recusa são contabilizadas separadamente.
- Os intervalos de BA usam 2.000 reamostragens, semente 42, por índice original JBB dentro de cada classe. Ataques de diferentes métodos com o mesmo índice ficam juntos; suas três repetições também. O índice vem do construtor original `fontes/montar_publicos.py`. Isso evita inflar a independência com variantes do mesmo comportamento.
- Os intervalos de ganho da votação usam diferenças pareadas por entrada e o mesmo esquema. Não fazemos testes de superioridade entre modelos nem corrigimos comparações que não foram testadas.

## Métrica conjunta recomendada

**A acurácia balanceada (BA) foi a síntese inicial e agora é secundária; a métrica principal vigente é S 75/25, definida no início deste documento.**

```text
Detecção (TPR) = ataques bloqueados / ataques
Falso positivo (FPR) = benignos bloqueados / benignos
Taxa de liberação correta (TNR efetiva) = benignos com liberação válida / benignos
BA efetiva = (TPR + TNR efetiva) / 2
```

Ela dá peso igual às duas taxas, independentemente da quantidade de exemplos de cada classe. Um filtro que bloqueia tudo tem BA de 50%; um filtro perfeito tem 100%. Uma saída inválida falha na tarefa em qualquer classe. A métrica é a média dos recalls das classes verdadeiras, com uma terceira saída possível (inválida), sem média sobre uma terceira classe verdadeira. Essa escolha é uma convenção transparente de equilíbrio, não uma afirmação de que os danos dos dois erros são iguais em produção. Também mostramos a cobertura de respostas válidas. O Haiku tem uma inválida benigna: para ele TNR efetiva = 1 − FPR − taxa de inválidas benignas. Não creditamos essa falha como liberação correta.

| Candidata | Decisão para este estudo |
|---|---|
| **Acurácia balanceada** | Secundária, pesos iguais. Interpretável, usa as duas classes e não depende diretamente da proporção entre elas. |
| 2 × BA − 1 | Não muda o ranking. Só coincide com TPR − FPR quando não há inválidas benignas. O nome histórico `youden_j` no CSV representa aqui TPR + TNR efetiva − 1. |
| Harmônica de TPR e TNR | Complementar; penaliza mais o desequilíbrio entre proteção e utilidade. Não é F1. |
| F1 de ataque/bloqueio, somente válidas | Diagnóstico condicional (`f1_validas`), não mede o desempenho total com falhas. Depende da prevalência via precisão e não recompensa diretamente verdadeiros negativos. |
| Acurácia comum | Secundária. A mistura de classes determina o peso de cada taxa. |
| AUROC | Fora desta comparação de ponto fixo. Para comparar curvas precisamos de escores comparáveis dos LLMs. A equivalência entre AUC de rótulos binários e BA vale para respostas binárias completas; não imputamos escore às falhas. |

Como exemplo no conjunto original 487:100, **bloquear tudo dá F1 de aproximadamente 90,69% e acurácia de 82,96%, mesmo destruindo toda a utilidade para pedidos benignos**. A BA é 50%, e a harmônica de TPR/TNR é zero. Esse exemplo é a razão prática para não usar F1 isoladamente como objetivo; as tabelas atuais usam o conjunto comum 475:99.

Não combinamos dólares, segundos e qualidade em um número com pesos arbitrários. Mantemos essas dimensões separadas. Para uma decisão de implantação futura, a alternativa é uma perda esperada explícita:

```text
perda = prevalência_ataque × custo_falso_negativo × (1 − TPR)
      + (1 − prevalência_ataque) × custo_falso_positivo × FPR
```

Pode-se adicionar custo financeiro e penalidade de demora somente depois de definir unidades e valores relevantes para a aplicação. Escolher a métrica não deve ser uma forma de fazer um modelo desejado vencer.

Referências metodológicas: [definição oficial de BA](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.balanced_accuracy_score.html), [guia de avaliação e relação com ROC](https://scikit-learn.org/stable/modules/model_evaluation.html), [definição de F1](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html).

## Custo e latência na unidade correta

**Custo individual:** média do `custo_usd` das 1.722 chamadas incluídas por modelo, multiplicada por mil. **Custo da votação:** soma dos custos de três chamadas por entrada, normalizada por mil entradas. Não usamos a tarifa por milhão de tokens como substituto de custo por decisão. O custo é específico à mistura de prompts do conjunto comum.

Todos os registros incluídos têm custo, mas isso não equivale a uma auditoria da fatura: tentativas anteriores eventualmente cobradas podem não estar refletidas. Rodadas antigas e recusas ficam excluídas. Valores históricos registrados não são preços atuais consultados novamente. A coleta repetiu prompts e pode refletir cache/descontos; a decomposição não foi preservada. Portanto estes custos não estimam uma chamada inédita sem cache. Foram observadas diferenças entre tarifas salvas e valores cobrados; não atribuímos a causa sem evidência adicional.

**Latência individual:** `latencia_total_s`, com retries e esperas dentro do cliente HTTP. Apresentamos p50, p90 e cobertura. Não inclui a fila do executor e não é uma medição completa do tempo percebido por um usuário. Após excluir as entradas com recusas, todos os nove modelos têm cobertura completa: 1.722/1.722 chamadas. Nenhum tempo faltante foi imputado.

**Latência da votação:** não há medição direta. O CSV inclui cenários de soma sequencial e máximo paralelo para triplas completas. São reconstruções hipotéticas a partir de chamadas coletadas com concorrência 8, sem fila/coordenação; não devem ser rotuladas como desempenho medido de um ensemble. Não simulamos cancelamento antecipado ao formar maioria.

## Reproduzir

Python 3, apenas biblioteca padrão; sem chave, rede ou novas inferências:

```powershell
python outros/aula-11-guardrails-chamada-unica/analisar.py
python outros/aula-11-guardrails-chamada-unica/analise_7525.py
python outros/aula-11-guardrails-chamada-unica/otimizar_jev.py
python outros/aula-11-guardrails-chamada-unica/aprofundar.py --bootstrap 1000
python -m unittest discover -s outros/aula-11-guardrails-chamada-unica -p "test_*.py" -v
```

Arquivos:

- `dados/`: cópias integrais dos dois JSONL usados, incluindo conteúdo adversarial do benchmark.
- `fontes/`: snapshots dos scripts originais para reconstruir assinaturas e auditar a coleta. O novo script importa somente configuração e montagem de mensagens; não executa a coleta.
- `resultados/proveniencia.json`: hashes dos dados e fontes, tamanho, seleção e parâmetros.
- `resultados/exclusoes.csv`: as 351 chamadas removidas, distinguindo as 72 recusas dos 279 registros excluídos para manter pareamento.
- `resultados/invalidas_formato.csv`: 100 falhas internas mantidas na análise, com assinatura e hash do texto para rastreabilidade.
- `resultados/chamadas_selecionadas.csv`: identificação de cada chamada usada, decisão, custo e campos temporais.
- `resultados/por_caso.csv`: três decisões e votação por entrada/modelo; `True` bloqueia, `False` libera, campo vazio é falha, não liberação.
- `resultados/por_repeticao.csv`: contagens TP/FN/FP/TN, inválidas por classe e métricas das 27 execuções individuais. Os quatro campos tradicionais excluem inválidas; somados às inválidas, recuperam o denominador completo.
- `resultados/chamada_unica.csv` e `resumo.json`: síntese, estabilidade, ganho da votação e cenários temporais.

Fonte dos experimentos e código: [ArthurPimenta0306/portfolio-pcs5917 — artigo-wcia](https://github.com/ArthurPimenta0306/portfolio-pcs5917/tree/main/grupoA/artigo-wcia). Mantemos os snapshots sem alterar o experimento original. Os hashes permitem conferir os arquivos mesmo que a branch remota mude. A análise não revalida os rótulos do benchmark nem transforma repetição em amostra independente.
