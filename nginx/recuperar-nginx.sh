#!/bin/sh
# Executado pelo Zabbix (ação "Reiniciar Nginx") quando o serviço para.
LOG=/var/log/nginx/recuperacao.log
# confere o nome exato do processo: uma busca por "nginx" encontraria
# também este script (recuperar-nginx.sh)
if grep -qx nginx /proc/[0-9]*/comm 2>/dev/null; then
  echo "$(date '+%d/%m/%Y %H:%M:%S') nginx ja estava em execucao" >> $LOG
else
  nginx && echo "$(date '+%d/%m/%Y %H:%M:%S') nginx iniciado pelo Zabbix" >> $LOG
fi
