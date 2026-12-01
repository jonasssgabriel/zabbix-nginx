# -*- coding: utf-8 -*-
"""Plano de testes do trabalho Zabbix + Nginx (grupo Catatau e amigos).

Conferem a configuração (rápidos, não mudam nada):
    1  Portal responde          página inicial e de orientações com HTTP 200
    2  Zabbix e API no ar       versão e login
    3  Template do grupo        itens, triggers e gráficos            (Tarefa 1)
    4  Host separado            servidor Nginx com o template         (Tarefa 1)
    5  Coleta de disco          livre, usado e total                  (Tarefa 3)
    6  Coleta de CPU            utilização                            (Tarefa 4)
    7  Coleta de memória        total, livre e utilização             (Tarefa 5)
    8  Serviço e ping           Nginx em execução e icmpping = 1      (Tarefa 6)
    9  Ações                    reiniciar Nginx e Telegram            (Tarefas 2 e 6)
    10 Telegram: Bot API        mensagem de teste direto no bot
    11 Telegram: no Zabbix      mídia habilitada, token e chat        (Tarefa 2)

Cenários (--cenarios): provocam o problema e desfazem. Levam alguns minutos.
    12 Disco                    55% = Alta, 65% = Desastre, resolve   (Tarefa 3)
    13 CPU                      acima de 30% por 1 min, resolve       (Tarefa 4)
    14 Memória                  acima de 30% por 1 min, resolve       (Tarefa 5)
    15 Parada do Nginx          detecta, alerta, reinicia, resolve    (Tarefa 6)
    16 Erro 404                 identifica a causa e corrige          (problema do grupo)

Testes de Telegram saem como PULOU enquanto o .env não tiver token e chat.

Uso:
    python tests/run_tests.py
    python tests/run_tests.py --cenarios
    python tests/run_tests.py --so 15
"""

import argparse
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
import zbx  # noqa: E402
from catatau import *  # noqa: E402,F403
import demo  # noqa: E402

LARGURA = 78
PRIMEIRO_CENARIO = 12


class Pulou(Exception):
    pass


class Contexto(object):
    z = None
    host = None


ctx = Contexto()


def ate(prazo, funcao, passo=5):
    """Repete funcao() até devolver algo verdadeiro ou o prazo acabar."""
    fim = time.time() + prazo
    while True:
        resultado = funcao()
        if resultado or time.time() >= fim:
            return resultado
        time.sleep(passo)


def zabbix():
    if ctx.z is None:
        z = zbx.Zabbix()
        z.entrar()
        ctx.z = z
    return ctx.z


def host():
    if ctx.host is None:
        achados = zabbix().chamar("host.get", {
            "output": ["hostid", "name"], "filter": {"host": [zbx.NOME_HOST]},
            "selectParentTemplates": ["host", "name"], "selectInterfaces": ["dns", "type"]})
        assert achados, "host '%s' não existe: rode python scripts/setup_zabbix.py" % zbx.NOME_HOST
        ctx.host = achados[0]
    return ctx.host


def item(chave):
    achados = zabbix().chamar("item.get", {"output": ["lastvalue", "lastclock", "error"],
                                           "hostids": [host()["hostid"]], "filter": {"key_": chave}})
    assert achados, "item %s não existe no host" % chave
    return achados[0]


def valores_recentes(chaves):
    """Espera cada item ter um dado de menos de 2 minutos e devolve os valores."""
    def prontos():
        lidos = [item(c) for c in chaves]
        if all(i["lastclock"] != "0" and time.time() - int(i["lastclock"]) < 120 for i in lidos):
            return [i["lastvalue"] for i in lidos]
        return None
    valores = ate(120, prontos)
    assert valores, "sem dado recente: %s" % "; ".join(
        "%s %s" % (c, item(c)["error"]) for c in chaves)
    return valores


def gatilho(nome):
    t = zabbix().chamar("trigger.get", {"output": ["triggerid", "priority", "value"],
                                        "hostids": [host()["hostid"]], "filter": {"description": [nome]}})
    assert t, "trigger '%s' não existe no host" % nome
    return t[0]


def esperar_problema(nome, desde, prazo=240):
    """Espera o Zabbix abrir um problema da trigger a partir do instante 'desde'."""
    tid = gatilho(nome)["triggerid"]
    eventos = ate(prazo, lambda: zabbix().chamar("event.get", {
        "output": ["eventid", "r_eventid"], "source": 0, "object": 0, "objectids": [tid],
        "time_from": desde, "value": 1}))
    assert eventos, "o problema '%s' não abriu em %d s" % (nome, prazo)
    return eventos[-1]["eventid"]


def esperar_resolver(evento, prazo=240):
    def resolvido():
        e = zabbix().chamar("event.get", {"output": ["r_eventid"], "eventids": [evento]})
        return e and e[0]["r_eventid"] != "0"
    assert ate(prazo, resolvido), "o problema não foi resolvido em %d s" % prazo


def tem_telegram():
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN", "").strip() and os.environ.get("TELEGRAM_CHAT_ID", "").strip())


def conferir_telegram(desde, evento):
    """Confirma o envio da mensagem de problema e da de recuperação do evento."""
    if not tem_telegram():
        return "Telegram não conferido (sem token)"
    acao = zabbix().chamar("action.get", {"output": ["actionid"], "filter": {"name": [ACAO_TELEGRAM]}})[0]

    def enviados():
        alertas = zabbix().chamar("alert.get", {
            "output": ["status", "eventid", "p_eventid", "error"], "actionids": [acao["actionid"]],
            "time_from": desde})
        falhas = [a["error"] for a in alertas if a["status"] == "2"]
        assert not falhas, "Telegram recusou o envio: %s" % falhas[0]
        problema = [a for a in alertas if a["status"] == "1" and a["eventid"] == evento]
        volta = [a for a in alertas if a["status"] == "1" and a["p_eventid"] == evento]
        return problema and volta
    assert ate(120, enviados), "mensagens de problema e recuperação não foram enviadas (veja Reports > Action log)"
    return "Telegram: problema e resolvido enviados"


# ---------------------------------------------------------------- configuração

def t01_portal():
    for caminho in ("/index.html", "/orientacoes.html"):
        codigo = demo.codigo_http(caminho)
        assert codigo == 200, "HTTP %s em %s" % (codigo, caminho)
    return "as duas páginas respondem HTTP 200"


def t02_zabbix():
    z = zabbix()
    return "Zabbix %s, login de %s ok" % (z.versao(), zbx.ZABBIX_USUARIO)


def t03_template():
    z = zabbix()
    t = z.chamar("template.get", {"output": ["templateid", "name"], "filter": {"host": [TEMPLATE]},
                                  "selectItems": ["key_"], "selectTriggers": ["description", "priority"],
                                  "selectGraphs": ["name"]})
    assert t, "template '%s' não existe" % TEMPLATE_VISIVEL
    t = t[0]
    chaves = {i["key_"] for i in t["items"]}
    faltam = [i[0] for i in ITENS if i[0] not in chaves]
    assert not faltam, "faltam itens: %s" % faltam
    triggers = {x["description"]: int(x["priority"]) for x in t["triggers"]}
    for nome, severidade, _ in TRIGGERS:
        assert triggers.get(nome) == severidade, "trigger '%s' ausente ou com severidade errada" % nome
    assert len(t["graphs"]) >= 3, "esperava 3 gráficos"
    return "'%s': %d itens, %d triggers, %d gráficos" % (t["name"], len(chaves), len(triggers), len(t["graphs"]))


def t04_host():
    h = host()
    nomes = [t["host"] for t in h["parentTemplates"]]
    assert TEMPLATE in nomes, "template do grupo não vinculado (tem %s)" % nomes
    assert "ICMP Ping" in nomes, "falta o ICMP Ping"
    dns = h["interfaces"][0]["dns"]
    assert dns not in ("zabbix-server", "127.0.0.1", ""), "o host aponta para o próprio Zabbix Server"
    return "host em %s (separado do zabbix-server), template vinculado" % dns


def t05_disco():
    total, usado, livre, pct = valores_recentes(["vfs.fs.size[/dados,%s]" % m
                                                 for m in ("total", "used", "free", "pused")])
    mb = lambda v: int(v) / 1048576  # noqa: E731
    return "total %.0f MB, usado %.0f MB, livre %.0f MB (%.1f%%)" % (mb(total), mb(usado), mb(livre), float(pct))


def t06_cpu():
    return "utilização de CPU: %.1f%%" % float(valores_recentes(["lab.cpu.usec"])[0])


def t07_memoria():
    total, usada, livre, pct = valores_recentes(["lab.mem.%s" % m for m in ("total", "used", "free", "pused")])
    mb = lambda v: int(v) / 1048576  # noqa: E731
    return "total %.0f MB, usada %.0f MB, livre %.0f MB (%.1f%%)" % (mb(total), mb(usada), mb(livre), float(pct))


def t08_servico():
    processos = int(valores_recentes(["proc.num[nginx]"])[0])
    assert processos > 0, "nenhum processo nginx em execução"

    def ping():
        i = item("icmpping")
        return i if i["lastclock"] != "0" else None
    i = ate(150, ping)
    assert i and i["lastvalue"] == "1", "icmpping sem resposta"
    return "%d processos nginx, icmpping = 1" % processos


def t09_acoes():
    for nome in (ACAO_REINICIAR, ACAO_TELEGRAM):
        a = zabbix().chamar("action.get", {"output": ["status"], "filter": {"name": [nome]},
                                           "selectOperations": "extend", "selectRecoveryOperations": "extend"})
        assert a and a[0]["status"] == "0", "ação '%s' ausente ou desabilitada" % nome
        tipos = [o["operationtype"] for o in a[0]["operations"]]
        if nome == ACAO_REINICIAR:
            assert "1" in tipos, "a ação não executa comando remoto"
        else:
            assert "0" in tipos and a[0]["recovery_operations"], "falta mensagem de problema ou de recuperação"
    return "reinício automático e Telegram (problema + resolvido)"


# ---------------------------------------------------------------- Telegram

def credenciais_telegram():
    if not tem_telegram():
        raise Pulou("preencha TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID no .env")
    return os.environ["TELEGRAM_BOT_TOKEN"].strip(), os.environ["TELEGRAM_CHAT_ID"].strip()


def t10_telegram_bot():
    token, chat = credenciais_telegram()
    eu = zbx.telegram("getMe", token)
    assert eu.get("ok"), "token recusado: %s" % eu.get("description")
    r = zbx.telegram("sendMessage", token, {"chat_id": chat, "text": "Teste do grupo %s: o bot está funcionando." % GRUPO})
    assert r.get("ok"), "não consegui enviar: %s" % r.get("description")
    return "bot @%s enviou a mensagem de teste" % eu["result"].get("username")


def t11_telegram_zabbix():
    credenciais_telegram()
    z = zabbix()
    m = z.chamar("mediatype.get", {"output": "extend", "filter": {"name": ["Telegram"]}})[0]
    assert m["status"] == "0", "tipo de mídia Telegram desabilitado"
    token = [p["value"] for p in m.get("parameters", []) if p["name"] == "Token"]
    assert token and token[0] == os.environ["TELEGRAM_BOT_TOKEN"].strip(), "token do Zabbix difere do .env: rode o setup"
    u = z.chamar("user.get", {"output": ["userid"], "filter": {"username": [zbx.ZABBIX_USUARIO]},
                              "selectMedias": ["mediatypeid", "active"]})[0]
    assert any(x["mediatypeid"] == m["mediatypeid"] and x["active"] == "0" for x in u["medias"]), \
        "o usuário %s não tem mídia Telegram ativa" % zbx.ZABBIX_USUARIO
    return "mídia habilitada, token e chat cadastrados"


# ---------------------------------------------------------------- cenários

def silencioso(comando, **kw):
    return demo.no_servidor(comando, mostrar=False, **kw)


def t12_disco():
    try:
        inicio = int(time.time()) - 1
        silencioso("dd if=/dev/zero of=/dados/arquivo-teste bs=1M count=55 2>/dev/null")
        alta = esperar_problema(TRIGGER_DISCO_ALTA, inicio, 90)
        silencioso("dd if=/dev/zero of=/dados/arquivo-teste bs=1M count=65 2>/dev/null")
        desastre = esperar_problema(TRIGGER_DISCO_DESASTRE, inicio, 90)
    finally:
        silencioso("rm -f /dados/arquivo-teste")
    esperar_resolver(alta, 90)
    esperar_resolver(desastre, 90)
    return "55%% = Alta, 65%% = Desastre, resolvidos; %s" % conferir_telegram(inicio, desastre)


def carga(nome_trigger, ligar, desligar):
    try:
        inicio = int(time.time()) - 1
        ligar()
        evento = esperar_problema(nome_trigger, inicio, 180)
        levou = int(time.time()) - inicio
    finally:
        silencioso(desligar)
    esperar_resolver(evento, 150)
    return "alerta em %d s e resolvido; %s" % (levou, conferir_telegram(inicio, evento))


def t13_cpu():
    return carga(TRIGGER_CPU,
                 lambda: silencioso("exec timeout 200 yes > /dev/null", segundo_plano=True),
                 "killall yes 2>/dev/null; true")


def t14_memoria():
    return carga(TRIGGER_MEMORIA,
                 lambda: silencioso("dd if=/dev/zero of=/dev/shm/memoria-teste bs=1M count=200 2>/dev/null"),
                 "rm -f /dev/shm/memoria-teste")


def t15_servico():
    assert demo.codigo_http("/orientacoes.html") == 200, "o portal já estava fora antes do teste"
    inicio = int(time.time()) - 1
    try:
        silencioso("nginx -s stop")
        evento = esperar_problema(TRIGGER_SERVICO, inicio, 90)
        z = zabbix()
        acao = z.chamar("action.get", {"output": ["actionid"], "filter": {"name": [ACAO_REINICIAR]}})[0]

        def comando():
            return [a for a in z.chamar("alert.get", {"output": ["status", "alerttype", "error"],
                                                      "actionids": [acao["actionid"]], "eventids": [evento]})
                    if a["alerttype"] == "1" and a["status"] != "0"]
        c = ate(60, comando)
        assert c and c[0]["status"] == "1", "o comando remoto falhou: %s" % (c[0]["error"] if c else "não executado")
        assert ate(60, lambda: demo.codigo_http("/orientacoes.html") == 200), "o Nginx não voltou"
        esperar_resolver(evento, 90)
        telegram = conferir_telegram(inicio, evento)
    finally:
        silencioso("%s || nginx" % demo.RODANDO)
    assert demo.codigo_http("/index.html") == 200, "página inicial fora após a recuperação"
    return "parado, detectado, reiniciado pelo Zabbix, resolvido; %s" % telegram


def t16_404():
    silencioso("[ ! -f %s ] || mv %s %s" % (demo.PAGINA, demo.PAGINA, demo.PAGINA_ERRADA))
    try:
        assert demo.codigo_http("/orientacoes.html") == 404, "a página deveria dar 404"
        assert demo.codigo_http("/index.html") == 200, "a página inicial deveria continuar no ar"
        assert silencioso("%s && echo sim || true" % demo.RODANDO), "o Nginx deveria continuar em execução"
        causa = silencioso("grep orientacoes /var/log/nginx/error.log | tail -n 1")
        assert "No such file or directory" in causa, "o log não mostrou a causa"
    finally:
        silencioso("[ ! -f %s ] || mv %s %s" % (demo.PAGINA_ERRADA, demo.PAGINA_ERRADA, demo.PAGINA))
    assert demo.codigo_http("/orientacoes.html") == 200, "a página não voltou"
    return "404 com Nginx ativo; causa no error.log; corrigido (HTTP 200)"


TESTES = [
    (1, "Portal responde", t01_portal),
    (2, "Zabbix e API no ar", t02_zabbix),
    (3, "Template do grupo", t03_template),
    (4, "Host separado", t04_host),
    (5, "Coleta de disco", t05_disco),
    (6, "Coleta de CPU", t06_cpu),
    (7, "Coleta de memória", t07_memoria),
    (8, "Serviço e ping", t08_servico),
    (9, "Ações", t09_acoes),
    (10, "Telegram: Bot API", t10_telegram_bot),
    (11, "Telegram: no Zabbix", t11_telegram_zabbix),
    (12, "Cenário: disco", t12_disco),
    (13, "Cenário: CPU", t13_cpu),
    (14, "Cenário: memória", t14_memoria),
    (15, "Cenário: Nginx parado", t15_servico),
    (16, "Cenário: erro 404", t16_404),
]


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--so", type=int, action="append", help="roda só este teste (pode repetir)")
    ap.add_argument("--cenarios", action="store_true", help="inclui os testes 12 a 16, que provocam os problemas")
    a = ap.parse_args()

    escolhidos = [t for t in TESTES
                  if (t[0] in a.so if a.so else (a.cenarios or t[0] < PRIMEIRO_CENARIO))]
    placar = {"PASSOU": 0, "FALHOU": 0, "PULOU": 0}
    print("-" * LARGURA)
    print("Zabbix + Nginx: plano de testes (%s)" % time.strftime("%d/%m/%Y %H:%M"))
    print("-" * LARGURA)
    for numero, nome, funcao in escolhidos:
        try:
            msg, estado = funcao(), "PASSOU"
        except Pulou as e:
            estado, msg = "PULOU", str(e)
        except (AssertionError, zbx.ErroZabbix) as e:
            estado, msg = "FALHOU", str(e)
        except Exception as e:  # noqa: BLE001
            estado, msg = "FALHOU", "%s: %s" % (type(e).__name__, e)
        placar[estado] += 1
        print("%2d  %-6s  %-24s %s" % (numero, estado, nome, zbx.sem_segredo(msg)))
    print("-" * LARGURA)
    print("%(PASSOU)d passaram, %(FALHOU)d falharam, %(PULOU)d pulados" % placar)
    if not a.cenarios and not a.so:
        print("(os cenários 12 a 16 provocam os problemas; rode com --cenarios)")
    sys.exit(1 if placar["FALHOU"] else 0)


if __name__ == "__main__":
    main()
