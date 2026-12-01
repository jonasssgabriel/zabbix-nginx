# -*- coding: utf-8 -*-
"""Configura o Zabbix pela API (o mesmo que daria para fazer clicando na tela).

    Tarefa 1    template "Catatu e amigos - Nginx" e host separado do Zabbix Server
    Tarefas 3-5 itens, triggers e gráficos de disco, CPU e memória
    Tarefa 6    item e trigger do serviço, e ação que reinicia o Nginx
    Tarefa 2    ação do Telegram (problema e resolvido)

Pode rodar de novo: o que já existe é atualizado.

Uso:
    python scripts/setup_zabbix.py
"""

import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
import zbx  # noqa: E402
from catatu import *  # noqa: E402,F403

for fluxo in (sys.stdout, sys.stderr):
    fluxo.reconfigure(encoding="utf-8", errors="replace")


def passo(texto):
    print("  -> " + texto)


def esperar_api(z, prazo=240):
    fim = time.time() + prazo
    ultimo = ""
    while time.time() < fim:
        try:
            versao = z.versao()
            z.entrar()
            z.chamar("template.get", {"output": ["templateid"], "filter": {"host": ["ICMP Ping"]}})
            return versao
        except Exception as erro:  # noqa: BLE001
            ultimo = str(erro)
            time.sleep(5)
    sys.exit("O Zabbix não respondeu em %s: %s\nO ambiente está de pé? docker compose ps" % (zbx.ZABBIX_URL, ultimo))


def garantir(z, objeto, campo_id, filtro, dados, extra=None):
    """Cria o objeto, ou atualiza o que já existe. Devolve o id."""
    consulta = {"output": [campo_id], "filter": filtro}
    consulta.update(extra or {})
    achados = z.chamar(objeto + ".get", consulta)
    if achados:
        return achados[0][campo_id], False
    resposta = z.chamar(objeto + ".create", dados)
    return resposta[campo_id + "s"][0], True


def criar_template(z):
    print("Template '%s'" % TEMPLATE_VISIVEL)
    grupo, _ = garantir(z, "templategroup", "groupid", {"name": ["Templates/%s" % GRUPO]},
                        {"name": "Templates/%s" % GRUPO})
    tid, novo = garantir(z, "template", "templateid", {"host": [TEMPLATE]}, {
        "host": TEMPLATE, "name": TEMPLATE_VISIVEL, "groups": [{"groupid": grupo}],
        "description": "Trabalho Zabbix - grupo %s. Serviço monitorado: Nginx." % GRUPO})
    passo("template %s" % ("criado" if novo else "já existia"))

    itens = {}
    for chave, nome, aplicacao, tipo_valor, unidade, pre in ITENS:
        dados = {"hostid": tid, "key_": chave, "name": nome, "type": 0, "value_type": tipo_valor,
                 "units": unidade, "delay": "10s", "tags": [{"tag": "Aplicacao", "value": aplicacao}]}
        if pre:
            dados["preprocessing"] = [{"type": t, "params": p, "error_handler": 0, "error_handler_params": ""}
                                      for t, p in pre]
        itens[chave], _ = garantir(z, "item", "itemid", {"key_": chave}, dados, {"hostids": [tid]})
    passo("%d itens (Disco, CPU, Memória e Serviço)" % len(itens))

    for nome, severidade, expressao in TRIGGERS:
        garantir(z, "trigger", "triggerid", {"description": [nome]}, {
            "description": nome, "priority": severidade, "expression": expressao.replace("T:", "/%s/" % TEMPLATE),
            "opdata": "Valor atual: {ITEM.LASTVALUE1}", "tags": [{"tag": "grupo", "value": "catatu"}]},
            {"templateids": [tid]})
    passo("%d triggers" % len(TRIGGERS))

    for nome, chaves in GRAFICOS:
        garantir(z, "graph", "graphid", {"name": [nome]}, {
            "name": nome, "width": 900, "height": 200,
            "gitems": [{"itemid": itens[c], "color": cor, "sortorder": n}
                       for n, (c, cor) in enumerate(chaves)]}, {"templateids": [tid]})
    passo("%d gráficos" % len(GRAFICOS))
    return tid


def configurar_host(z, tid):
    print("Host '%s'" % zbx.NOME_HOST)
    grupo, _ = garantir(z, "hostgroup", "groupid", {"name": [GRUPO]}, {"name": GRUPO})
    icmp = z.chamar("template.get", {"output": ["templateid"], "filter": {"host": ["ICMP Ping"]}})
    if not icmp:
        sys.exit("Template 'ICMP Ping' não encontrado. A versão do Zabbix é a 6.4?")
    templates = [{"templateid": tid}, {"templateid": icmp[0]["templateid"]}]
    hid, novo = garantir(z, "host", "hostid", {"host": [zbx.NOME_HOST]}, {
        "host": zbx.NOME_HOST, "name": HOST_VISIVEL, "groups": [{"groupid": grupo}], "templates": templates,
        "interfaces": [{"type": 1, "main": 1, "useip": 0, "ip": "", "dns": "zabbix-nginx", "port": "10050"}]})
    if not novo:
        z.chamar("host.update", {"hostid": hid, "templates": templates})
    passo("%s, com o template do grupo e o ICMP Ping" % ("criado" if novo else "atualizado"))
    return hid


def tipo_de_midia(z):
    midias = z.chamar("mediatype.get", {"output": ["mediatypeid"], "filter": {"name": ["Telegram"]}})
    if not midias:
        sys.exit("Tipo de mídia 'Telegram' não existe nesta versão do Zabbix.")
    return midias[0]["mediatypeid"]


def usuario_admin(z):
    return z.chamar("user.get", {"output": ["userid"], "filter": {"username": [zbx.ZABBIX_USUARIO]}})[0]["userid"]


def salvar_acao(z, nome, dados):
    achadas = z.chamar("action.get", {"output": ["actionid"], "filter": {"name": [nome]}})
    if achadas:
        dados = dict(dados, actionid=achadas[0]["actionid"])
        dados.pop("eventsource", None)
        z.chamar("action.update", dados)
    else:
        z.chamar("action.create", dados)


def acao_reiniciar(z, hid):
    print("Recuperação automática (Tarefa 6)")
    sid, _ = garantir(z, "script", "scriptid", {"name": [SCRIPT]}, {
        "name": SCRIPT, "command": "/usr/local/bin/recuperar-nginx.sh", "type": 0, "scope": 1, "execute_on": 0})
    gatilho = z.chamar("trigger.get", {"output": ["triggerid"], "hostids": [hid],
                                       "filter": {"description": [TRIGGER_SERVICO]}})
    if not gatilho:
        sys.exit("Trigger do serviço não encontrada no host.")
    salvar_acao(z, ACAO_REINICIAR, {
        "name": ACAO_REINICIAR, "eventsource": 0, "status": 0, "esc_period": "1h",
        "filter": {"evaltype": 0, "conditions": [
            {"conditiontype": 2, "operator": 0, "value": gatilho[0]["triggerid"]}]},
        "operations": [{"operationtype": 1, "opcommand": {"scriptid": sid},
                        "opcommand_hst": [{"hostid": "0"}]}]})
    passo("ação '%s': quando o Nginx parar, o agente o inicia" % ACAO_REINICIAR)


def acao_telegram(z, hid):
    print("Alerta no Telegram (Tarefa 2)")
    mid = tipo_de_midia(z)
    uid = usuario_admin(z)

    def mensagem(assunto, texto):
        return {"operationtype": 0, "opmessage_usr": [{"userid": uid}],
                "opmessage": {"default_msg": 0, "mediatypeid": mid, "subject": assunto, "message": texto}}

    salvar_acao(z, ACAO_TELEGRAM, {
        "name": ACAO_TELEGRAM, "eventsource": 0, "status": 0, "esc_period": "1h",
        "filter": {"evaltype": 0, "conditions": [{"conditiontype": 1, "operator": 0, "value": hid}]},
        "operations": [mensagem(
            "🔴 PROBLEMA: {EVENT.NAME}",
            "Grupo: Catatu e amigos\nServidor: {HOST.NAME}\nSeveridade: {EVENT.SEVERITY}\n"
            "Início: {EVENT.DATE} {EVENT.TIME}\n{EVENT.OPDATA}")],
        "recovery_operations": [mensagem(
            "✅ RESOLVIDO: {EVENT.NAME}",
            "Grupo: Catatu e amigos\nServidor: {HOST.NAME}\n"
            "Resolvido: {EVENT.RECOVERY.DATE} {EVENT.RECOVERY.TIME}\nDuração: {EVENT.DURATION}")]})
    passo("ação '%s' para todas as triggers do host (problema e resolvido)" % ACAO_TELEGRAM)


def credenciais_telegram(z):
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat:
        passo("AVISO: sem token/chat no .env, as mensagens ainda não serão enviadas")
        return
    mid = tipo_de_midia(z)
    midia = z.chamar("mediatype.get", {"output": "extend", "mediatypeids": [mid]})[0]
    params = [{"name": p["name"], "value": p.get("value", "")} for p in midia.get("parameters", [])]
    params = [p for p in params if p["name"] != "Token"] + [{"name": "Token", "value": token}]
    z.chamar("mediatype.update", {"mediatypeid": mid, "status": 0, "parameters": params})
    z.chamar("user.update", {"userid": usuario_admin(z), "medias": [{
        "mediatypeid": mid, "sendto": chat, "active": 0, "severity": 63, "period": "1-7,00:00-24:00"}]})
    passo("bot e chat do .env cadastrados no Zabbix")


def corrigir_zabbix_server(z):
    """Passo do guia da aula: o agente do 'Zabbix server' está em outro container."""
    print("Host 'Zabbix server'")
    hosts = z.chamar("host.get", {"output": ["hostid"], "filter": {"host": ["Zabbix server"]},
                                  "selectInterfaces": ["interfaceid", "type"]})
    for i in (hosts[0].get("interfaces", []) if hosts else []):
        if str(i["type"]) == "1":
            z.chamar("hostinterface.update", {"interfaceid": i["interfaceid"], "useip": 0, "ip": "",
                                              "dns": "zabbix-agent"})
            passo("agente apontado para o container zabbix-agent")


def painel(z, hid):
    print("Painel (dashboard)")
    if z.chamar("dashboard.get", {"output": ["dashboardid"], "filter": {"name": [PAINEL]}}):
        passo("já existia")
        return
    graficos = {g["name"]: g["graphid"] for g in z.chamar("graph.get", {"output": ["name", "graphid"], "hostids": [hid]})}
    janelas = []
    for n, (nome, _) in enumerate(GRAFICOS):
        janelas.append({"type": "graph", "name": nome, "x": (n % 2) * 12, "y": (n // 2) * 5, "width": 12, "height": 5,
                        "fields": [{"type": 6, "name": "graphid", "value": graficos[nome]}]})
    janelas.append({"type": "problems", "name": "Problemas do servidor Nginx", "x": 12, "y": 5, "width": 12,
                    "height": 5, "fields": [{"type": 3, "name": "hostids", "value": hid}]})
    z.chamar("dashboard.create", {"name": PAINEL, "pages": [{"widgets": janelas}]})
    passo("painel '%s' criado" % PAINEL)


def main():
    z = zbx.Zabbix()
    print("Zabbix %s em %s" % (esperar_api(z), zbx.ZABBIX_URL))
    tid = criar_template(z)
    hid = configurar_host(z, tid)
    acao_reiniciar(z, hid)
    acao_telegram(z, hid)
    credenciais_telegram(z)
    corrigir_zabbix_server(z)
    painel(z, hid)
    print("Pronto. A primeira coleta leva menos de um minuto.")


if __name__ == "__main__":
    try:
        main()
    except zbx.ErroZabbix as erro:
        sys.exit("ERRO da API: %s" % zbx.sem_segredo(str(erro)))
