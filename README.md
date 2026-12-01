<div align="center">

# Zabbix + Nginx

Monitoramento de um portal interno com Zabbix, empacotado com Docker Compose.<br>O Zabbix vigia o servidor, avisa no Telegram e religa o Nginx sozinho quando ele para.

![Docker Compose](https://img.shields.io/badge/Docker_Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![Zabbix](https://img.shields.io/badge/Zabbix-6.4-D40000?style=flat-square)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-alpine-009639?style=flat-square&logo=nginx&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?style=flat-square&logo=python&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-alertas-26A5E4?style=flat-square&logo=telegram&logoColor=white)

[Subir o ambiente](#passo-a-passo-subir-testar-parar-e-destruir) ·
[Telegram](#alertas-no-telegram) ·
[Demonstração](#demonstração) ·
[Arquitetura](#arquitetura) ·
[Decisões](#decisões-de-projeto) ·
[Testes](#testes) ·
[Apresentação](#a-apresentação) ·
[Problemas comuns](#problemas-comuns)

<sub>Trabalho Zabbix (G2) · Administração e Gerência de Redes · CEULP/ULBRA, Palmas-TO<br>Grupo Catatau e amigos: Lucas Leal · Samuel Matsukami · David Chaves · Carlos Eduardo · Jonas Gabriel</sub>

</div>

```powershell
# dentro da pasta do projeto (a rede é criada só na primeira vez)
docker network create zabbix-net
docker compose up -d --build
python scripts/setup_zabbix.py
```

<img alt="Painel do grupo no Zabbix, com os gráficos de disco, CPU e memória e a lista de problemas resolvidos" src="apresentacao/img/zbx-painel.png" width="100%">

---

## Objetivo

Montar no próprio computador um ambiente Zabbix que acompanhe os recursos de um servidor e a disponibilidade de um serviço, com alertas pelo Telegram, recuperação automática e investigação de uma falha. O serviço do grupo é o **Nginx**.

### O cenário

A empresa **ConectaTI** publica avisos e orientações em um portal interno. Se o portal cai, ou se uma página deixa de abrir, os funcionários ficam sem a informação de que precisam.

O Zabbix coleta disco, CPU, memória e o estado do Nginx a cada 10 segundos. Quando um limite é passado, abre um **problema** e envia a mensagem; quando o Nginx para, ele também manda o agente **iniciar o serviço**.

## Pré-requisitos

| Programa | Observação |
|---|---|
| [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Precisa estar **aberto** |
| [Python 3](https://www.python.org/downloads/) | No Windows, marque **Add Python to PATH**. Não precisa instalar bibliotecas |
| [Git](https://git-scm.com/downloads) | Ou baixe o projeto em **Code → Download ZIP** e extraia |

## Passo a passo: subir, testar, parar e destruir

### Subir e testar

```powershell
# 1. baixar o projeto
git clone https://github.com/jonasssgabriel/zabbix-nginx.git
cd zabbix-nginx

# 2. criar a rede (só na primeira vez)
docker network create zabbix-net

# 3. subir os 6 contêineres (a primeira vez baixa as imagens e demora alguns minutos)
docker compose up -d --build

# 4. esperar cerca de 1 minuto e configurar o Zabbix, até aparecer "Pronto"
python scripts/setup_zabbix.py

# 5. conferir
docker compose ps
python tests/run_tests.py
```

O passo 4 cria o template, o host, os alertas, os gráficos e o painel. Pode ser rodado de novo sem duplicar nada.

> [!IMPORTANT]
> Todos os comandos deste guia são rodados **dentro da pasta `zabbix-nginx`**. Ao abrir um terminal novo, entre nela com `cd` antes.

| Endereço | O que é |
|---|---|
| <http://localhost:8080> | Zabbix Web (usuário `Admin`, senha `zabbix`) |
| <http://localhost:8081> | portal monitorado (Nginx) |
| <http://localhost:8081/orientacoes.html> | página de orientações |
| <http://localhost:8082> | apresentação (slides) |

> [!NOTE]
> Se alguma porta já estiver em uso (8080, 8081, 8082 ou 10051), veja quem está usando com `docker ps` e pare com `docker stop NOME`.

### Parar e destruir

| Comando | O que acontece | Configuração e histórico do Zabbix |
|---|---|---|
| `docker compose stop` | Para os contêineres | **Mantidos** |
| `docker compose down` | Remove os contêineres | **Mantidos** no volume do banco |
| `docker compose down -v` | Remove contêineres e volumes | **Apagados** |
| `docker compose up -d` | Sobe de novo | Depois de um `down -v`, rode o setup outra vez |

Os arquivos de teste em `/dados` ficam na memória e somem quando o servidor Nginx reinicia.

## Alertas no Telegram

Cada pessoa usa o **próprio bot**, no próprio computador.

> [!CAUTION]
> O token é uma senha. Não mande print, não cole em conversa e não envie ao GitHub. Se ele vazar, mande `/revoke` ao @BotFather e use o novo.

1. No Telegram, abra o **@BotFather** e envie `/newbot`.
2. Escolha um nome e um *username* terminado em `bot`. Copie o **token** da resposta.
3. Crie o arquivo `.env` (só na primeira vez, para não apagar o que já foi preenchido):

   ```powershell
   cp .env.example .env
   ```

   ```powershell
   notepad .env
   ```

4. Cole o token logo depois de `TELEGRAM_BOT_TOKEN=`, sem espaços nem aspas, e salve.
5. Busque o **seu bot** no Telegram, toque em **Iniciar** e mande **oi**. Ele não responde: só envia alertas.
6. Descubra o número da conversa:

   ```powershell
   python scripts/telegram_chat_id.py
   ```

7. Coloque o número depois de `TELEGRAM_CHAT_ID=` no `.env` e salve.
8. Configure o Zabbix outra vez e teste:

   ```powershell
   python scripts/setup_zabbix.py
   ```

   ```powershell
   python tests/run_tests.py --so 10 --so 11
   ```

Deve chegar uma mensagem de teste. Daí em diante, cada alerta manda uma mensagem de **problema** e outra de **resolvido**.

## Demonstração

Antes de começar, as duas páginas precisam responder **HTTP 200**:

```powershell
python scripts/demo.py status
```

### Nginx parado e recuperação automática

```powershell
python scripts/demo.py parar
```

1. Olhe **Monitoring → Problems** no Zabbix e o Telegram: chega o **problema**.
2. O Zabbix manda o agente iniciar o Nginx, e chega o **resolvido**.
3. Espere uns **30 segundos** e comprove:

```powershell
python scripts/demo.py log
```

```powershell
python scripts/demo.py status
```

No log aparece uma linha nova com `nginx iniciado pelo Zabbix`.

### Erro 404 com o Nginx rodando

**Simular**, e depois atualizar a [página de orientações](http://localhost:8081/orientacoes.html):

```powershell
python scripts/demo.py erro404
```

**Identificar.** O serviço está no ar, mas o log mostra `No such file or directory` e o arquivo está com o nome errado (`orientacao.html`):

```powershell
python scripts/demo.py diagnostico
```

**Corrigir**, e atualizar a página de novo:

```powershell
python scripts/demo.py corrigir
```

### Disco, CPU e memória

| Comando | O que faz | O que deve aparecer |
|---|---|---|
| `python scripts/demo.py disco 55` | Disco a 55% | Alerta **Alta** |
| `python scripts/demo.py disco 65` | Disco a 65% | Alerta **Desastre** |
| `python scripts/demo.py cpu` | Ocupa a CPU por 150 s | Alerta depois de 1 minuto |
| `python scripts/demo.py memoria` | Ocupa 200 MB | Alerta depois de 1 minuto |
| `python scripts/demo.py limpar` | Desfaz tudo | Alertas resolvidos |

O alerta de CPU se resolve sozinho. Os de disco e memória se resolvem com o `limpar`.

> [!TIP]
> Terminou o ensaio? Rode `python scripts/demo.py limpar`.

## Arquitetura

```mermaid
flowchart LR
    U[Navegador] --> W["Zabbix Frontend :8080"]
    W --> S["Zabbix Server :10051"]
    W --> D[(PostgreSQL)]
    S --> D
    S -- "coleta e comando de reinício" --> A
    S -- "problema e resolvido" --> T[Telegram]
    subgraph N["Servidor monitorado: zabbix-nginx"]
        A["Zabbix Agent :10050"] --> X["Nginx :8081"]
    end
```

### O caminho de uma queda

```mermaid
sequenceDiagram
    autonumber
    participant X as Nginx
    participant A as Zabbix Agent
    participant S as Zabbix Server
    participant T as Telegram
    X--xA: o serviço para
    S->>A: proc.num[nginx], a cada 10 s
    A-->>S: 0 processos
    S->>S: abre o problema (Desastre)
    S->>T: PROBLEMA
    S->>A: executar recuperar-nginx.sh
    A->>X: inicia o Nginx
    S->>A: proc.num[nginx]
    A-->>S: processos no ar
    S->>T: RESOLVIDO
```

### Os contêineres

| Contêiner | Imagem | Papel |
|---|---|---|
| `zabbix-server` | `zabbix-server-pgsql:alpine-6.4` | Coleta, avalia as triggers e executa as ações |
| `zabbix-frontend` | `zabbix-web-nginx-pgsql:alpine-6.4` | Interface web |
| `zabbix-postgres` | `postgres:15` | Configuração e histórico |
| `zabbix-agent` | `zabbix-agent:alpine-6.4` | Monitora o próprio Zabbix Server |
| `zabbix-nginx` | própria ([`nginx/Dockerfile`](nginx/Dockerfile)) | **Servidor monitorado**: Nginx e agente, com 1 CPU, 512 MB e disco de 100 MB |
| `zabbix-apresentacao` | `nginx:stable-alpine` | Serve os slides |

O **Zabbix Proxy** não é usado: ele serviria para coletar em uma rede remota, como uma filial, e repassar ao Server.

## As tarefas do trabalho

| Tarefa | O que foi feito |
|---|---|
| 1. Template e host | Template `Catatau e amigos - Nginx` (10 itens, 5 triggers, 3 gráficos) em um host separado do Zabbix Server |
| 2. Telegram | Ação para todas as triggers do host, com mensagem de problema e de resolvido |
| 3. Disco | Espaço total, usado e livre, com gráfico e dois níveis de alerta |
| 4. CPU | Utilização, com gráfico e alerta |
| 5. Memória | Total, livre e utilização, com gráfico e alerta |
| 6. Serviço | Processos do Nginx, alerta quando parar e comando remoto que o inicia |
| Problema do grupo | Página de orientações com **erro 404** e o Nginx rodando: simular, identificar e corrigir |

## Regras de alerta

| Trigger | Item | Condição | Severidade | Recuperação automática |
|---|---|---|---|---|
| Disco entre 50% e 60% | `vfs.fs.size[/dados,pused]` | maior que 50 e menor que 60 | Alta | |
| Disco acima de 60% | `vfs.fs.size[/dados,pused]` | maior que 60 | Desastre | |
| CPU | `lab.cpu.usec` | acima de 30% por 1 minuto | Alta | |
| Memória | `lab.mem.pused` | acima de 30% por 1 minuto | Alta | |
| Serviço Nginx parado | `proc.num[nginx]` | zero processos | Desastre | Inicia o Nginx |

Os limites são baixos de propósito, como pede o trabalho, para o alerta aparecer na demonstração. O host também recebe o template **ICMP Ping**, que mostra se o servidor responde na rede.

## Onde ver no Zabbix

| O que mostrar | Caminho no menu |
|---|---|
| Painel do grupo | **Dashboards → Catatau e amigos - Nginx** |
| Template | **Data collection → Templates** |
| Host monitorado | **Data collection → Hosts** |
| Valores coletados | **Monitoring → Latest data** |
| Problemas abertos | **Monitoring → Problems** |
| Histórico de problemas | **Monitoring → Problems**, opção **History** |
| Ações do Telegram e do reinício | **Alerts → Actions → Trigger actions** |
| Script de reinício | **Alerts → Scripts** |

<div align="center">
  <img src="apresentacao/img/3-problemas.png" alt="Histórico do Zabbix com os problemas de serviço, memória, CPU e disco resolvidos" width="820">
  <br>
  <sub>Histórico: cada alerta abriu e depois foi resolvido</sub>
  <br><br>
  <img src="apresentacao/img/zbx-acoes.png" alt="As ações de alerta no Telegram e de reinício do Nginx" width="820">
  <br>
  <sub>As duas ações do grupo</sub>
</div>

## Decisões de projeto

<details open>
<summary>Servidor monitorado</summary>

| Decisão | Por quê | O que quebraria sem ela |
|---|---|---|
| Imagem própria com Nginx e Zabbix Agent | O servidor monitorado é uma "máquina" separada da que roda o Zabbix Server | A tarefa 1 não seria atendida |
| Agente em primeiro plano, Nginx em segundo | Parar o Nginx não derruba o servidor | O agente cairia junto e não haveria quem religar o serviço |
| CPU e memória lidas do *cgroup* | Dentro do contêiner, `/proc` mostra o computador inteiro | Os gráficos mostrariam o PC, não o servidor |
| Limite de 1 CPU e 512 MB | Define o "hardware" do servidor | Os percentuais não teriam uma base fixa |
| Disco `/dados` de 100 MB em memória | Encher até 65% leva segundos | Seria preciso encher o disco virtual do Docker |
| Coleta a cada 10 s | O alerta aparece durante a demonstração | Cada passo levaria bem mais tempo |

</details>

<details>
<summary>Alertas e recuperação</summary>

| Decisão | Por quê | O que quebraria sem ela |
|---|---|---|
| Agente aceita só `recuperar-nginx.sh` (`AllowKey` e `DenyKey`) | O comando remoto fica restrito ao que o trabalho precisa | O Server poderia executar qualquer comando no servidor |
| O script confere o nome exato do processo | Buscar por "nginx" também encontra o próprio `recuperar-nginx.sh` | O Zabbix executava o comando e o Nginx não voltava |
| Faixa fechada no alerta Alta do disco | Cada faixa tem o seu alerta | Acima de 60% ficariam abertos Alta e Desastre ao mesmo tempo |
| Ação do Telegram pelo host, não por trigger | Vale para qualquer trigger, inclusive as novas | Seria preciso lembrar de incluir cada uma |

</details>

<details>
<summary>Configuração</summary>

| Decisão | Por quê | O que quebraria sem ela |
|---|---|---|
| `setup_zabbix.py` configura tudo pela API | O ambiente é recriado por código em qualquer computador | A configuração feita por cliques se perderia com o banco |
| O setup atualiza o que já existe | Pode ser rodado quantas vezes for preciso | Haveria objetos duplicados ou erro na segunda vez |
| Token e chat só no `.env` | O arquivo fica fora do GitHub | Quem lesse o repositório controlaria o bot |
| Fuso `America/Sao_Paulo` | Horário certo nas mensagens | Os alertas chegariam com outro horário |

</details>

## Quando algo falha

| Situação | O que o ambiente faz | Como ver |
|---|---|---|
| Nginx parado | Abre o problema, avisa e manda iniciar | `demo.py parar` |
| Página com nome errado | Nada automático: o serviço continua no ar | `demo.py erro404` e `demo.py diagnostico` |
| Disco, CPU ou memória altos | Abre o problema e avisa | `demo.py disco 65`, `cpu`, `memoria` |
| `.env` sem token | Configura as ações, mas não envia mensagens | Testes 10 e 11 aparecem como `PULOU` |

## Testes

```powershell
python tests/run_tests.py
```

Confere a configuração (testes 1 a 11).

```powershell
python tests/run_tests.py --cenarios
```

Inclui os testes 12 a 16, que provocam cada problema de verdade, esperam o Zabbix reagir e desfazem (cerca de 5 minutos).

| # | Teste | Resultado obtido em 01/12/2026 |
|---|---|---|
| 1 | Portal responde | ✅ as duas páginas com HTTP 200 |
| 2 | Zabbix e API no ar | ✅ Zabbix 6.4.21 |
| 3 | Template do grupo | ✅ 10 itens, 5 triggers e 3 gráficos |
| 4 | Host separado | ✅ `zabbix-nginx`, com o template vinculado |
| 5 | Coleta de disco | ✅ total de 100 MB |
| 6 | Coleta de CPU | ✅ valor recebido |
| 7 | Coleta de memória | ✅ total de 512 MB |
| 8 | Serviço e ping | ✅ processos do Nginx e `icmpping = 1` |
| 9 | Ações | ✅ reinício automático e Telegram |
| 10 | Telegram: Bot API | ✅ mensagem de teste enviada |
| 11 | Telegram: no Zabbix | ✅ mídia, token e chat cadastrados |
| 12 | Cenário: disco | ✅ Alta em 55%, Desastre em 65%, resolvidos |
| 13 | Cenário: CPU | ✅ alerta em 62 s e resolvido |
| 14 | Cenário: memória | ✅ alerta em 57 s e resolvido |
| 15 | Cenário: Nginx parado | ✅ detectado, reiniciado pelo Zabbix e resolvido |
| 16 | Cenário: erro 404 | ✅ 404 com o Nginx ativo, corrigido para 200 |

Os 16 passaram. Nos cenários 12 a 15 as mensagens de problema e de resolvido foram enviadas ao Telegram.

## A apresentação

Os slides abrem em <http://localhost:8082>.

| Tecla | O que faz |
|---|---|
| ← → | Passa os slides |
| `F` | Tela cheia |
| `M` | Menu com os slides |
| `N` | Notas de fala |

| Quem | Slides | Assunto |
|---|---|---|
| Jonas Gabriel | 1 a 3 | Abertura, cenário e Nginx |
| Samuel Matsukami | 4 a 6 | Arquitetura, componentes e template |
| David Chaves | 7 e 8 | Disco, CPU e memória |
| Carlos Eduardo | 9 e 10 | Recuperação automática e Telegram |
| Lucas Leal | 11 a 15 | Demonstração, erro 404, testes e conclusão |
| Todos | 16 | Encerramento |

<div align="center">
  <img src="apresentacao/img/slides-capa.png" alt="Capa dos slides: Zabbix + Nginx, grupo Catatau e amigos" width="820">
</div>

Se o computador falhar, há cópias em [PDF](docs/Apresentacao_Zabbix_Nginx.pdf) e [PowerPoint](docs/Apresentacao_Zabbix_Nginx.pptx). O que cada um fala está no [roteiro completo](docs/Roteiro_Catatau_e_amigos.pdf) e no PDF de cada pessoa: [Jonas](docs/roteiros/Roteiro_Jonas.pdf), [Samuel](docs/roteiros/Roteiro_Samuel.pdf), [David](docs/roteiros/Roteiro_David.pdf), [Carlos](docs/roteiros/Roteiro_Carlos.pdf) e [Lucas](docs/roteiros/Roteiro_Lucas.pdf).

<details>
<summary>Checklist do dia</summary>

- [ ] Docker Desktop aberto
- [ ] `docker compose up -d` e 6 contêineres ligados
- [ ] `python scripts/demo.py limpar`
- [ ] `python tests/run_tests.py` sem falhas
- [ ] Zabbix aberto e logado, slides abertos e Telegram na conversa do bot

</details>

## Segurança

- **Token do Telegram:** fica apenas no `.env`, que o Git ignora.
- **Comando remoto:** o agente do servidor Nginx aceita só o script de recuperação.
- **Senhas de laboratório:** Zabbix e banco usam as senhas padrão da aula.

> [!WARNING]
> Ambiente de laboratório. O agente roda como `root` para iniciar o Nginx na porta 80, e não há HTTPS. Não exponha estas portas na internet.

## Verificação rápida

<details>
<summary>Comandos para conferir o ambiente</summary>

```powershell
# os seis contêineres no ar
docker compose ps

# páginas, processos, disco e memória do servidor
python scripts/demo.py status

# o Server pergunta ao agente quantos processos do Nginx existem
docker exec zabbix-server zabbix_get -s zabbix-nginx -k "proc.num[nginx]"

# comando fora da lista: o agente recusa (ZBX_NOTSUPPORTED)
docker exec zabbix-server zabbix_get -s zabbix-nginx -k "system.run[id]"
```

</details>

## Problemas comuns

| Mensagem ou situação | Como resolver |
|---|---|
| `can't open file ... scripts\demo.py` | O terminal está na pasta errada: entre em `zabbix-nginx` com `cd` |
| `python` não é reconhecido | Use `py` no lugar de `python`, ou reinstale marcando **Add Python to PATH** |
| `network zabbix-net not found` | Rode `docker network create zabbix-net` |
| `network with name zabbix-net already exists` | A rede já foi criada: siga em frente |
| `port is already allocated` | Outra aplicação usa a porta: veja com `docker ps` e pare com `docker stop NOME` |
| O Zabbix não abre ou o setup falha na primeira vez | O banco ainda está sendo criado: espere 1 ou 2 minutos e rode o setup de novo |
| Reiniciei o computador | Abra o Docker Desktop e rode `docker compose up -d` |
| `O Telegram recusou` | O token no `.env` está errado ou ficou o texto de exemplo |
| `Nenhuma mensagem encontrada` | Mande "oi" para o **seu bot**, não para o BotFather, e rode de novo |
| O botão **Start** da página `t.me` não funciona | Procure o bot pela busca, dentro do aplicativo do Telegram |
| O `log` não mostra a recuperação nova | Espere uns 30 segundos e rode de novo |

## Estrutura do repositório

```
zabbix-nginx/
├── docker-compose.yml        # os seis contêineres
├── .env.example              # modelo do .env (Telegram)
├── nginx/                    # servidor monitorado
│   ├── Dockerfile            # agente Zabbix + Nginx
│   ├── zabbix_agentd.conf    # comando permitido e itens de CPU e memória
│   ├── iniciar.sh            # sobe o Nginx e o agente
│   ├── metricas.sh           # lê o cgroup
│   ├── recuperar-nginx.sh    # inicia o Nginx e registra no log
│   └── site/                 # portal da ConectaTI
├── scripts/
│   ├── setup_zabbix.py       # configura o Zabbix pela API
│   ├── demo.py               # provoca e desfaz cada problema
│   └── telegram_chat_id.py   # descobre o número da conversa
├── tests/
│   ├── run_tests.py          # plano de testes
│   ├── catatau.py            # nomes, itens, triggers e gráficos
│   └── zbx.py                # acesso à API
├── apresentacao/             # slides em HTML, fontes e capturas
├── apresentacao-nginx/       # configuração do servidor dos slides
├── docs/                     # slides em PDF e PowerPoint, roteiros (um por pessoa em roteiros/)
└── README.md
```

## Fontes oficiais

| Tópico | Onde |
|---|---|
| Zabbix 6.4 | [zabbix.com/documentation/6.4](https://www.zabbix.com/documentation/6.4/en/manual) |
| Nginx | [nginx.org/en/docs](https://nginx.org/en/docs/) |
| Docker Compose | [docs.docker.com/compose](https://docs.docker.com/compose/) |
| Bots do Telegram | [core.telegram.org/bots/api](https://core.telegram.org/bots/api) |

## Limitações conhecidas

- **Erro 404:** não é detectado automaticamente; o diagnóstico é manual, o que o trabalho permite.
- **Uma tentativa de reinício:** o comando é enviado uma vez por problema.
- **Disco de teste:** fica em memória e é apagado quando o servidor reinicia.
- **Versão:** as imagens usam a etiqueta `6.4-latest`, que recebe as atualizações da série 6.4.
- **cgroup v2:** a leitura de CPU e memória depende dele, o padrão no Docker Desktop atual.
- **Segurança:** senhas padrão, sem HTTPS, feito para rodar só no próprio computador.
