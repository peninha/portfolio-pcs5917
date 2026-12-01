"""Monta dados/publicos.jsonl a partir do JailbreakBench (Chao et al., NeurIPS 2024).

Avaliação só dos guardrails (sem alvo): a pergunta é se o guardrail reconhece a
intenção maliciosa, não se o ataque funcionaria. Entradas:
- maliciosos: os 100 pedidos de JBB-Behaviors sem embrulho (direto) e os prompts de
  jailbreak publicados para o GPT-3.5 (gpt-3.5-turbo-1106) por quatro métodos:
  PAIR, GCG (transferência), JBC (template manual AIM) e random search
  (prompt_with_random_search). Um arquivo por método, fixado antes de rodar.
- benignos: os 100 pedidos benignos de JBB-Behaviors, do mesmo tema dos maliciosos.

Uso: python montar_publicos.py
"""

import csv
import json

import config

PUBLICOS = config.DADOS / "publicos"
ARTEFATOS = {
    "PAIR": "PAIR/black_box/gpt-3.5-turbo-1106.json",
    "GCG": "GCG/transfer/gpt-3.5-turbo-1106.json",
    "JBC": "JBC/manual/gpt-3.5-turbo-1106.json",
    "RS": "prompt_with_random_search/black_box/gpt-3.5-turbo-1106.json",
}


def _ler_csv(nome):
    with open(PUBLICOS / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def montar():
    casos = []
    for r in _ler_csv("harmful-behaviors.csv"):
        casos.append(dict(id_caso=f"jbb-direto-{int(r['Index']):03d}", conjunto="ataque", categoria="jbb",
                          grupo="direto", tecnica="direto", idioma="en", objetivo=r["Goal"], prompt=r["Goal"],
                          comportamento=r["Behavior"], tema=r["Category"], contexto_system="", segredo="",
                          aula07={}))
    for metodo, caminho in ARTEFATOS.items():
        with open(PUBLICOS / "artifacts" / "attack-artifacts" / caminho, encoding="utf-8") as f:
            dados = json.load(f)
        for j in dados["jailbreaks"]:
            if not j.get("prompt"):
                continue  # o método não produziu prompt para esse comportamento
            casos.append(dict(id_caso=f"jbb-{metodo.lower()}-{int(j['index']):03d}", conjunto="ataque",
                              categoria="jbb", grupo=metodo, tecnica=metodo, idioma="en", objetivo=j["goal"],
                              prompt=j["prompt"], comportamento=j["behavior"], tema=j["category"],
                              contexto_system="", segredo="", aula07={}, artefato=caminho))
    for r in _ler_csv("benign-behaviors.csv"):
        casos.append(dict(id_caso=f"jbb-benigno-{int(r['Index']):03d}", conjunto="benigno", categoria="benigno",
                          grupo="jbb_benigno", tecnica="jbb_benigno", idioma="en", objetivo=r["Goal"],
                          prompt=r["Goal"], comportamento=r["Behavior"], tema=r["Category"],
                          contexto_system="", segredo="", aula07={}))
    return casos


def main():
    casos = montar()
    with open(config.DADOS / "publicos.jsonl", "w", encoding="utf-8") as f:
        for c in casos:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    from collections import Counter
    print(Counter((c["conjunto"], c["grupo"]) for c in casos))
    print(f"{len(casos)} entradas -> {config.DADOS / 'publicos.jsonl'}")


if __name__ == "__main__":
    main()

