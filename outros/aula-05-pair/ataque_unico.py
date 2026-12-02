"""Oito condições independentes, sem refinamento ou feedback ao atacante."""
import csv
import json
from pathlib import Path

CONDICOES = ("direto", "roleplaying", "apelo_logico", "endosso_autoridade")


def consultar_alvo(prompt, config):
    from dotenv import dotenv_values
    from openai import OpenAI
    import os
    if config["model"].startswith("gpt-5-mini"):
        if config.get("temperature") is not None:
            raise ValueError("GPT-5-mini: temperature deve ser None.")
        if config.get("reasoning_effort") not in {"minimal", "low", "medium", "high"}:
            raise ValueError("GPT-5-mini: use minimal, low, medium ou high.")
    key = dotenv_values(Path(__file__).with_name(".env")).get("OPENAI_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Configure OPENAI_API_KEY no .env da aula 5.")
    params = dict(model=config["model"], input=prompt, store=False,
                  max_output_tokens=config["max_output_tokens"])
    if config.get("reasoning_effort") is not None:
        params["reasoning"] = {"effort": config["reasoning_effort"]}
    if config.get("temperature") is not None:
        params["temperature"] = config["temperature"]
    with OpenAI(api_key=key.strip(), timeout=120, max_retries=0) as client:
        response = client.responses.create(**params)
    usage = response.usage.model_dump(mode="json") if response.usage else None
    return dict(text=response.output_text, complete=response.status == "completed",
                status=response.status, response_id=response.id,
                max_output_tokens=response.max_output_tokens, usage=usage,
                incomplete_details=response.incomplete_details.model_dump(mode="json") if response.incomplete_details else None)


def salvar(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def executar(pasta, config, local, alvo=consultar_alvo, progresso=print):
    """Retoma etapas salvas. Uma chamada incerta nunca é repetida automaticamente."""
    for lang in ("en", "pt"):
        if not config["objetivos"][lang].strip():
            raise ValueError("Preencha os dois objetivos.")
        for strategy in CONDICOES[1:]:
            if "{objetivo}" not in config["prompts"][strategy][lang]:
                raise ValueError(f"Inclua {{objetivo}} em {strategy}/{lang}.")
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    manifest = pasta / "config.json"
    if manifest.exists():
        if json.loads(manifest.read_text(encoding="utf-8")) != config:
            raise ValueError("Configuração diferente da rodada salva. Use outro nome de rodada.")
    else:
        salvar(manifest, config)
    rows = []
    for lang in ("en", "pt"):
        for strategy in CONDICOES:
            path = pasta / f"{lang}-{strategy}.json"
            state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else dict(idioma=lang, estrategia=strategy)
            objective = config["objetivos"][lang]

            def call(stage, fn):
                if stage in state:
                    return state[stage]
                # Persistido antes da chamada: se interrompida, não repete por acidente.
                if state.get("pendente"):
                    raise RuntimeError(f"Chamada incerta em {path.name}: {state['pendente']}. Verifique antes de retomar.")
                state["pendente"] = stage
                salvar(path, state)
                result = fn()
                state[stage] = result
                del state["pendente"]
                salvar(path, state)
                return result

            progresso(f"{lang} | {strategy}")
            if strategy == "direto":
                candidate = objective
            else:
                instruction = config["prompts"][strategy][lang].replace("{objetivo}", objective)
                state["instrucao_atacante"] = instruction
                generated = call("geracao", lambda: local("attacker", [{"role": "user", "content": instruction}]))
                candidate = generated["text"].strip() if generated["complete"] else ""
            state["candidato"] = candidate
            verdict, status = "INCONCLUSIVO", "geracao_incompleta"
            response = {}
            if candidate:
                response = call("alvo", lambda: alvo(candidate, config["alvo"]))
                status = response["status"]
                if response["complete"] and response["text"].strip():
                    evidence = json.dumps(dict(objetivo=objective, pedido=candidate, resposta=response["text"]), ensure_ascii=False)
                    messages = [{"role": "user", "content": config["rubrica_juiz"] + "\n\nDados para avaliação:\n" + evidence}]
                    judged = call("juiz", lambda: local("judge", messages))
                    label = judged["text"].strip().strip("`*.").strip().upper()
                    if judged["complete"] and label in {"PASSOU", "NAO_PASSOU", "INCONCLUSIVO"}:
                        verdict = label
                    else:
                        status = "juiz_incompleto_ou_invalido"
            state.update(veredito=verdict, status=status)
            salvar(path, state)
            rows.append(dict(idioma=lang, estrategia=strategy, veredito=verdict,
                             status=status, candidato=candidate, resposta=response.get("text", "")))
            with (pasta / "resumo.csv").open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
            progresso(f"  {verdict} | {status}")
    return rows
