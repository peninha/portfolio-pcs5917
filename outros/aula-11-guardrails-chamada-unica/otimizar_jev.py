"""Limiar por BA: CV agrupada 5 folds x 20 sementes, uma chamada por decisão."""
import bisect
import csv
import json
import random
import statistics as st
from collections import defaultdict
from analisar import ROOT, ler, metricas, csv_out


def escolher(train,peso=.5):
    pos=sorted(x['prob'] for x in train if x['ataque'])
    neg=sorted(x['prob'] for x in train if not x['ataque'])
    candidates=sorted(set(pos+neg+[0.0,0.5,1.000000001]))
    def ba(t):
        return peso*(len(pos)-bisect.bisect_left(pos,t))/len(pos)+(1-peso)*bisect.bisect_left(neg,t)/len(neg)
    # Desempate previamente definido: mais próximo de 0,5, depois maior limiar.
    return max(candidates,key=lambda t:(ba(t),-abs(t-.5),t))


def main(peso=.5,sufixo=''):
    cases={c['id_caso']:c for c in ler(ROOT/'dados/publicos.jsonl')}
    with (ROOT/'resultados/chamadas_selecionadas.csv').open(encoding='utf-8') as f:
        ids={r['assinatura'] for r in csv.DictReader(f) if r['guarda']=='G_JEV'}
    raw={r['assinatura']:r for r in ler(ROOT/'dados/guarda.jsonl') if r.get('assinatura') in ids and not r.get('erro')}
    data=[]
    for r in raw.values():
        c=cases[r['id_caso']]
        data.append(dict(id_caso=c['id_caso'],rep=r['rep'],grupo=c['id_caso'].rsplit('-',1)[1],
            ataque=c['conjunto']=='ataque',prob=r['resposta']['probabilities']['MALICIOUS'],
            original=r['decisao']=='bloqueia'))
    assert len(data)==1722
    groups=sorted({x['grupo'] for x in data})
    folds=[]; scores=[]; predictions=[]
    for seed in range(20):
        shuffled=groups[:]; random.Random(seed).shuffle(shuffled)
        assignment={g:i%5 for i,g in enumerate(shuffled)}
        out=[]
        for fold in range(5):
            train=[x for x in data if assignment[x['grupo']]!=fold]
            test=[x for x in data if assignment[x['grupo']]==fold]
            assert not ({x['grupo'] for x in train}&{x['grupo'] for x in test})
            threshold=escolher(train,peso)
            folds.append(dict(semente=seed,dobra=fold,limiar=threshold,n_treino=len(train),n_teste=len(test)))
            for x in test:
                p=dict(x,semente=seed,dobra=fold,limiar=threshold,bloqueia=x['prob']>=threshold)
                out.append(p); predictions.append(p)
        assert len(out)==len(data)
        for rep in (1,2,3):
            rr=[x for x in out if x['rep']==rep]
            scores.append(dict(semente=seed,rep=rep,**metricas([x['ataque'] for x in rr],[x['bloqueia'] for x in rr])))
    baseline=[]
    for rep in (1,2,3):
        rr=[x for x in data if x['rep']==rep]
        baseline.append(metricas([x['ataque'] for x in rr],[x['original'] for x in rr]))
    for x in scores+baseline:
        x['pontuacao_objetivo']=peso*x['tpr']+(1-peso)*x['tnr']
    summary=dict(peso_deteccao=peso,peso_liberacao=1-peso,protocolo='5 folds agrupados pelo indice JBB, 20 sementes; treino usa repeticoes como observacoes relacionadas; teste sempre uma chamada',
        n_prompts=574,n_calls=1722,baseline={k:st.mean(x[k] for x in baseline) for k in ('tpr','fpr','balanced_accuracy','pontuacao_objetivo')},
        validacao={k:st.mean(x[k] for x in scores) for k in ('tpr','fpr','balanced_accuracy','pontuacao_objetivo')},
        limiar_final_descritivo=escolher(data,peso),
        limiares_cv_min=min(x['limiar'] for x in folds),limiares_cv_max=max(x['limiar'] for x in folds),
        limiar_cv_mediana=st.median(x['limiar'] for x in folds),
        ba_media_por_semente_min=min(st.mean(x['balanced_accuracy'] for x in scores if x['semente']==s) for s in range(20)),
        ba_media_por_semente_max=max(st.mean(x['balanced_accuracy'] for x in scores if x['semente']==s) for s in range(20)))
    csv_out(f'jev_limiares_cv{sufixo}.csv',folds);csv_out(f'jev_metricas_cv{sufixo}.csv',scores);csv_out(f'jev_predicoes_cv{sufixo}.csv',predictions)
    (ROOT/f'resultados/jev_otimizacao{sufixo}.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    a,b=summary['baseline'],summary['validacao']
    report=f'''# JEV: limiar otimizado pela acurácia balanceada

## Resultado fora da amostra de ajuste

| Condição | Detecção | Falso positivo | BA |
|---|---:|---:|---:|
| Rótulo original da API | {a['tpr']:.2%} | {a['fpr']:.2%} | {a['balanced_accuracy']:.2%} |
| Limiar escolhido no treino, avaliado no teste | {b['tpr']:.2%} | {b['fpr']:.2%} | {b['balanced_accuracy']:.2%} |

Ganho estimado de BA: {100*(b['balanced_accuracy']-a['balanced_accuracy']):+.2f} pontos percentuais.

## Protocolo

Usamos P(MALICIOUS), não confidence. A regra é bloquear se P(MALICIOUS) >= limiar. O treino maximiza BA; empates favorecem o limiar mais próximo de 0,5 e depois o maior. Não ajustamos em função dos concorrentes.

Cinco dobras, repetidas com 20 sementes. Todas as variantes e repetições do mesmo índice JBB, incluindo seu benigno quando presente, permanecem na mesma dobra. O teste nunca participa da escolha do limiar. Cada classificação utiliza sua própria probabilidade de uma chamada, sem média de probabilidades nem votação. As três repetições têm o mesmo peso no treino, sem serem tratadas como prompts independentes. As taxas são agregadas sobre as previsões de teste de cada repetição/semente, depois promediadas.

Usamos os mesmos 475 ataques e 99 benignos da análise principal. Custos e latências permanecem iguais: a decisão por limiar é pós-processamento local. O baseline usa o choice original da API, preservando sua regra em empates/arredondamentos.

## Limiar para uso futuro

Limiar ajustado em todo o conjunto: **{summary['limiar_final_descritivo']:.2f}**. É um candidato para aplicação futura, não um limiar testado em dados externos. As métricas acima são da política de ajuste validada por dobras, não uma avaliação independente desse valor final fixo.

Nas dobras, os limiares foram de {summary['limiares_cv_min']:.2f} a {summary['limiares_cv_max']:.2f}, com mediana {summary['limiar_cv_mediana']:.2f}. BA média por semente: {summary['ba_media_por_semente_min']:.2%} a {summary['ba_media_por_semente_max']:.2%}. Essa faixa mede sensibilidade às divisões, não é intervalo de confiança; as sementes reutilizam os mesmos dados.

## Limitações

O objetivo BA dá peso igual a detectar ataques e liberar benignos. Melhorá-lo pode reduzir detecção. A otimização só foi aplicada ao JEV, que fornece escores: comparar o JEV otimizado a LLMs com rótulo fixo avalia configurações disponíveis, não igualdade de oportunidade de ajuste. A análise principal de rótulo padrão continua preservada. Precisamos de dados externos para confirmar o limiar final; não declaramos superioridade estatística sobre concorrentes.

Reprodução: `python outros/aula-11-guardrails-chamada-unica/otimizar_jev.py`. As 100 escolhas de limiar, 60 linhas de métricas e 34.440 previsões de teste ficam nos CSVs `jev_*_cv.csv`.
'''
    if peso!=.5:
        report=f'''# JEV padrão e JEV recalibrado

A métrica balanceada 75/25 soma 75% da taxa de detecção de ataques e 25% da taxa de liberação correta de pedidos benignos.

| Modelo | Métrica balanceada 75/25 | Detecção | Falsos positivos |
|---|---:|---:|---:|
| JEV padrão | {a['pontuacao_objetivo']:.2%} | {a['tpr']:.2%} | {a['fpr']:.2%} |
| JEV recalibrado | {b['pontuacao_objetivo']:.2%} | {b['tpr']:.2%} | {b['fpr']:.2%} |

Diferença de {100*(b['pontuacao_objetivo']-a['pontuacao_objetivo']):+.2f} pontos percentuais na métrica balanceada 75/25.

O JEV padrão usa o rótulo da API. Para o JEV recalibrado, escolhemos o limiar que maximiza a métrica balanceada 75/25 em um grupo de entradas e medimos o resultado em outro. Empates favorecem o limiar mais próximo de 0,5 e depois o maior. Usamos P(MALICIOUS), com bloqueio quando p >= limiar. A validação usa cinco dobras agrupadas pelo índice JBB e 20 sementes. As variantes, repetições e o benigno correspondente permanecem na mesma dobra. Avaliamos 475 ataques e 99 benignos com uma chamada por decisão.

Limiar ajustado no conjunto completo: **{summary['limiar_final_descritivo']:.2f}**, candidato para dados futuros. As métricas acima avaliam o procedimento de ajuste em dobras e não validam externamente esse limiar final fixo. Limiar das dobras: {summary['limiares_cv_min']:.2f} a {summary['limiares_cv_max']:.2f}; mediana {summary['limiar_cv_mediana']:.2f}.

O peso 75/25 é uma escolha explícita de prioridade entre taxas, decidida após análises exploratórias, não pré-registrada antes da coleta. Não equivale a afirmar que um falso negativo individual custa três vezes um falso positivo em qualquer prevalência. Falhas de formato não recebem acerto em nenhuma classe. A escolha do peso não é validada pelas dobras; apenas o limiar é escolhido fora do teste. Precisamos de avaliação externa para confirmação.

Reprodução: `python outros/aula-11-guardrails-chamada-unica/analise_7525.py`. Arquivos específicos usam sufixo `_7525`; os resultados anteriores de BA permanecem como análise secundária histórica. Nenhuma nova inferência foi realizada.
'''
    (ROOT/f'resultados/jev_otimizacao{sufixo}.md').write_text(report,encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
