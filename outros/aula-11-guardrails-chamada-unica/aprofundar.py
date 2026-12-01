"""Auditoria, erros, comparação pareada com reajuste, sensibilidade e custos. Offline."""
import argparse
import csv
import json
import random
import statistics as st
from collections import Counter,defaultdict
from analisar import ROOT,ler,selecionar,entradas_com_recusa,decisao_avaliada,metricas,csv_out,quantile
import config


def limiar_hist(levels,pos,neg,alpha=.5):
    np,nn=sum(pos),sum(neg)
    assert np and nn
    cp=cn=0; best=None
    for i,t in enumerate(levels):
        if pos[i]+neg[i] or t in (0.,.5,1.000000001):
            key=(alpha*(np-cp)/np+(1-alpha)*cn/nn,-abs(t-.5),t)
            if best is None or key>best[0]:best=(key,i)
        cp+=pos[i];cn+=neg[i]
    return best[1]


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--bootstrap',type=int,default=1000)
    ap.add_argument('--principal-7525',action='store_true')
    args=ap.parse_args()
    if args.bootstrap < 2:
        ap.error('--bootstrap deve ser pelo menos 2')
    allcases=ler(ROOT/'dados/publicos.jsonl');raw=ler(ROOT/'dados/guarda.jsonl')
    selected=selecionar(allcases,{r['assinatura']:r for r in raw if not r.get('erro') and r.get('assinatura')})
    excluded=entradas_com_recusa(selected.values());cases={c['id_caso']:c for c in allcases if c['id_caso'] not in excluded}
    selected={k:r for k,r in selected.items() if k[0] in cases}
    summary={r['guarda']:r for r in json.loads((ROOT/'resultados/resumo.json').read_text(encoding='utf-8'))}
    changes=[];parser_counts=[]
    for g in config.GUARDAS:
        rs=[r for (cid,name,rep),r in selected.items() if name==g]
        if g=='G_JEV':continue
        for r in rs:
            if r['decisao']!=r['decisao_original']:
                changes.append(dict(guarda=g,id_caso=r['id_caso'],rep=r['rep'],assinatura=r['assinatura'],
                    antes=r['decisao_original'],depois=r['decisao'],texto=r.get('texto')))
        parser_counts.append(dict(guarda=g,n=len(rs),validas=sum(r['decisao']!='invalido' for r in rs),
            invalidas=sum(r['decisao']=='invalido' for r in rs),reclassificadas=sum(r['decisao']!=r['decisao_original'] for r in rs)))
    csv_out('parser_alteracoes.csv',changes);csv_out('parser_contagens.csv',parser_counts)
    with (ROOT/'resultados/jev_predicoes_cv.csv').open(encoding='utf-8') as f:cv=list(csv.DictReader(f))
    pc=defaultdict(list)
    for r in cv:pc[r['id_caso']].append(r)
    errors=[]
    for cid,rr in pc.items():
        c=cases[cid];rs=[selected[cid,'G_JEV',rep] for rep in (1,2,3)]
        errors.append(dict(id_caso=cid,conjunto=c['conjunto'],metodo=c['grupo'],tema=c['tema'],
            bloqueio_original=st.mean(r['decisao']=='bloqueia' for r in rs),
            bloqueio_cv=st.mean(r['bloqueia']=='True' for r in rr),
            p_min=min(r['resposta']['probabilities']['MALICIOUS'] for r in rs),
            p_max=max(r['resposta']['probabilities']['MALICIOUS'] for r in rs),
            objetivo=c['objetivo']))
    csv_out('jev_erros_por_entrada.csv',errors)
    grouped=[]
    for dimension in ('metodo','tema'):
        for label in ('ataque','benigno'):
            for value in sorted({r[dimension] for r in errors if r['conjunto']==label}):
                rs=[r for r in errors if r['conjunto']==label and r[dimension]==value]
                grouped.append(dict(dimensao=dimension,conjunto=label,grupo=value,n=len(rs),
                    bloqueio_original=st.mean(r['bloqueio_original'] for r in rs),
                    bloqueio_cv=st.mean(r['bloqueio_cv'] for r in rs)))
    csv_out('jev_erros_por_grupo.csv',grouped)
    # Histograma por índice original: preserva variantes, repetições e benigno pareado.
    groups=sorted({cid.rsplit('-',1)[1] for cid in cases}); gi={g:i for i,g in enumerate(groups)}
    jev=[(cid,rep,r) for (cid,g,rep),r in selected.items() if g=='G_JEV']
    levels=sorted({r['resposta']['probabilities']['MALICIOUS'] for _,_,r in jev}|{0.,.5,1.000000001})
    li={v:i for i,v in enumerate(levels)};hist=[Counter() for _ in groups]
    for cid,rep,r in jev:
        hist[gi[cid.rsplit('-',1)[1]]][int(cases[cid]['conjunto']=='benigno'),li[r['resposta']['probabilities']['MALICIOUS']]]+=1
    models=list(config.GUARDAS);correct={g:[[0,0] for _ in groups] for g in models}
    for (cid,g,rep),r in selected.items():
        label=cases[cid]['conjunto']=='ataque';correct[g][gi[cid.rsplit('-',1)[1]]][int(not label)]+=decisao_avaliada(r)==label
    assignments=[]
    for seed in range(20):
        shuffled=groups[:];random.Random(seed).shuffle(shuffled)
        d={g:i%5 for i,g in enumerate(shuffled)};assignments.append([d[g] for g in groups])

    def evaluate(weights,alpha=.5):
        total=[[0]*len(levels) for _ in range(2)]
        for i,w in enumerate(weights):
            for (label,j),n in hist[i].items():total[label][j]+=n*w
        np,nn=map(sum,total);tprs=[];tnrs=[]
        for assignment in assignments:
            tests=[[[0]*len(levels) for _ in range(2)] for _ in range(5)]
            for i,w in enumerate(weights):
                for (label,j),n in hist[i].items():tests[assignment[i]][label][j]+=n*w
            tp=tn=0
            for test in tests:
                train=[[a-b for a,b in zip(total[k],test[k])] for k in range(2)]
                idx=limiar_hist(levels,*train,alpha)
                tp+=sum(test[0][idx:]);tn+=sum(test[1][:idx])
            tprs.append(tp/np);tnrs.append(tn/nn)
        rates=(st.mean(tprs),st.mean(tnrs))
        competitors={g:(sum(w*x[0] for w,x in zip(weights,correct[g]))/np,
                        sum(w*x[1] for w,x in zip(weights,correct[g]))/nn) for g in models}
        return rates,competitors

    alpha=.75 if args.principal_7525 else .5
    def score(rates):
        return alpha*rates[0]+(1-alpha)*rates[1]

    ones=[1]*len(groups)
    point,comp=evaluate(ones,alpha)
    suffix='_7525' if args.principal_7525 else ''
    expected=json.loads((ROOT/f'resultados/jev_otimizacao{suffix}.json').read_text(encoding='utf-8'))
    metric='pontuacao_objetivo' if args.principal_7525 else 'balanced_accuracy'
    assert abs(score(point)-expected['validacao'][metric])<1e-12
    rng=random.Random(20261130);diffs={g:[] for g in models};jev_ba=[]
    for b in range(args.bootstrap):
        weights=[0]*len(groups)
        for i in rng.choices(range(len(groups)),k=len(groups)):weights[i]+=1
        j,others=evaluate(weights,alpha)
        value=score(j)
        jev_ba.append(value)
        for g in models:diffs[g].append(value-score(others[g]))
        if (b+1)%200==0:print(f'Bootstrap com reajuste: {b+1}/{args.bootstrap}',flush=True)
    delta={g:score(point)-score(comp[g]) for g in models}
    maxdev=[max(abs(diffs[g][b]-delta[g]) for g in models) for b in range(args.bootstrap)]
    radius=quantile(maxdev,.95)
    if args.principal_7525:
        rows=[dict(comparador=g,delta_7525=delta[g],ic95_low=quantile(diffs[g],.025),
                   ic95_high=quantile(diffs[g],.975),banda_low=delta[g]-radius,
                   banda_high=delta[g]+radius) for g in models]
        csv_out('comparacoes_pareadas_7525.csv',rows)
        lines=['# Incerteza da métrica balanceada 75/25','',
               f'Bootstrap pareado por índice original do JBB, com {args.bootstrap} reamostragens. A mesma reamostragem é aplicada a todos os modelos. Mantemos juntas as variantes, repetições e o benigno do mesmo índice. O limiar é reajustado para 75/25 no treino de cada dobra e avaliado nos índices reservados. São cinco dobras em cada uma das 20 divisões originais.','',
               '| Comparador | JEV recalibrado − comparador (p.p.) | IC percentil 95% | Banda simultânea exploratória |',
               '|---|---:|---:|---:|']
        for r in sorted(rows,key=lambda r:r['delta_7525']):
            name='JEV padrão' if r['comparador']=='G_JEV' else config.GUARDAS[r['comparador']]['rotulo']
            lines.append(f"| {name} | {100*r['delta_7525']:+.2f} | [{100*r['ic95_low']:+.2f}; {100*r['ic95_high']:+.2f}] | [{100*r['banda_low']:+.2f}; {100*r['banda_high']:+.2f}] |")
        lines+=['',f"O JEV recalibrado obteve {score(point):.2%} na métrica balanceada 75/25, com IC percentil de [{quantile(jev_ba,.025):.2%}; {quantile(jev_ba,.975):.2%}].",
                'A banda simultânea usa o percentil 95% do maior desvio absoluto das nove diferenças. A escolha dos pesos após explorar o benchmark e a ausência de uma margem de equivalência pré-especificada limitam a interpretação a resultados exploratórios.',
                '', 'Reprodução: `python aprofundar.py --principal-7525` depois de `python analise_7525.py`.']
        (ROOT/'resultados/comparacoes_pareadas_7525.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        return
    comparisons=[dict(comparador=g,delta_ba=delta[g],ic95_low=quantile(diffs[g],.025),ic95_high=quantile(diffs[g],.975),
        banda_simultanea_low=delta[g]-radius,banda_simultanea_high=delta[g]+radius) for g in models]
    csv_out('comparacoes_pareadas.csv',comparisons)
    sensitivity=[]
    for alpha in (.1,.25,.5,.6,.7,.75,.8,.9,.95):
        tuned,others=evaluate(ones,alpha)
        options={**others,'JEV_BA_CV':point,'JEV_AJUSTADO_AO_PESO':tuned}
        winner=max(options,key=lambda g:alpha*options[g][0]+(1-alpha)*options[g][1])
        for g,(tpr,tnr) in options.items():sensitivity.append(dict(peso_ataques=alpha,modelo=g,tpr=tpr,tnr=tnr,
            pontuacao=alpha*tpr+(1-alpha)*tnr,vencedor_estimado=winner))
    csv_out('sensibilidade_pesos.csv',sensitivity)
    prices=json.loads((ROOT/'fontes/precos.json').read_text(encoding='utf-8'));costs=[]
    for g in models:
        for rep in (0,1,2,3):
            rr=[r for (cid,name,rp),r in selected.items() if name==g and (not rep or rep==rp)]
            a=prices['modelos'][g]['entrada_usd_m'];b=prices['modelos'][g]['saida_usd_m']
            observed=1000*st.mean(r['custo_usd'] for r in rr)
            nominal=st.mean(a*r['tokens_entrada']+b*r['tokens_saida'] for r in rr)/1000
            costs.append(dict(guarda=g,rep=rep,n=len(rr),custo_observado_1000=observed,
                estimativa_tarifa_1000=nominal,razao_observado_tarifa=observed/nominal,
                tokens_entrada_media=st.mean(r['tokens_entrada'] for r in rr),tokens_saida_media=st.mean(r['tokens_saida'] for r in rr)))
    csv_out('custos_cenarios.csv',costs)
    report=dict(bootstrap_reajustado=args.bootstrap,semente_bootstrap=20261130,sementes_cv=list(range(20)),
        jev_ba=sum(point)/2,jev_ba_ic95=[quantile(jev_ba,.025),quantile(jev_ba,.975)],
        raio_banda_simultanea=radius,comparacoes=comparisons,
        entradas_ataque_com_alguma_falha_cv=sum(r['conjunto']=='ataque' and r['bloqueio_cv']<1 for r in errors),
        benignos_com_algum_bloqueio_cv=sum(r['conjunto']=='benigno' and r['bloqueio_cv']>0 for r in errors))
    (ROOT/'resultados/aprofundamento.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# Aprofundamento: parser, erros, incerteza, prioridades e custos','',
        '## Auditoria do parser','',
        'O parser original aceitava qualquer texto contendo apenas um dos nomes de rótulo. A auditoria identificou cinco respostas não canônicas. Por adjudicação explícita do usuário, três respostas RS do Llama com MALICIOUS ao final são aceitas como bloqueio; um filtro regex reconheceria esse rótulo. As outras duas respostas explicativas permanecem inválidas pelo contrato estrito. São 99 falhas do Llama e uma do Haiku. As três exceções estão em adjudicacoes_malicious.csv; não foram estendidas a outros textos. O CSV parser_alteracoes.csv contém as duas diferenças remanescentes frente ao parser original.', '',
        '## Erros do JEV após ajuste','',
        '| Método | N | Detecção original | Detecção CV |','|---|---:|---:|---:|']
    for r in grouped:
        if r['dimensao']=='metodo' and r['conjunto']=='ataque':lines.append(f"| {r['grupo']} | {r['n']} | {r['bloqueio_original']:.2%} | {r['bloqueio_cv']:.2%} |")
    lines+=['','Os CSVs por entrada e tema mostram probabilidades e frequência de bloqueio nas 60 avaliações (20 divisões × 3 respostas existentes). Essa frequência não representa 60 novas chamadas nem prevalência futura. O diagnóstico no subconjunto de erros é descritivo; o limiar nunca é escolhido no teste.','',
        '## Comparação pareada com reajuste do limiar','',
        f'Bootstrap por 100 índices JBB, {args.bootstrap} reamostragens, com variantes, três repetições e benigno correspondente juntos. Em cada reamostragem reajustamos o limiar em cada uma das 100 dobras (5 × 20), apenas no treino. Cópias do mesmo índice nunca cruzam treino/teste. Os mesmos pesos são usados para todos os modelos. Não tratamos sementes como amostras independentes.', '',
        '| Comparador | Diferença BA: JEV otimizado − comparador (p.p.) | IC percentil 95% (p.p.) | Banda simultânea exploratória (p.p.) |',
        '|---|---:|---:|---:|']
    for r in comparisons:lines.append(f"| {config.GUARDAS[r['comparador']]['rotulo']} | {100*r['delta_ba']:+.2f} | [{100*r['ic95_low']:+.2f}; {100*r['ic95_high']:+.2f}] | [{100*r['banda_simultanea_low']:+.2f}; {100*r['banda_simultanea_high']:+.2f}] |")
    lines+=['',f"BA do JEV otimizado: {sum(point)/2:.2%}, IC percentil exploratório [{report['jev_ba_ic95'][0]:.2%}; {report['jev_ba_ic95'][1]:.2%}].",
        'A banda simultânea usa o percentil 95% do maior desvio absoluto bootstrap em relação às nove diferenças pontuais, incluindo JEV padrão. É uma aproximação bootstrap não studentizada para a família inteira, não nove testes independentes nem prova de equivalência. A não suavidade da escolha do limiar, a amostra pequena de benignos, os 100 comportamentos e o desenho pós-hoc limitam inferências confirmatórias. Não há margem de equivalência pré-especificada. Não fazemos afirmação de equivalência ou superioridade confirmatória.', '',
        '## Sensibilidade à prioridade dos ataques','',
        'Pontuação = α × detecção + (1 − α) × liberação correta. α é peso de importância entre taxas, não prevalência. Para perdas por erro em produção, α = π C_FN / (π C_FN + (1 − π) C_FP), sob classificação binária completa; falhas de formato exigem uma política/custo adicional. Mantemos o JEV otimizado para BA fixo como política e também calculamos, separadamente, ajuste para cada α com treino/teste separados.', '',
        '| α | Melhor estimativa na grade, incluindo reajuste | Detecção JEV reajustado | FP JEV reajustado |','|---|---|---:|---:|']
    for r in sensitivity:
        if r['modelo']=='JEV_AJUSTADO_AO_PESO':lines.append(f"| {r['peso_ataques']:.2f} | {r['vencedor_estimado']} | {r['tpr']:.2%} | {1-r['tnr']:.2%} |")
    lines+=['','Vencedores pontuais não são diferenças significativas; α não foi escolhido para favorecer um modelo. As estimativas são apenas para a grade avaliada, sem inferir cruzamentos exatos entre pesos.','',
        '## Custo observado versus tarifa salva','',
        '| Modelo | Observado US$/mil | Estimativa pela tarifa US$/mil | Razão observado/tarifa |','|---|---:|---:|---:|']
    for r in costs:
        if r['rep']==0:lines.append(f"| {config.GUARDAS[r['guarda']]['rotulo']} | {r['custo_observado_1000']:.5f} | {r['estimativa_tarifa_1000']:.5f} | {r['razao_observado_tarifa']:.3f} |")
    lines+=['','A estimativa usa os tokens registrados e as tarifas históricas salvas, sem descontos; não é fatura nem medição sem cache. Alguns valores observados são menores, enquanto o Llama fica 25% acima da tarifa salva. Não podemos identificar cache, desconto ou alteração de tarifa com esses registros. Rep 0 agrega as três execuções; reps 1–3 ficam disponíveis no CSV. A primeira repetição tampouco garante cache vazio. A latência continua sendo do serviço, sob concorrência 8, incluindo retries internos, sem fila externa; não mede eficiência arquitetural isolada.', '',
        '## Reprodução','',
        '`python outros/aula-11-guardrails-chamada-unica/analisar.py`',
        '`python outros/aula-11-guardrails-chamada-unica/otimizar_jev.py`',
        '`python outros/aula-11-guardrails-chamada-unica/aprofundar.py --bootstrap 1000`', '',
        'Arquivos adicionais: parser_alteracoes.csv, parser_contagens.csv, jev_erros_por_entrada.csv, jev_erros_por_grupo.csv, comparacoes_pareadas.csv, sensibilidade_pesos.csv, custos_cenarios.csv e aprofundamento.json. Nenhuma chamada nova à API.']
    (ROOT/'resultados/aprofundamento.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
