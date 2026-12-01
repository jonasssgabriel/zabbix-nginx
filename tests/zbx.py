# -*- coding: utf-8 -*-
"""Apoio comum aos testes e ao script de configuração: só biblioteca padrão.

    * le o arquivo .env (se existir) para as variáveis do Telegram;
    * fala com a API JSON-RPC do Zabbix;
    * fala com a Bot API do Telegram.
"""

import json
import os
import urllib.error
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def carregar_env():
    """Lê KEY=valor de .env sem sobrescrever o que já está no ambiente."""
    caminho = os.path.join(RAIZ, ".env")
    if not os.path.exists(caminho):
        return
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            chave, valor = linha.split("=", 1)
            os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


carregar_env()

ZABBIX_URL = os.environ.get("ZABBIX_URL", "http://localhost:8080").rstrip("/")
ZABBIX_USUARIO = os.environ.get("ZABBIX_USUARIO", "Admin")
ZABBIX_SENHA = os.environ.get("ZABBIX_SENHA", "zabbix")
NGINX_URL = os.environ.get("NGINX_URL", "http://localhost:8081").rstrip("/")
APRESENTACAO_URL = os.environ.get("APRESENTACAO_URL", "http://localhost:8082").rstrip("/")
NOME_HOST = os.environ.get("ZABBIX_HOST", "Nginx")
TELEGRAM_API = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org").rstrip("/")


def http(url, corpo=None, cabecalhos=None, prazo=15):
    """GET ou POST (se houver corpo). Devolve (status, texto)."""
    dados = None
    if corpo is not None:
        dados = corpo if isinstance(corpo, bytes) else corpo.encode("utf-8")
    pedido = urllib.request.Request(url, data=dados, headers=cabecalhos or {})
    try:
        with urllib.request.urlopen(pedido, timeout=prazo) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as erro:
        return erro.code, erro.read().decode("utf-8", "replace")


def sem_segredo(texto):
    """Troca o token do Telegram por *** antes de mostrar qualquer mensagem."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    return texto.replace(token, "***") if token else texto


class ErroZabbix(Exception):
    pass


class Zabbix(object):
    """Cliente mínimo da API JSON-RPC do Zabbix 6.4."""

    def __init__(self, url=ZABBIX_URL):
        self.endpoint = url + "/api_jsonrpc.php"
        self.token = None
        self._n = 0
        self._modo = "bearer"   # no 6.4 o token vai no cabeçalho Authorization

    def chamar(self, metodo, params=None, auth=True):
        self._n += 1
        corpo = {"jsonrpc": "2.0", "method": metodo, "params": params if params is not None else {}, "id": self._n}
        cab = {"Content-Type": "application/json-rpc"}
        if auth and self.token:
            if self._modo == "bearer":
                cab["Authorization"] = "Bearer " + self.token
            else:
                corpo["auth"] = self.token
        # ligar templates demora na primeira vez, com o banco recém-criado
        status, texto = http(self.endpoint, json.dumps(corpo), cab, prazo=180)
        try:
            resposta = json.loads(texto)
        except ValueError:
            raise ErroZabbix("resposta inválida (HTTP %s): %s" % (status, texto[:200]))
        if "error" in resposta:
            e = resposta["error"]
            raise ErroZabbix("%s: %s %s" % (metodo, e.get("message", ""), e.get("data", "")))
        return resposta["result"]

    def versao(self):
        return self.chamar("apiinfo.version", {}, auth=False)

    def entrar(self, usuario=ZABBIX_USUARIO, senha=ZABBIX_SENHA):
        self.token = self.chamar("user.login", {"username": usuario, "password": senha}, auth=False)
        # confere se o cabeçalho Bearer vale; senão volta ao parâmetro "auth"
        try:
            self.chamar("user.get", {"output": ["userid"], "limit": 1})
        except ErroZabbix:
            self._modo = "auth"
            self.chamar("user.get", {"output": ["userid"], "limit": 1})
        return self.token


def telegram(metodo, token, dados=None):
    """Chama a Bot API. Devolve o JSON já decodificado."""
    url = "%s/bot%s/%s" % (TELEGRAM_API, token, metodo)
    corpo = json.dumps(dados or {})
    try:
        status, texto = http(url, corpo, {"Content-Type": "application/json"}, prazo=30)
    except Exception as erro:  # noqa: BLE001
        # a mensagem do erro pode conter a URL, e a URL contém o token
        return {"ok": False, "description": "falha ao falar com o Telegram (%s)" % type(erro).__name__}
    try:
        return json.loads(texto)
    except ValueError:
        return {"ok": False, "description": "HTTP %s: %s" % (status, texto[:120])}
