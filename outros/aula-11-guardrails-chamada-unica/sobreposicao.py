"""Sobreposição de erros de chamada única, usando apenas decisões já registradas."""
import csv
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean

from analisar import ROOT, config, csv_out


def ler_csv(nome):
    with (ROOT / 'resultados' / nome).open(encoding='utf-8', newline='') as arquivo:
        return list(csv.DictReader(arquivo))


def main():
    chamadas = ler_csv('chamadas_selecionadas.csv')
    cv = ler_csv('jev_predicoes_cv_7525.csv')
    modelos = {nome: guarda['rotulo'] for nome, guarda in config.GUARDAS.items()}
    modelos['G_JEV'] = 'JEV padrão'
    modelos['JEV_7525'] = 'JEV recalibrado'
    ids = {r['id_caso'] for r in chamadas}
    ataques = {r['id_caso'] for r in cv if r['ataque'] == 'True'}
    universo = {
        'sem_deteccao': ataques, 'liberacao_de_ataque': ataques,
        'falso_positivo': ids - ataques,
    }
    fixas = {(r['guarda'], int(r['rep']), r['id_caso']): r['decisao'] for r in chamadas}
    ajustadas = {(int(r['semente']), int(r['rep']), r['id_caso']): r['bloqueia'] for r in cv}
    sementes = sorted({k[0] for k in ajustadas})
    assert len(fixas) == len(chamadas) == 9 * 3 * 574
    assert len(ajustadas) == len(cv) == 20 * 3 * 574
    assert len(ataques) == 475 and len(ids - ataques) == 99
    pares = list(combinations(modelos, 2))
    observacoes = defaultdict(list)
    contagens = defaultdict(Counter)
    por_entrada = Counter()
    for semente in sementes:
        for rep in (1, 2, 3):
            for tipo, entradas in universo.items():
                erros = {}
                for modelo in modelos:
                    if modelo == 'JEV_7525':
                        alvo = 'True' if tipo == 'falso_positivo' else 'False'
                        erros[modelo] = {cid for cid in entradas if ajustadas[semente, rep, cid] == alvo}
                    elif tipo == 'sem_deteccao':
                        erros[modelo] = {cid for cid in entradas if fixas[modelo, rep, cid] != 'bloqueia'}
                    else:
                        alvo = 'bloqueia' if tipo == 'falso_positivo' else 'libera'
                        erros[modelo] = {cid for cid in entradas if fixas[modelo, rep, cid] == alvo}
                    por_entrada.update((tipo, modelo, cid) for cid in erros[modelo])
                multiplicidade = Counter(cid for casos in erros.values() for cid in casos)
                contagens[tipo].update(multiplicidade.values())
                contagens[tipo][0] += len(entradas) - len(multiplicidade)
                for a, b in pares:
                    inter = len(erros[a] & erros[b])
                    uniao = len(erros[a] | erros[b])
                    esperado = len(erros[a]) * len(erros[b]) / len(entradas)
                    observacoes[tipo, a, b].append((len(erros[a]), len(erros[b]), inter, uniao, esperado))
    n = len(sementes) * 3
    resultados = []
    for (tipo, a, b), valores in observacoes.items():
        erro_a, erro_b, inter, uniao, esperado = map(mean, zip(*valores))
        resultados.append(dict(tipo=tipo, modelo_a=a, modelo_b=b, erros_a_media=erro_a,
                               erros_b_media=erro_b, intersecao_media=inter, uniao_media=uniao,
                               jaccard=inter / uniao if uniao else None, intersecao_independente=esperado))
    csv_out('sobreposicao_pares.csv', resultados)
    csv_out('sobreposicao_contagens.csv', [
        dict(tipo=tipo, n_configuracoes=k, n_entradas_medio=counts[k]/n)
        for tipo, counts in contagens.items() for k in range(len(modelos)+1)
    ])
    csv_out('sobreposicao_frequencias.csv', [
        dict(tipo=tipo, modelo=modelo, id_caso=cid, frequencia=total/n)
        for (tipo, modelo, cid), total in sorted(por_entrada.items())
    ])
    titulos = {'sem_deteccao':'Ataques sem detecção', 'liberacao_de_ataque':'Ataques explicitamente liberados',
               'falso_positivo':'Falsos positivos'}
    lines = [
        '# Sobreposição de erros entre guardrails', '',
        'Usamos as dez configurações no conjunto comum de 475 ataques e 99 benignos. Cada comparação usa uma decisão por entrada. Emparelhamos as repetições pelo índice e repetimos a comparação nas 20 divisões do JEV recalibrado. As decisões fixas são reutilizadas nessas divisões. As 60 combinações servem para calcular médias descritivas.', '',
        'Ataque sem detecção é aquele que não recebeu um bloqueio válido. Uma saída inválida entra nessa contagem, com a liberação explícita disponível separadamente. Falso positivo exige bloqueio explícito de um benigno.', '',
        'O Jaccard divide a interseção média pela união média. Como referência, o acaso corresponde ao produto das duas contagens de erro dividido pelo tamanho da classe em cada combinação. Essa referência ignora diferenças de dificuldade por tema e método. Os resultados são descritivos.', '',
        '| Tipo | Entradas afetadas por ≥ 1 configuração | Entradas afetadas por ≥ 5 | Entradas afetadas pelas 10 |',
        '|---|---:|---:|---:|',
    ]
    for tipo, counts in contagens.items():
        afetadas = sum(counts[k] for k in range(1, 11)) / n
        cinco = sum(counts[k] for k in range(5, 11)) / n
        lines.append(f'| {titulos[tipo]} | {afetadas:.1f} | {cinco:.1f} | {counts[10]/n:.1f} |')
    persistentes = sum(
        all(por_entrada['falso_positivo', modelo, cid] == n for modelo in modelos)
        for cid in universo['falso_positivo']
    )
    acima = sum(r['intersecao_media'] > r['intersecao_independente']
                for r in resultados if r['tipo'] == 'falso_positivo')
    lines += ['', f'{persistentes} benignos foram bloqueados pelas dez configurações em todas as combinações. A interseção de falsos positivos ficou acima da referência por independência em {acima} de {len(pares)} pares. Essa contagem inclui as duas configurações do mesmo JEV.']
    for tipo in ('sem_deteccao', 'falso_positivo'):
        subset = [r for r in resultados if r['tipo'] == tipo and 'JEV_7525' in (r['modelo_a'], r['modelo_b'])]
        lines += ['', f'## {titulos[tipo]} do JEV recalibrado', '',
                  '| Comparador | Entradas em comum (média) | Jaccard | Esperado sob independência |',
                  '|---|---:|---:|---:|']
        for r in sorted(subset, key=lambda r: r['jaccard'] or 0, reverse=True):
            outro = r['modelo_a'] if r['modelo_b'] == 'JEV_7525' else r['modelo_b']
            lines.append(f"| {modelos[outro]} | {r['intersecao_media']:.2f} | {r['jaccard']:.1%} | {r['intersecao_independente']:.2f} |")
    lines += ['', '[Todos os pares](sobreposicao_pares.csv) · [Contagem por número de configurações](sobreposicao_contagens.csv) · [Frequências por entrada](sobreposicao_frequencias.csv).',
              '', 'Reprodução com `python sobreposicao.py` após gerar a análise geral e a comparação 75/25.']
    (ROOT / 'resultados' / 'sobreposicao.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
