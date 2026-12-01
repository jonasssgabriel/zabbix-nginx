#!/bin/sh
# Sobe o Nginx em segundo plano e deixa o Zabbix Agent em primeiro plano.
# Assim, parar o Nginx não derruba o "servidor": o agente continua respondendo
# e pode executar o comando de recuperação enviado pelo Zabbix.
set -e
mkdir -p /run/nginx
nginx
exec /usr/sbin/zabbix_agentd -f -c /etc/zabbix/lab_agentd.conf
