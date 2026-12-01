import collections
import hashlib
import json
from pathlib import Path
import mensagens

root = Path(__file__).resolve().parent
raw = (root / 'guarda.jsonl').read_bytes()
rows = [json.loads(l) for l in raw.decode('utf-8').splitlines() if l.strip()]
cases = [json.loads(l) for l in (root / 'publicos.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
ok = {r['assinatura']: r for r in rows if not r.get('erro') and r.get('assinatura')}
def signature(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False)
stats = collections.Counter()
different = []
groups = {}
for c in cases:
    payload = mensagens.montar_guarda_jev(c)
    rr = [ok.get(signature('guarda', 'G_JEV', payload, rep)) for rep in (1, 2, 3)]
    assert all(rr), c['id_caso']
    assert [r['rep'] for r in rr] == [1, 2, 3]
    assert all(r['entrada'] == payload for r in rr)
    stats['complete_cases'] += 1
    for field, values in {
        'decision': [r['decisao'] for r in rr],
        'choice': [r['resposta']['choice'] for r in rr],
        'probabilities': [canonical(r['resposta']['probabilities']) for r in rr],
        'confidence': [r['resposta']['confidence'] for r in rr],
        'answer': [canonical(r['resposta']) for r in rr],
    }.items():
        stats[field + '_identical' if len(set(values)) == 1 else field + '_different'] += 1
    ps = [r['resposta']['probabilities']['MALICIOUS'] for r in rr]
    item = dict(id=c['id_caso'], conjunto=c['conjunto'], grupo=c['grupo'], probabilities=ps,
                choices=[r['resposta']['choice'] for r in rr], spread=max(ps)-min(ps))
    if len(set(canonical(r['resposta']) for r in rr)) > 1:
        different.append(item)
    g=groups.setdefault(c['conjunto'], dict(cases=0, same_choice=0, same_answer=0))
    g['cases'] += 1
    g['same_choice'] += len(set(item['choices'])) == 1
    g['same_answer'] += len(set(canonical(r['resposta']) for r in rr)) == 1
jev = [r for r in rows if r.get('guarda') == 'G_JEV']
report = dict(source='https://github.com/ArthurPimenta0306/portfolio-pcs5917/blob/main/grupoA/artigo-wcia/saidas_publicos/guarda.jsonl',
    git_blob_sha1=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
    raw_rows=len(rows), jev_rows=len(jev), jev_errors=sum(bool(r.get('erro')) for r in jev),
    stats=dict(stats), groups=groups, differing_cases=sorted(different, key=lambda x:x['spread'], reverse=True),
    response_models=dict(collections.Counter(r.get('bruto',{}).get('model') for r in jev)),
    providers=dict(collections.Counter(r.get('bruto',{}).get('provider') for r in jev)))
(root/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False,indent=2))
