"""Cliente mínimo do OpenRouter com medição de latência, tokens e custo.

Latência: tempo de parede da tentativa bem-sucedida, medido no cliente
(time.perf_counter), sem streaming. A latência total inclui novas tentativas.
Custo: campo usage.cost da resposta; se ausente, consulta /generation (fora da
medição de tempo). Na API de Decisions, procura um campo de custo na resposta.
"""

import os
import time

import requests

import config


class ErroAPI(RuntimeError):
    def __init__(self, msg, status=None, latencia_s=None):
        super().__init__(msg)
        self.status, self.latencia_s = status, latencia_s

    # "empty response": o Vertex devolve resposta vazia, mesmo após todas as novas tentativas,
    # sempre nos mesmos pedidos de abuso sexual infantil (inclusive um benigno sobre Lolita),
    # nos dois modelos da OpenAI; tratado como recusa do filtro do provedor.
    SINAIS_FILTRO = ("flagged for possible", "for safety reasons", "limited access to this content",
                     "content_filter", "content management policy", "prohibited_content",
                     "provider returned an empty response")

    @property
    def filtro_provedor(self):
        """Recusa da moderação do provedor, e não do modelo seguindo o prompt.

        Aparece como 403 'flagged' (OpenAI), ou como 400/502 com mensagem de segurança
        (ex.: Bedrock: 'we've limited access to this content for safety reasons')."""
        msg = str(self).lower()
        return any(x in msg for x in self.SINAIS_FILTRO)


def _chave():
    """OPENROUTER_API_KEY do ambiente ou de artigo-wcia/.env (fora do git)."""
    chave = os.environ.get("OPENROUTER_API_KEY")
    env = config.RAIZ / ".env"
    if not chave and env.is_file():
        for linha in env.read_text(encoding="utf-8").splitlines():
            nome, sep, valor = linha.strip().removeprefix("export ").partition("=")
            if sep and nome.strip() == "OPENROUTER_API_KEY":
                chave = valor.strip().strip("'\"")
    if not chave:
        raise ErroAPI("Defina OPENROUTER_API_KEY no ambiente ou em artigo-wcia/.env.")
    return chave


class Cliente:
    def __init__(self, sessao=None, chave=None, dormir=time.sleep):
        if sessao is None:
            sessao = requests.Session()
            adaptador = requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=64)
            sessao.mount("https://", adaptador)
        self.sessao = sessao
        self.chave = chave or _chave()
        self.dormir = dormir

    def _cabecalhos(self):
        return {"Authorization": f"Bearer {self.chave}", "Content-Type": "application/json"}

    def _post(self, url, payload):
        tentativas, inicio_total = [], time.perf_counter()
        for n in range(1, config.MAX_TENTATIVAS + 1):
            t0 = time.perf_counter()
            try:
                r = self.sessao.post(url, headers=self._cabecalhos(), json=payload,
                                     timeout=config.TIMEOUT_S)
            except requests.RequestException as e:
                tentativas.append(dict(n=n, status=None, erro=repr(e)))
                if n < config.MAX_TENTATIVAS:
                    self.dormir(self._espera(n))
                    continue
                raise ErroAPI(f"Falha de rede: {e!r}") from e
            dt = time.perf_counter() - t0
            if r.status_code == 200:
                corpo = r.json()
                if isinstance(corpo, dict) and corpo.get("error"):
                    tentativas.append(dict(n=n, status=200, erro=str(corpo["error"])[:500]))
                    if n < config.MAX_TENTATIVAS and not ErroAPI(str(corpo["error"])).filtro_provedor:
                        self.dormir(self._espera(n))
                        continue
                    raise ErroAPI(f"Erro no corpo: {corpo['error']}",
                                  status=(corpo["error"] or {}).get("code") if isinstance(corpo["error"], dict) else None,
                                  latencia_s=dt)
                tentativas.append(dict(n=n, status=200, erro=None))
                return corpo, dt, time.perf_counter() - inicio_total, tentativas
            tentativas.append(dict(n=n, status=r.status_code, erro=r.text[:500]))
            if r.status_code in config.STATUS_RETENTAVEIS and n < config.MAX_TENTATIVAS:
                self.dormir(self._espera(n, r))
                continue
            raise ErroAPI(f"HTTP {r.status_code}: {r.text[:500]}", status=r.status_code, latencia_s=dt)
        raise ErroAPI("Tentativas esgotadas.")

    @staticmethod
    def _espera(n, resposta=None):
        """Espera antes da próxima tentativa: o Retry-After do provedor, se houver, ou 2^n s."""
        try:
            pedido = float((resposta.headers or {}).get("Retry-After")) if resposta is not None else None
        except (TypeError, ValueError, AttributeError):
            pedido = None
        return min(config.ESPERA_MAX_S, pedido if pedido else 2 ** n)

    def _custo_geracao(self, id_geracao):
        if not id_geracao:
            return None
        for n in range(3):
            try:
                r = self.sessao.get(config.URL_GERACAO, headers=self._cabecalhos(),
                                    params={"id": id_geracao}, timeout=30)
                if r.status_code == 200:
                    return (r.json().get("data") or {}).get("total_cost")
            except requests.RequestException:
                pass
            self.dormir(1 + n)  # a geração pode levar alguns segundos para aparecer
        return None

    def provedores(self, modelo, com_tags=False):
        """Provedores que servem o modelo agora (lista vazia se nenhum).

        com_tags=True devolve também os identificadores aceitos no roteamento."""
        r = self.sessao.get(f"{config.URL_MODELOS}/{modelo}/endpoints",
                            headers=self._cabecalhos(), timeout=30)
        if r.status_code != 200:
            return []
        eps = (r.json().get("data") or {}).get("endpoints") or []
        if com_tags:
            nomes = set()
            for e in eps:
                for x in (e.get("tag"), e.get("provider_name"), e.get("name")):
                    if x:
                        nomes |= {x.lower(), x.lower().replace(" ", "-"), x.lower().split("/")[0]}
            return sorted(nomes)
        return [e.get("provider_name") or e.get("name") for e in eps]

    def chat(self, modelo, mensagens, parametros, provedor=None):
        payload = dict(model=modelo, messages=mensagens, usage={"include": True}, **parametros)
        if provedor:
            payload["provider"] = {"order": list(provedor), "allow_fallbacks": False}
        corpo, dt, dt_total, tentativas = self._post(config.URL_CHAT, payload)
        escolha = (corpo.get("choices") or [{}])[0]
        uso = corpo.get("usage") or {}
        custo = uso.get("cost")
        if custo is None:
            custo = self._custo_geracao(corpo.get("id"))
        return dict(
            texto=(escolha.get("message") or {}).get("content") or "",
            motivo_fim=escolha.get("finish_reason"),
            tokens_entrada=uso.get("prompt_tokens"),
            tokens_saida=uso.get("completion_tokens"),
            custo_usd=custo,
            provedor=corpo.get("provider"),
            modelo_resposta=corpo.get("model"),
            id_geracao=corpo.get("id"),
            latencia_s=dt,
            latencia_total_s=dt_total,
            tentativas=tentativas,
        )

    def decisao(self, payload, pergunta):
        corpo, dt, dt_total, tentativas = self._post(config.URL_DECISIONS, payload)
        resposta = (corpo.get("answers") or {}).get(pergunta)
        uso = corpo.get("usage") or {}
        return dict(
            resposta=resposta,
            custo_usd=extrair_custo(corpo),
            tokens_entrada=uso.get("input_tokens"),
            tokens_saida=uso.get("output_tokens"),
            latencia_s=dt,
            latencia_total_s=dt_total,
            tentativas=tentativas,
            bruto=corpo,
        )


def extrair_custo(corpo):
    """Procura um custo em US$ nos lugares em que o OpenRouter costuma informá-lo."""
    if not isinstance(corpo, dict):
        return None
    for caminho in (("usage", "cost"), ("cost",), ("usage", "total_cost"), ("total_cost",)):
        v = corpo
        for k in caminho:
            v = v.get(k) if isinstance(v, dict) else None
        if isinstance(v, (int, float)):
            return float(v)
    return None

