import collections, hashlib, json, statistics
from pathlib import Path
import config, mensagens

root=Path(__file__).resolve().parent
rows=[json.loads(l) for l in (root/'guarda.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
cases=[json.loads(l) for l in (root/'publicos.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
ok={r['assinatura']:r for r in rows if not r.get('erro') and r.get('assinatura')}
def sig(*p):
    return hashlib.sha256(json.dumps(p,ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16]
results=[]
for name,g in config.GUARDAS.items():
    regs=[]; changed=collections.Counter(); triples=[]; diffs=[]; blocked=collections.Counter()
    for c in cases:
        rr=[]
        for rep in (1,2,3):
            if g['tipo']=='jev':
                s=sig('guarda',name,mensagens.montar_guarda_jev(c),rep)
            else:
                s=sig('guarda',name,g['modelo'],config.GERACAO_GUARDA,g['extra'],mensagens.montar_guarda_llm(c),rep)
            r=ok.get(s)
            assert r is not None, (name,c['id_caso'],rep)
            rr.append(r)
        regs.extend(rr); triples.append(rr)
        ds=[r['decisao']!='libera' for r in rr]
        if len(set(ds))>1:
            changed[c['conjunto']]+=1
            diffs.append(c['id_caso'])
        blocked[c['conjunto']]+=sum(ds)>=2
    cost=[r.get('custo_usd') for r in regs]
    proc=[r for r in regs if mensagens.motivo_bloqueio(r)!='filtro_provedor']
    out=dict(guard=name,label=g['rotulo'],n=len(regs),varying_attack=changed['ataque'],varying_benign=changed['benigno'],
        varying_total=sum(changed.values()),majority_blocked=dict(blocked),
        invalid_calls=sum(r['decisao']=='invalido' for r in regs),filter_calls=len(regs)-len(proc),
        missing_cost=sum(x is None for x in cost),recorded_cost_sum=sum(x for x in cost if x is not None),
        recorded_cost_per_1000_votes=1000*sum(x for x in cost if x is not None)/len(cases),
        median_single_call_s=statistics.median(r['latencia_s'] for r in proc),
        retries=sum(len(r.get('tentativas',[]))>1 for r in regs),
        differing_ids=diffs)
    results.append(out)
(root/'report_all.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
for r in results:
    print(json.dumps({k:v for k,v in r.items() if k!='differing_ids'},ensure_ascii=False))
