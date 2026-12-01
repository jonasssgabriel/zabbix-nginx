# Servidor monitorado: Nginx (o serviço do grupo) + Zabbix Agent no mesmo "servidor".
# É um container separado do Zabbix Server, como pede a Tarefa 1.
FROM zabbix/zabbix-agent:alpine-6.4-latest

USER root
RUN apk add --no-cache nginx tzdata

COPY default.conf /etc/nginx/http.d/default.conf
COPY site/ /usr/share/nginx/html/
COPY zabbix_agentd.conf /etc/zabbix/lab_agentd.conf
COPY metricas.sh recuperar-nginx.sh iniciar.sh /usr/local/bin/

# arquivos criados no Windows podem vir com CRLF, que o shell do Linux não aceita
RUN sed -i 's/\r$//' /usr/local/bin/*.sh /etc/zabbix/lab_agentd.conf \
    && chmod 755 /usr/local/bin/metricas.sh /usr/local/bin/recuperar-nginx.sh /usr/local/bin/iniciar.sh

EXPOSE 80 10050
ENTRYPOINT ["/usr/local/bin/iniciar.sh"]
