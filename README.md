# Zabbix + Nginx: portal monitorado com recuperação automática

Trabalho de **Administração e Gerência de Redes** (Trabalho Zabbix, G2).
**Grupo Catatau e amigos** · cenário: portal interno da ConectaTI com Nginx.

Integrantes: Lucas Leal, Samuel Matsukami, David Chaves, Carlos Eduardo e Jonas Gabriel.

**Índice:** [Instalar](#1-instalar) · [Telegram](#2-telegram) · [Demonstração](#3-demonstração) · [Onde mostrar no Zabbix](#4-onde-mostrar-no-zabbix) · [Apresentação](#5-apresentação) · [Testes](#6-testes) · [Problemas comuns](#7-problemas-comuns) · [Como funciona](#8-como-funciona)

## 1. Instalar

### Antes de começar

Instale no computador:

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (deixe **aberto**)
- [Python 3](https://www.python.org/downloads/) (marque **Add Python to PATH**)
- [Git](https://git-scm.com/downloads) (ou baixe o projeto em **Code → Download ZIP** e extraia)

### Baixar e subir

No **PowerShell**, um comando por vez:

```powershell
git clone https://github.com/jonasssgabriel/zabbix-nginx.git
```

```powershell
cd zabbix-nginx
```

```powershell
docker network create zabbix-net
```

```powershell
docker compose up -d --build
```

Na primeira vez o Docker baixa as imagens e pode demorar alguns minutos.

> **Todos os comandos deste guia são rodados dentro da pasta `zabbix-nginx`.** Se abrir um terminal novo, entre nela com `cd` antes.

### Configurar o Zabbix

Espere cerca de 1 minuto e rode:

```powershell
python scripts/setup_zabbix.py
```

No final aparece **"Pronto"**. O script cria o template, o host, os alertas, os gráficos e o painel, e pode ser rodado de novo sem duplicar nada.

Para conferir se está tudo certo:

```powershell
docker compose ps
```

Devem aparecer **6 containers** ligados.

| Endereço | O que é |
|---|---|
| <http://localhost:8082> | **apresentação** (slides) |
| <http://localhost:8080> | Zabbix Web (usuário `Admin`, senha `zabbix`) |
| <http://localhost:8081> | portal monitorado (Nginx) |
| <http://localhost:8081/orientacoes.html> | página de orientações |

### Como deve ficar

| Portal monitorado | Painel no Zabbix |
|---|---|
| ![Página inicial do portal](apresentacao/img/portal-inicio.png) | ![Painel do grupo](apresentacao/img/zbx-painel.png) |

## 2. Telegram

Cada pessoa usa o **próprio bot**, no próprio computador.

> ⚠️ **O token é uma senha.** Não mande print, não cole em chat e não coloque no GitHub. Se ele vazar, envie `/revoke` ao @BotFather e use o novo.

1. No Telegram, abra o **@BotFather** e envie `/newbot`.
2. Escolha um nome e um *username* terminado em `bot`. Copie o **token** que ele responder.
3. Crie o seu arquivo `.env` (só na primeira vez, para não apagar o que já preencheu):

   ```powershell
   cp .env.example .env
   ```

   ```powershell
   notepad .env
   ```

4. Cole o token logo depois de `TELEGRAM_BOT_TOKEN=`, sem espaços nem aspas, e salve.
5. No Telegram, busque o **seu bot**, aperte **Iniciar** e mande **oi**. Ele não responde: é normal, ele só envia alertas.
6. Descubra o número da conversa:

   ```powershell
   python scripts/telegram_chat_id.py
   ```

7. Abra o `.env` de novo, coloque o número depois de `TELEGRAM_CHAT_ID=` e salve.
8. Configure o Zabbix outra vez e teste:

   ```powershell
   python scripts/setup_zabbix.py
   ```

   ```powershell
   python tests/run_tests.py --so 10 --so 11
   ```

Deve chegar uma mensagem de teste no Telegram. O arquivo `.env` **não vai para o GitHub**.

## 3. Demonstração

Antes de começar, confira o ambiente:

```powershell
python scripts/demo.py status
```

As duas páginas devem responder **HTTP 200**.

### Nginx parado e recuperação automática (tarefa 6)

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

### Erro 404 na página de orientações (problema do grupo)

**Simular** e atualizar a [página de orientações](http://localhost:8081/orientacoes.html) no navegador:

```powershell
python scripts/demo.py erro404
```

**Identificar:** o Nginx está rodando, mas o log mostra `No such file or directory`, e o arquivo está com o nome errado (`orientacao.html`).

```powershell
python scripts/demo.py diagnostico
```

**Corrigir** e atualizar a página de novo:

```powershell
python scripts/demo.py corrigir
```

### Disco, CPU e memória (tarefas 3, 4 e 5)

| Comando | O que faz | O que deve aparecer |
|---|---|---|
| `python scripts/demo.py disco 55` | disco a 55% | alerta **Alta** |
| `python scripts/demo.py disco 65` | disco a 65% | alerta **Desastre** |
| `python scripts/demo.py cpu` | ocupa a CPU por 150 s | alerta depois de 1 minuto |
| `python scripts/demo.py memoria` | ocupa 200 MB | alerta depois de 1 minuto |
| `python scripts/demo.py limpar` | desfaz tudo | alertas resolvidos |

O alerta de CPU se resolve sozinho. Os de disco e memória se resolvem com o `limpar`.

> Terminou o ensaio? Rode `python scripts/demo.py limpar`.

## 4. Onde mostrar no Zabbix

Entre em <http://localhost:8080> (`Admin` / `zabbix`).

| O que mostrar | Caminho no menu |
|---|---|
| Painel pronto | **Dashboards → Catatau e amigos - Nginx** |
| Template do grupo (tarefa 1) | **Data collection → Templates** |
| Host monitorado (tarefa 1) | **Data collection → Hosts** |
| Valores coletados | **Monitoring → Latest data** |
| Problemas abertos | **Monitoring → Problems** |
| Histórico de problemas | **Monitoring → Problems**, opção **History** |
| Ações do Telegram e do reinício (tarefas 2 e 6) | **Alerts → Actions → Trigger actions** |
| Script de reinício | **Alerts → Scripts** |

**Histórico de problemas:** cada alerta abre e depois fica resolvido.

![Histórico de problemas](apresentacao/img/3-problemas.png)

**Ações:** Telegram e reinício do Nginx.

![Ações no Zabbix](apresentacao/img/zbx-acoes.png)

## 5. Apresentação

Os slides abrem em <http://localhost:8082>. Teclas: **← →** passam, **F** tela cheia, **M** menu, **N** notas de fala.

| Quem | Slides | Assunto |
|---|---|---|
| Lucas Leal | 1 a 3 | abertura, cenário e Nginx |
| Samuel Matsukami | 4 a 6 | arquitetura, componentes e template |
| David Chaves | 7 e 8 | disco, CPU e memória |
| Carlos Eduardo | 9 e 10 | recuperação automática e Telegram |
| Jonas Gabriel | 11 a 15 | demonstração, erro 404, testes e conclusão |
| Todos | 16 | encerramento |

Documentos em [docs/](docs/):

- [Roteiro de fala](docs/Roteiro_Catatau_e_amigos.pdf): o que cada um diz
- [Slides em PDF](docs/Apresentacao_Zabbix_Nginx.pdf) e [em PowerPoint](docs/Apresentacao_Zabbix_Nginx.pptx): cópia caso o computador falhe

### Checklist do dia

- [ ] Docker Desktop aberto
- [ ] `docker compose up -d` e 6 containers ligados
- [ ] `python scripts/demo.py limpar`
- [ ] `python tests/run_tests.py` sem falhas
- [ ] Zabbix aberto e logado, slides abertos, Telegram aberto na conversa do bot

## 6. Testes

```powershell
python tests/run_tests.py
```

Confere a configuração (testes 1 a 11).

```powershell
python tests/run_tests.py --cenarios
```

Inclui os testes 12 a 16, que provocam cada problema de verdade, esperam o Zabbix reagir e desfazem (cerca de 5 minutos). Sem o `.env` preenchido, os testes de Telegram aparecem como `PULOU`.

## 7. Problemas comuns

| Mensagem ou situação | Como resolver |
|---|---|
| `can't open file ... scripts\demo.py` | o terminal está na pasta errada: entre em `zabbix-nginx` com `cd` |
| `python` não é reconhecido | use `py` no lugar de `python`, ou reinstale marcando **Add Python to PATH** |
| `network zabbix-net not found` | rode `docker network create zabbix-net` |
| `network with name zabbix-net already exists` | a rede já foi criada: siga em frente |
| `port is already allocated` | outra aplicação usa a porta 8080, 8081, 8082 ou 10051: veja com `docker ps` e pare com `docker stop NOME` |
| o Zabbix não abre ou o setup falha na primeira vez | o banco ainda está sendo criado: espere 1 ou 2 minutos e rode o setup de novo |
| reiniciei o computador | abra o Docker Desktop e rode `docker compose up -d` |
| `O Telegram recusou` | o token no `.env` está errado ou ficou o texto de exemplo |
| `Nenhuma mensagem encontrada` | mande "oi" para o **seu bot** (não para o BotFather) e rode de novo |
| o botão **Start** da página `t.me` não funciona | procure o bot pela busca, dentro do aplicativo do Telegram |
| o `log` não mostra a recuperação nova | espere uns 30 segundos e rode de novo |

## 8. Como funciona

### O que o trabalho pede e onde está

| Tarefa | O que foi feito |
|---|---|
| 1. Template e host | template `Catatau e amigos - Nginx` (10 itens, 5 triggers, 3 gráficos) em um host separado do Zabbix Server |
| 2. Telegram | ação para todas as triggers do host, com mensagem de problema e de resolvido |
| 3. Disco | espaço total, usado e livre; **Alta** entre 50% e 60%; **Desastre** acima de 60% |
| 4. CPU | utilização; **Alta** acima de 30% por 1 minuto |
| 5. Memória | total, livre e utilização; **Alta** acima de 30% por 1 minuto |
| 6. Serviço | processos do Nginx; **Desastre** se parar; o Zabbix manda o agente iniciar o serviço |
| Problema do grupo | página de orientações com **erro 404** e o Nginx rodando: simular, identificar e corrigir |

### Arquitetura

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

### Arquivos

```text
zabbix-nginx/
├── docker-compose.yml
├── nginx/              servidor monitorado: Dockerfile, agente, portal e scripts
├── scripts/            setup do Zabbix, demonstração e chat do Telegram
├── tests/              plano de testes e nomes do template
├── apresentacao/       slides em HTML
└── docs/               documentos da entrega
```

### Parar

```powershell
docker compose down
```

Para apagar também o banco do Zabbix e começar do zero: `docker compose down -v`.

> Ambiente de laboratório: as senhas são as padrão. Não exponha estas portas na internet.
