# FinPilot

O frontend React em `frontend/` usa a API Django em `backend_django/` para sessões, lançamentos e painel financeiro. O PostgreSQL do Compose tem um volume próprio e começa apenas com as tabelas das migrations do Django.

## Base Django local

Na raiz do repositório, com o Docker Desktop iniciado, crie o `.env` se ainda estiver ausente. Preencha `DJANGO_SECRET_KEY` e `POSTGRES_PASSWORD` antes da primeira inicialização.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose config --quiet
docker compose up --build --wait
$apiEndpoint = docker compose port api 8000
Invoke-RestMethod "http://$apiEndpoint/api/v1/health/"
```

A API aplica as migrations na inicialização. A rota de saúde retorna `200` quando consegue executar uma consulta no PostgreSQL e `503` quando a conexão está indisponível. As rotas DRF exigem sessão por padrão e a rota de saúde é pública. O Compose publica a API apenas em loopback e o PostgreSQL fica na rede interna. Para usar outra porta local, defina `FINPILOT_API_PORT` no `.env`.

## Sessão

Abra `/sessao/` na mesma origem da API para entrar e sair com um usuário Django ativo. Para provisionar o administrador local, execute o comando interativo abaixo. A senha é solicitada no terminal.

```powershell
docker compose exec api python manage.py createsuperuser
```

| Método e rota | Comportamento |
|---|---|
| `GET /api/v1/auth/csrf/` | Entrega o cookie CSRF e o campo JSON `csrfToken`. |
| `POST /api/v1/auth/login/` | Recebe `username` e `password`. Em caso de sucesso, define o cookie de sessão e retorna um novo `csrfToken`. |
| `GET /api/v1/auth/me/` | Retorna `id` e `username` do titular da sessão. |
| `POST /api/v1/auth/logout/` | Invalida a sessão no banco e responde com HTTP 204. |

Clientes JSON devem manter os cookies e enviar o token atual no cabeçalho `X-CSRFToken` em requisições POST e PATCH. A API retorna 403 para acesso anônimo a rotas protegidas ou falha de CSRF e 400 para credenciais inválidas. O limite local de login é de dez requisições por minuto por IP e processo, com resposta 429 ao atingir a cota.

## Testes

```powershell
docker compose exec -T api python manage.py check
docker compose exec -T api python manage.py makemigrations --check --dry-run
docker compose exec -T api python manage.py test
```

O runner do Django cria um banco de testes separado no PostgreSQL. A suíte verifica o endpoint de saúde, a resposta a falhas de conexão e a persistência de credenciais com hash.

`docker compose down` interrompe a base Django e preserva o volume do PostgreSQL.

## Integração contínua

O workflow `CI Django` roda no GitHub Actions em pushes, pull requests e execuções manuais. Cada execução usa a imagem da API construída com `uv.lock`, os valores de desenvolvimento de `.env.example` e um volume exclusivo para PostgreSQL 17.

Após o healthcheck do banco, a CI executa `check`, detecta alterações de modelos que precisam de migrations com `makemigrations --check --dry-run`, aplica as migrations desde o zero e verifica pendências com `migrate --check`. A suíte completa roda em um banco de testes separado. Ao terminar, o workflow remove os containers, a rede e o volume daquela execução.

## Frontend e lançamentos

Com a API Django em execução e um usuário provisionado, abra outro terminal na pasta `frontend` e execute:

```powershell
npm.cmd ci
npm.cmd run dev
```

Abra a URL exibida pelo Vite e entre com o usuário Django. O Vite encaminha `/api/v1` para a porta indicada por `FINPILOT_API_PORT` (padrão 8000). O formulário cadastra receitas e despesas na data local e as listas exibem os lançamentos do titular da sessão.

| Método e rota | Comportamento |
|---|---|
| `POST /api/v1/transactions/` | Recebe descrição, valor decimal positivo, data e tipo (`INCOME` ou `EXPENSE`). Aceita também `fixed` e `category`. Exige CSRF. |
| `GET /api/v1/transactions/` | Lista por data decrescente, com filtro opcional `type` e paginação por `page` e `page_size`. |
| `PATCH /api/v1/transactions/<id>/` | Atualiza descrição, valor, data, categoria e indicador fixo de um lançamento da sessão. Exige CSRF. |
| `GET /api/v1/dashboard/?month=AAAA-MM` | Retorna os totais do mês, até dez lançamentos recentes e o histórico mensal de receitas e despesas dos últimos seis meses até o mês selecionado. |

O simulador calcula o resultado do mês corrente após uma compra à vista. Insights compara as despesas por categoria nos dois últimos meses completos do calendário, com base nos registros do titular. A rota `GET /api/v1/insights/expenses/` retorna os períodos, os dois totais e a diferença em reais. Lançamentos antigos sem categoria aparecem como “Sem categoria”.

O Planejamento usa `GET /api/v1/planner/` para mostrar receitas, despesas e resultado dos meses com lançamentos cadastrados entre o início do próximo mês e o fim do quarto mês seguinte ao atual. Para programar um lançamento, informe uma data nesse período ao cadastrá-lo. Cada lançamento entra no mês de sua data, inclusive quando estiver marcado como fixo.

Marque **Repetir mensalmente** no cadastro e informe a data-limite para repetir uma receita ou despesa. A API `POST /api/v1/transactions/recurrences/` recebe os mesmos campos do cadastro, mais `repeat_until` e `request_id` (UUID da solicitação). Ela registra as ocorrências de uma vez, em até 120 meses de calendário, usando o dia da primeira data ou o último dia de cada mês mais curto. A data-limite é inclusiva. Reenviar o mesmo pedido com o mesmo UUID preserva a série já registrada. Cada ocorrência pode ser editada pela tela de lançamentos.

Metas são salvas por conta no PostgreSQL. Use `GET /api/v1/goals/` para listar, `POST /api/v1/goals/` para criar e `PATCH /api/v1/goals/<id>/` para atualizar. Os campos editáveis são `name`, `target` e `current`. A API calcula `remaining` e `progress` a partir do valor acumulado informado pelo usuário.

A CI também compila o frontend, executa o lint e valida o fluxo de login, lançamentos, simulação e troca de conta no Chromium contra a API e o PostgreSQL isolados daquela execução.

O backend Express em `backend/` e seu SQLite contêm a implementação anterior. A migration do Django cria uma tabela nova no PostgreSQL. Os registros do SQLite exigem importação separada.

## Configuração para implantação

O arquivo [compose.production.yaml](compose.production.yaml) executa o frontend compilado em Caddy, o Django em Gunicorn e o PostgreSQL em uma rede interna. Caddy serve o site e a API na mesma origem por HTTPS. Apenas Caddy publica portas. A instância de produção usa seu próprio volume de banco.

Copie `.env.production.example` para `.env.production` e preencha `DJANGO_SECRET_KEY` (ao menos 50 caracteres aleatórios) e `POSTGRES_PASSWORD`. Os valores de exemplo deixam o serviço em loopback com um certificado emitido pela CA local do Caddy. Para acesso fora do servidor, configure `FINPILOT_HOST` com o domínio e `FINPILOT_BIND_IP` com o endereço da interface autorizada. O Caddy pode obter um certificado público quando o DNS aponta para o servidor e o emissor consegue alcançar a porta de validação.

```powershell
docker compose --env-file .env.production -f compose.production.yaml config --quiet
docker compose --env-file .env.production -f compose.production.yaml up -d --build --wait
docker compose --env-file .env.production -f compose.production.yaml exec -T api python manage.py check --deploy
docker compose --env-file .env.production -f compose.production.yaml exec api python manage.py createsuperuser
```

O HSTS dura uma hora e vale para o domínio configurado. Os avisos `security.W005` e `security.W021` correspondem à política de subdomínios e à lista de preload de navegadores.

Para verificar a recuperação do PostgreSQL, gere um arquivo em formato customizado com `pg_dump -Fc` e use `pg_restore --exit-on-error` em um banco vazio e separado. Compare com a origem a quantidade de lançamentos, o total dos valores, o número de ocorrências vinculadas a séries e a quantidade de metas. Guarde o arquivo de backup fora do repositório, em armazenamento com acesso restrito.
