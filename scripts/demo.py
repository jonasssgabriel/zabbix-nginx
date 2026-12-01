# -*- coding: utf-8 -*-
"""Cenários da demonstração: provoca cada problema no servidor Nginx e desfaz.

    python scripts/demo.py status           páginas, processos, disco e memória
    python scripts/demo.py parar            para o Nginx (o Zabbix deve religar)
    python scripts/demo.py log              registro das recuperações feitas pelo Zabbix
    python scripts/demo.py disco 55         enche o disco até 55% (use 65 para Desastre)
    python scripts/demo.py cpu              ocupa a CPU por 150 segundos
    python scripts/demo.py memoria          ocupa 200 MB de memória
    python scripts/demo.py erro404          quebra a página de orientações
    python scripts/demo.py diagnostico      mostra a causa do erro 404
    python scripts/demo.py corrigir         corrige o erro 404
    python scripts/demo.py limpar           desfaz tudo
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
import zbx  # noqa: E402

CONTAINER = "zabbix-nginx"
SITE = "/usr/share/nginx/html"
PAGINA = SITE + "/orientacoes.html"
PAGINA_ERRADA = SITE + "/orientacao.html"   # nome sem o "s": a causa do 404
# inicia o Nginx só se não houver processo com esse nome exato
RODANDO = "grep -qx nginx /proc/[0-9]*/comm 2>/dev/null"


def no_servidor(comando, segundo_plano=False, mostrar=True):
    """Roda um comando dentro do servidor Nginx e devolve a saída."""
    if mostrar:
        print("$ docker exec %s sh -c \"%s\"" % (CONTAINER, comando))
    base = ["docker", "exec"] + (["-d"] if segundo_plano else []) + [CONTAINER, "sh", "-c", comando]
    r = subprocess.run(base, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                       errors="replace", timeout=90)
    if mostrar and r.stdout.strip():
        print(r.stdout.rstrip())
    if r.returncode != 0:
        raise RuntimeError("comando falhou no servidor: %s" % r.stdout.strip()[:200])
    return r.stdout


def codigo_http(caminho):
    try:
        return zbx.http(zbx.NGINX_URL + caminho, prazo=5)[0]
    except Exception:  # noqa: BLE001
        return "sem resposta"


def paginas():
    for caminho in ("/index.html", "/orientacoes.html"):
        print("HTTP %-13s %s%s" % (codigo_http(caminho), zbx.NGINX_URL, caminho))


def status():
    paginas()
    no_servidor("ps | grep '[n]ginx' || echo 'nginx PARADO'")
    no_servidor("df -h /dados")
    no_servidor("echo \"memoria: $(/usr/local/bin/metricas.sh mem_pused)%\"")


def parar():
    no_servidor("nginx -s stop")
    print("Nginx parado. Em cerca de 10 s o Zabbix detecta, avisa e manda iniciar.")


def disco(porcento=55):
    porcento = int(porcento)
    if not 0 <= porcento <= 99:
        sys.exit("Use um valor entre 0 e 99.")
    no_servidor("dd if=/dev/zero of=/dados/arquivo-teste bs=1M count=%d 2>/dev/null; df -h /dados" % porcento)


def cpu(segundos=150):
    no_servidor("exec timeout %d yes > /dev/null" % int(segundos), segundo_plano=True)
    print("CPU ocupada por %s s. O alerta sai depois de 1 minuto acima de 30%%." % segundos)


def memoria(mb=200):
    no_servidor("dd if=/dev/zero of=/dev/shm/memoria-teste bs=1M count=%d 2>/dev/null" % int(mb))
    print("%s MB ocupados. O alerta sai depois de 1 minuto acima de 30%%." % mb)


def erro404():
    no_servidor("[ ! -f %s ] || mv %s %s" % (PAGINA, PAGINA, PAGINA_ERRADA))
    paginas()


def diagnostico():
    paginas()
    print("\n1) O serviço está rodando?")
    no_servidor("ps | grep '[n]ginx: master'")
    print("\n2) O que diz o log de erros?")
    no_servidor("grep orientacoes /var/log/nginx/error.log | tail -n 1")
    print("\n3) Que arquivos existem na pasta do site?")
    no_servidor("ls %s" % SITE)


def corrigir():
    no_servidor("[ ! -f %s ] || mv %s %s" % (PAGINA_ERRADA, PAGINA_ERRADA, PAGINA))
    paginas()


def log():
    no_servidor("tail -n 5 /var/log/nginx/recuperacao.log 2>/dev/null || echo 'nenhuma recuperacao ainda'")


def limpar():
    no_servidor("rm -f /dados/arquivo-teste /dev/shm/memoria-teste; killall yes 2>/dev/null; true")
    corrigir()
    no_servidor("%s || nginx" % RODANDO)
    print("Ambiente de volta ao normal.")


COMANDOS = {"status": status, "parar": parar, "disco": disco, "cpu": cpu, "memoria": memoria,
            "erro404": erro404, "diagnostico": diagnostico, "corrigir": corrigir, "log": log, "limpar": limpar}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2 or sys.argv[1] not in COMANDOS:
        sys.exit(__doc__)
    try:
        COMANDOS[sys.argv[1]](*sys.argv[2:3])
    except RuntimeError as erro:
        sys.exit(str(erro))
