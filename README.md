# Zabbix + Nginx: portal monitorado com recuperação automática

Trabalho de **Administração e Gerência de Redes** (Trabalho Zabbix, G2).
**Grupo Catatu e amigos** · cenário: portal interno da ConectaTI com Nginx.

Integrantes: Lucas Leal, Samuel Matsukami, David Chaves, Carlos Eduardo e Jonas Gabriel.

## O que o trabalho pede e onde está

| Tarefa | O que foi feito |
|---|---|
| 1. Template e host | template `Catatu e amigos - Nginx` (10 itens, 5 triggers, 3 gráficos) em um host separado do Zabbix Server |
| 2. Telegram | ação para todas as triggers do host, com mensagem de problema e de resolvido |
| 3. Disco | espaço total, usado e livre; **Alta** entre 50% e 60%; **Desastre** acima de 60% |
| 4. CPU | utilização; **Alta** acima de 30% por 1 minuto |
| 5. Memória | total, livre e utilização; **Alta** acima de 30% por 1 minuto |
| 6. Serviço | processos do Nginx; **Desastre** se parar; o Zabbix manda o agente iniciar o serviço |
| Problema do grupo | página de orientações com **erro 404** e o Nginx rodando: simular, identificar e corrigir |

## Como subir

Precisa do Docker Desktop aberto e do Python 3.

```bash
git clone https://github.com/jonasssgabriel/zabbix-nginx.git
cd zabbix-nginx
docker network create zabbix-net
docker compose up -d --build
```

Espere cerca de 1 minuto e configure o Zabbix:

```bash
python scripts/setup_zabbix.py
```

| Endereço | O que é |
|---|---|
| <http://localhost:8082> | **apresentação** (slides) |
| <http://localhost:8080> | Zabbix Web (`Admin` / `zabbix`) |
| <http://localhost:8081> | portal monitorado (Nginx) |
| <http://localhost:8081/orientacoes.html> | página de orientações |

No Zabbix, o painel pronto está em **Dashboards → Catatu e amigos - Nginx**.

## Arquitetura

```mermaid
flowchart LR
    U[Navegador] --> W[Zabbix Frontend :8080]
    W --> S[Zabbix Server]
    S --> D[(PostgreSQL)]
    S -- "coleta e comando de reinício" --> A
    S -- alertas --> T[Telegram]
    subgraph N[Servidor monitorado: zabbix-nginx]
        A[Zabbix Agent] --> X[Nginx :8081]
    end
```

O servidor monitorado é uma imagem própria ([nginx/Dockerfile](nginx/Dockerfile)) com Nginx e Zabbix Agent, limitada a **1 CPU** e **512 MB**, com um disco de aplicação de **100 MB** em `/dados`.

- **CPU e memória** são lidas do *cgroup*: dentro de um container, `/proc` mostra o computador inteiro.
- **Comando remoto:** o agente só aceita executar `recuperar-nginx.sh`; qualquer outro é recusado.
- **Zabbix Proxy:** não é usado. Ele serviria para coletar em uma rede remota (filial) e repassar ao Server.

## Telegram

1. No Telegram, converse com **@BotFather**, envie `/newbot` e copie o token.
2. Copie `.env.example` para `.env` e preencha `TELEGRAM_BOT_TOKEN`. **O `.env` não vai para o GitHub.**
3. Mande "oi" ao seu bot e rode `python scripts/telegram_chat_id.py`; preencha `TELEGRAM_CHAT_ID`.
4. Rode `python scripts/setup_zabbix.py` de novo.

## Demonstração

| Comando | O que faz | O que deve aparecer |
|---|---|---|
| `python scripts/demo.py status` | páginas, processos, disco e memória | HTTP 200 |
| `python scripts/demo.py parar` | para o Nginx | Desastre, religamento automático, resolvido |
| `python scripts/demo.py log` | registro das recuperações | `nginx iniciado pelo Zabbix` |
| `python scripts/demo.py disco 55` | disco a 55% | alerta Alta |
| `python scripts/demo.py disco 65` | disco a 65% | alerta Desastre |
| `python scripts/demo.py cpu` | ocupa a CPU por 150 s | alerta após 1 minuto |
| `python scripts/demo.py memoria` | ocupa 200 MB | alerta após 1 minuto |
| `python scripts/demo.py erro404` | quebra a página de orientações | HTTP 404 |
| `python scripts/demo.py diagnostico` | mostra a causa | `No such file or directory` |
| `python scripts/demo.py corrigir` | corrige | HTTP 200 |
| `python scripts/demo.py limpar` | desfaz tudo | ambiente normal |

## Testes

```bash
python tests/run_tests.py
python tests/run_tests.py --cenarios
```

O primeiro comando confere a configuração (testes 1 a 11). Com `--cenarios`, os testes 12 a 16 provocam cada problema de verdade, esperam o Zabbix reagir e desfazem (cerca de 5 minutos). Os testes de Telegram saem como `PULOU` enquanto o `.env` não estiver preenchido.

## Apresentação

Os slides são HTML puro e abrem em <http://localhost:8082>. Teclas: **← →** passam, **F** tela cheia, **M** menu com quem apresenta cada slide, **N** notas de fala.

Em [docs/](docs/): roteiro de fala (PDF), Registro de Execução do Projeto e os slides em PDF e PPTX.

## Parar

```bash
docker compose down
```

Para apagar também o banco do Zabbix: `docker compose down -v`.

## Arquivos

```text
zabbix-nginx/
├── docker-compose.yml
├── nginx/              servidor monitorado: Dockerfile, agente, portal e scripts
├── scripts/            setup do Zabbix, demonstração e chat do Telegram
├── tests/              plano de testes e nomes do template
├── apresentacao/       slides em HTML
└── docs/               documentos da entrega
```

> Ambiente de laboratório: as senhas são as padrão. Não exponha estas portas na internet.
