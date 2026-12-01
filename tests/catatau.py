# -*- coding: utf-8 -*-
"""Nomes, itens, triggers e gráficos do trabalho (usados pelo setup e pelos testes)."""

GRUPO = "Catatau e amigos"
TEMPLATE = "Template Catatau e amigos - Nginx"
TEMPLATE_VISIVEL = "Catatau e amigos - Nginx"
HOST_VISIVEL = "Catatau e amigos - Servidor Nginx"
PAINEL = "Catatau e amigos - Nginx"
SCRIPT = "Reiniciar Nginx"
ACAO_REINICIAR = "Catatau e amigos - reiniciar Nginx"
ACAO_TELEGRAM = "Catatau e amigos - alertas no Telegram"

# tipo do valor: 0 = número com casas, 3 = número inteiro
# pré-processamento: 10 = variação por segundo, 1 = multiplicar
ITENS = [
    # chave, nome, aplicação, tipo, unidade, pré-processamento
    ("vfs.fs.size[/dados,total]", "Disco: espaço total", "Disco", 3, "B", None),
    ("vfs.fs.size[/dados,used]", "Disco: espaço usado", "Disco", 3, "B", None),
    ("vfs.fs.size[/dados,free]", "Disco: espaço livre", "Disco", 3, "B", None),
    ("vfs.fs.size[/dados,pused]", "Disco: espaço usado em %", "Disco", 0, "%", None),
    ("lab.cpu.usec", "CPU: utilização", "CPU", 0, "%", [(10, ""), (1, "0.0001")]),
    ("lab.mem.total", "Memória: total", "Memoria", 3, "B", None),
    ("lab.mem.used", "Memória: usada", "Memoria", 3, "B", None),
    ("lab.mem.free", "Memória: livre", "Memoria", 3, "B", None),
    ("lab.mem.pused", "Memória: utilização", "Memoria", 0, "%", None),
    ("proc.num[nginx]", "Serviço Nginx: processos em execução", "Servico", 3, "", None),
]

TRIGGER_DISCO_ALTA = "Catatau: disco entre 50% e 60% de uso"
TRIGGER_DISCO_DESASTRE = "Catatau: disco acima de 60% de uso"
TRIGGER_CPU = "Catatau: CPU acima de 30% por 1 minuto"
TRIGGER_MEMORIA = "Catatau: memória acima de 30% por 1 minuto"
TRIGGER_SERVICO = "Catatau: serviço Nginx parado"

ALTA, DESASTRE = 4, 5

# "T:" vira "/Nome do template/" na hora de criar
TRIGGERS = [
    (TRIGGER_DISCO_ALTA, ALTA,
     "last(T:vfs.fs.size[/dados,pused])>50 and last(T:vfs.fs.size[/dados,pused])<60"),
    (TRIGGER_DISCO_DESASTRE, DESASTRE, "last(T:vfs.fs.size[/dados,pused])>60"),
    (TRIGGER_CPU, ALTA, "min(T:lab.cpu.usec,1m)>30"),
    (TRIGGER_MEMORIA, ALTA, "min(T:lab.mem.pused,1m)>30"),
    (TRIGGER_SERVICO, DESASTRE, "last(T:proc.num[nginx])=0"),
]

GRAFICOS = [
    ("Catatau: Disco", [("vfs.fs.size[/dados,total]", "1565C0"), ("vfs.fs.size[/dados,used]", "D32F2F"),
                       ("vfs.fs.size[/dados,free]", "2E7D32")]),
    ("Catatau: CPU", [("lab.cpu.usec", "D32F2F")]),
    ("Catatau: Memória", [("lab.mem.total", "1565C0"), ("lab.mem.used", "D32F2F"), ("lab.mem.free", "2E7D32")]),
]
