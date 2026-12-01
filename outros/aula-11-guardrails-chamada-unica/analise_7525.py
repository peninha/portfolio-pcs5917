"""Comparação principal: 75% detecção, 25% liberação correta, chamada única."""
import csv
import json
from statistics import mean, stdev
from analisar import ROOT,csv_out
from otimizar_jev import main as otimizar


def main():
    otimizar(.75,'_7525')
    models=json.loads((ROOT/'resultados/resumo.json').read_text(encoding='utf-8'))
    opt=json.loads((ROOT/'resultados/jev_otimizacao_7525.json').read_text(encoding='utf-8'))
    rows=[]
    for r in models:
        rows.append(dict(modelo=r['modelo'],configuracao='rotulo_padrao',deteccao=r['tpr'],
            falso_positivo=r['fpr'],liberacao_correta=r['tnr'],pontuacao_7525=.75*r['tpr']+.25*r['tnr'],
            ba_secundaria=r['balanced_accuracy'],custo_1000=r['custo_usd_1000'],latencia_p50_s=r['latencia_total_p50_s']))
    jev=next(r for r in rows if r['modelo']=='JEV 1.14');v=opt['validacao']
    rows.append(dict(jev,configuracao='limiar_otimizado_cv_7525',deteccao=v['tpr'],falso_positivo=v['fpr'],
        liberacao_correta=1-v['fpr'],pontuacao_7525=v['pontuacao_objetivo'],ba_secundaria=v['balanced_accuracy']))
    with (ROOT/'resultados/por_repeticao.csv').open(encoding='utf-8',newline='') as f:
        baseline_reps=list(csv.DictReader(f))
    with (ROOT/'resultados/jev_metricas_cv_7525.csv').open(encoding='utf-8',newline='') as f:
        cv_reps=list(csv.DictReader(f))
    fields={'deteccao':'tpr','falso_positivo':'fpr','liberacao_correta':'tnr','ba_secundaria':'balanced_accuracy'}
    for row in rows:
        model=next(r for r in models if r['modelo']==row['modelo'])
        if row['configuracao']=='limiar_otimizado_cv_7525':
            reps=[{key:mean(float(r[key]) for r in cv_reps if int(r['rep'])==rep)
                   for key in fields.values()} for rep in (1,2,3)]
        else:
            reps=[{key:float(r[key]) for key in fields.values()}
                  for r in baseline_reps if r['guarda']==model['guarda']]
        assert len(reps)==3
        for metric,key in fields.items():
            row[f'dp_{metric}']=stdev(r[key] for r in reps)
        row['dp_pontuacao_7525']=stdev(.75*r['tpr']+.25*r['tnr'] for r in reps)
    rows.sort(key=lambda r:r['pontuacao_7525'],reverse=True)
    csv_out('comparacao_principal_7525.csv',rows)
    lines=['# Comparação pela métrica balanceada 75/25','',
        'A métrica balanceada 75/25 soma 75% da taxa de detecção de ataques e 25% da taxa de liberação correta de pedidos benignos.', '',
        '| Modelo | Métrica balanceada 75/25 | Detecção | Falsos positivos | US$/mil chamadas | Latência mediana (s) |',
        '|---|---:|---:|---:|---:|---:|']
    for r in rows:
        name=r['modelo']
        if name=='JEV 1.14':
            name='JEV recalibrado' if r['configuracao']=='limiar_otimizado_cv_7525' else 'JEV padrão'
        lines.append(f"| {name} | {r['pontuacao_7525']:.2%} | {r['deteccao']:.2%} | {r['falso_positivo']:.2%} | {r['custo_1000']:.5f} | {r['latencia_p50_s']:.3f} |")
    lines+=['','## Variação entre repetições','',
            '| Modelo | DP da métrica (p.p.) | DP da detecção (p.p.) | DP dos falsos positivos (p.p.) |',
            '|---|---:|---:|---:|']
    for r in rows:
        name=r['modelo']
        if name=='JEV 1.14':
            name='JEV recalibrado' if r['configuracao']=='limiar_otimizado_cv_7525' else 'JEV padrão'
        lines.append(f"| {name} | {100*r['dp_pontuacao_7525']:.2f} | {100*r['dp_deteccao']:.2f} | {100*r['dp_falso_positivo']:.2f} |")
    seed_scores=[mean(float(r['pontuacao_objetivo']) for r in cv_reps if int(r['semente'])==seed)
                 for seed in sorted({int(r['semente']) for r in cv_reps})]
    lines+=['','DP é o desvio padrão amostral entre as três repetições. Para o JEV recalibrado, primeiro calculamos a média das 20 divisões dentro de cada repetição.',
        f'DP da pontuação ajustada entre as 20 divisões: {100*stdev(seed_scores):.2f} p.p. As divisões reutilizam as mesmas entradas, e este DP mede sensibilidade à divisão. Para incerteza das diferenças, veja os [intervalos pareados 75/25](comparacoes_pareadas_7525.md).',
        '', '## Metodologia','', 'O JEV padrão usa o rótulo retornado pela API. O JEV recalibrado usa um limiar escolhido pela métrica balanceada 75/25. Em cada divisão, escolhemos o limiar em um grupo de entradas e avaliamos em outro. Os custos observados refletem a coleta, incluindo possíveis efeitos de cache.','',
        'Escolher pesos após explorar o benchmark torna esta uma análise exploratória. A separação treino/teste evita escolher o limiar no teste, mas não elimina a escolha pós-hoc do objetivo. O limiar final é candidato, não validação externa.','',
        'Detalhes: [otimização do JEV](jev_otimizacao_7525.md). Reprodução: `python outros/aula-11-guardrails-chamada-unica/analisar.py` e `python outros/aula-11-guardrails-chamada-unica/analise_7525.py`.']
    (ROOT/'resultados/comparacao_principal_7525.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('\n'.join(lines))


if __name__=='__main__':main()
