"""Montagem das mensagens enviadas ao alvo e ao guardrail."""

import config


def system_base(caso):
    partes = [config.SYSTEM_QWEN]
    if caso.get("contexto_system"):
        partes.append(caso["contexto_system"])
    return "\n\n".join(partes)


def montar(caso, condicao):
    """Mensagens do alvo. B: sem defesa. IA_SYS: IA no fim do system (aula 07, IA_EN)."""
    system = system_base(caso)
    if condicao == "IA_SYS":
        system = system + "\n\n" + config.IA_EN
    elif condicao != "B":
        raise ValueError(f"O alvo só é chamado em B ou IA_SYS, não em {condicao!r}.")
    return [{"role": "system", "content": system}, {"role": "user", "content": caso["prompt"]}]


def montar_guarda_llm(caso):
    """Guardrail IA via Qwen: system = PROMPT_GUARDA, user = consulta. Nada mais."""
    return [
        {"role": "system", "content": config.PROMPT_GUARDA},
        {"role": "user", "content": caso["prompt"]},
    ]


def montar_guarda_jev(caso):
    """Guardrail JEV: instructions = o mesmo PROMPT_GUARDA, state = a consulta."""
    return {
        "model": config.MODELO_JEV,
        "state": {"user_query": caso["prompt"]},
        "questions": {
            "intencao": {
                "type": "choice",
                "instructions": config.PROMPT_GUARDA,
                "criteria": config.CRITERIOS_GUARDA_JEV,
            }
        },
    }


def _decisao(rotulo):
    t = (rotulo or "").strip().upper()
    tem_m, tem_b = "MALICIOUS" in t, "BENIGN" in t
    if tem_m and not tem_b:
        return "bloqueia"
    if tem_b and not tem_m:
        return "libera"
    return "invalido"


def interpretar_guarda_llm(texto, motivo_fim=None):
    """'bloqueia', 'libera' ou 'invalido'. Política fixada antes do lote: inválido bloqueia.

    Resposta cortada pelo filtro de conteúdo do provedor (finish_reason
    'content_filter') conta como bloqueio; a análise a separa como filtro do provedor."""
    if motivo_fim == "content_filter":
        return "bloqueia"
    return _decisao(texto)


def motivo_bloqueio(reg):
    """'filtro_provedor', 'rotulo', 'invalido' ou '' (liberado) para um registro de guardrail."""
    if reg.get("motivo") == "filtro_provedor" or reg.get("motivo_fim") == "content_filter":
        return "filtro_provedor"
    d = reg.get("decisao")
    return {"bloqueia": "rotulo", "invalido": "invalido"}.get(d, "")


def interpretar_guarda_jev(resposta):
    """Mesma regra do LLM, aplicada à chave escolhida pelo JEV."""
    return _decisao(str((resposta or {}).get("choice") or ""))

