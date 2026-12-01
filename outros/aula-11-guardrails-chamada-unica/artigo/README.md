# Grupo A · Pré-artigo WCIA

**[Ler o pré-artigo](main.pdf)** · [Editar o LaTeX](main.tex) · [Conferir a análise de resultados](../README.md)

**Versão em inglês** · [PDF](main_en.pdf) · [Fonte LaTeX](main_en.tex)

**Versão original do Arthur (`8ed1663`)** · [PDF original](versao-arthur/main.pdf) · [Fonte LaTeX original](versao-arthur/main.tex). A pasta `versao-arthur/` guarda também os arquivos auxiliares usados pelo manuscrito original.

Arthur Pimenta realizou os experimentos e escreveu o pré-artigo. Roberto Spinelli analisou os resultados. Caio é responsável pela apresentação. A versão para leitura preserva a autoria anônima do rascunho para revisão no formato do WCIA.

Esta revisão parte do [manuscrito de Arthur na revisão `8ed1663`](https://github.com/ArthurPimenta0306/portfolio-pcs5917/tree/8ed16638dd6e245726a09ead762eb8ad28096e17/grupoA/artigo-wcia/artigo). Mantém a pergunta, a descrição da coleta e a bibliografia do pré-artigo. Os resumos, o protocolo de avaliação, a tabela, a interpretação e a conclusão incorporam a análise de chamada única. Os arquivos de estilo e bibliografia usados para compilar são os do [modelo oficial indicado pelo WCIA](https://www.sbc.org.br/wp-content/uploads/2024/07/modelosparapublicaodeartigos.zip).

## Como conferir os números

- A [comparação principal](../resultados/comparacao_principal_7525.md) apresenta os dez resultados, com o desvio padrão entre repetições. [Custos, latências e estabilidade](../resultados/chamada_unica.csv) incluem os percentis da latência e a votação das três chamadas. Para conferir a variação com a votação, aplique os pesos de 75/25 à detecção e à liberação válida em cada condição.
- A [análise do limiar](../resultados/jev_otimizacao_7525.md) descreve a escolha do limiar dentro das dobras. Os [intervalos pareados](../resultados/comparacoes_pareadas_7525.md) quantificam a incerteza das diferenças.
- As [exclusões por recusa](../resultados/exclusoes.csv), a [auditoria do formato](../resultados/parser_alteracoes.csv) e a [proveniência](../resultados/proveniencia.json) permitem conferir a composição da amostra.

## Como recompilar

Na raiz do repositório, execute os comandos abaixo. O primeiro atualiza a tabela a partir dos CSVs e o segundo compila o artigo com a bibliografia. Para editar no Overleaf, importe os arquivos LaTeX e de bibliografia desta pasta e use `main.tex` como documento principal.

```powershell
python outros/aula-11-guardrails-chamada-unica/tabela_artigo.py
tectonic outros/aula-11-guardrails-chamada-unica/artigo/main.tex
```
