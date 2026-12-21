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

Clientes JSON devem manter os cookies e enviar o token atual no cabeçalho `X-CSRFToken` em requisições POST, PATCH e DELETE. A API retorna 403 para acesso anônimo a rotas protegidas ou falha de CSRF e 400 para credenciais inválidas. O limite local de login é de dez requisições por minuto por IP e processo, com resposta 429 ao atingir a cota.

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
| `DELETE /api/v1/transactions/<id>/` | Exclui um lançamento da sessão. Se fizer parte de uma série, remove somente esta ocorrência. Exige CSRF. |
| `GET /api/v1/dashboard/?month=AAAA-MM` | Retorna os totais do mês, até dez lançamentos recentes e o histórico mensal de receitas e despesas dos últimos seis meses até o mês selecionado. |

O simulador calcula o resultado do mês corrente após uma compra à vista. Insights compara as despesas por categoria nos dois últimos meses completos do calendário, com base nos registros do titular. A rota `GET /api/v1/insights/expenses/` retorna os períodos, os dois totais e a diferença em reais. Lançamentos antigos sem categoria aparecem como “Sem categoria”.

O Planejamento usa `GET /api/v1/planner/` para mostrar receitas, despesas e resultado dos meses com lançamentos cadastrados entre o início do próximo mês e o fim do quarto mês seguinte ao atual. Para programar um lançamento, informe uma data nesse período ao cadastrá-lo. Cada lançamento entra no mês de sua data, inclusive quando estiver marcado como fixo.

Marque **Repetir mensalmente** no cadastro e informe a data-limite para repetir uma receita ou despesa. A API `POST /api/v1/transactions/recurrences/` recebe os mesmos campos do cadastro, mais `repeat_until` e `request_id` (UUID da solicitação). Ela registra as ocorrências de uma vez, em até 120 meses de calendário, usando o dia da primeira data ou o último dia de cada mês mais curto. A data-limite é inclusiva. Reenviar o mesmo pedido com o mesmo UUID preserva a série já registrada. Cada ocorrência pode ser editada pela tela de lançamentos.

Na edição de uma ocorrência, **Gerenciar série** permite mudar o valor ou encerrar os lançamentos a partir de hoje ou de uma data futura. A revisão mostra as datas e os valores afetados antes da confirmação. Encerrar remove as ocorrências no período selecionado. A API valida o titular e os identificadores das ocorrências confirmadas, e mantém o identificador original para impedir recriação por reenvio do cadastro.

Metas são salvas por conta no PostgreSQL. Use `GET /api/v1/goals/` para listar, `POST /api/v1/goals/` para criar e `PATCH /api/v1/goals/<id>/` para atualizar. Os campos editáveis são `name`, `target` e `current`. A API calcula `remaining` e `progress` a partir do valor acumulado informado pelo usuário.

A CI também compila o frontend, executa o lint e valida o fluxo de login, lançamentos, simulação e troca de conta no Chromium contra a API e o PostgreSQL isolados daquela execução.

O backend Express em `backend/` e seu SQLite contêm a implementação anterior. A migration do Django cria uma tabela nova no PostgreSQL. Os registros do SQLite exigem importação separada.

Para importar os dados do `backend/prisma/dev.db` versionado, crie antes o usuário Django que será proprietário dos registros. Faça uma cópia do SQLite e execute a prévia e depois a importação. O comando não altera o SQLite; é seguro reexecutá-lo com o mesmo usuário e os mesmos dados. IDs existentes com conteúdo diferente interrompem a operação inteira.

```powershell
docker compose cp backend/prisma/dev.db api:/tmp/finpilot-legacy.db
docker compose exec -T api python manage.py import_legacy_sqlite /tmp/finpilot-legacy.db --username SEU_USUARIO
docker compose exec -T api python manage.py import_legacy_sqlite /tmp/finpilot-legacy.db --username SEU_USUARIO --apply
```

Para produção, substitua `docker compose` nos três comandos por `docker compose --env-file .env.production -f compose.production.yaml`. O importador traz metas e lançamentos; converte valores `Float` legados para centavos e usa o nome da categoria em cada lançamento. Cores, ícones e categorias sem lançamentos não têm equivalente no modelo atual e permanecem apenas no SQLite original. Metas com prazo são rejeitadas antes de qualquer gravação, pois o modelo Django ainda não possui esse campo.

## Acesso pelo Safari no iPhone

Para publicar em um servidor com IP público, registre um domínio e crie um registro DNS `A` apontando para esse IP. No `.env.production`, configure `FINPILOT_HOST` com o domínio, `FINPILOT_BIND_IP=0.0.0.0` e os segredos exigidos abaixo. Libere as portas TCP 80 e 443 no firewall do servidor e do provedor; o Caddy usa o domínio para obter e renovar o certificado HTTPS. Inicie a pilha com os comandos da seção **Configuração para implantação** e confira `https://SEU_DOMINIO/api/v1/health/` e o login no site.

No iPhone, abra o domínio no Safari, toque em **Compartilhar → Adicionar à Tela de Início**, selecione **Abrir como App** e toque em **Adicionar**. O manifesto e os ícones em `frontend/public/` identificam o FinPilot na tela inicial. O aplicativo precisa de conexão com o servidor para autenticação e dados; não há armazenamento offline de lançamentos.

Teste no Safari de um iPhone real o login, a navegação, o cadastro e a edição de lançamentos, a saída da conta e a reabertura pelo ícone. O teste automatizado móvel existente usa Chromium, portanto não substitui essa verificação.

Para regenerar os ícones PNG a partir de `frontend/public/app-icon.svg`, execute `npm run icons` na pasta `frontend` após `npm ci` e a instalação do Chromium do Playwright.

## Implantação piloto na Vercel

O [vercel.json](vercel.json) publica o Vite e o Django em um projeto Vercel Services, com `/api/v1/` e `/sessao/` enviados ao Django na mesma origem do frontend. A Vercel não executa o PostgreSQL nem o serviço `backup` do Compose. Para o piloto, crie um projeto PostgreSQL no Neon e use o endpoint **pooled** para as requisições do Django; use o endpoint **direct** para migrations e `pg_dump`.

1. O Neon já está ligado ao projeto `nameless-flower-24717112`, branch `production`, com Postgres e Neon Auth. `neon deploy` sincroniza `DATABASE_URL` (pooled), `DATABASE_URL_UNPOOLED`, `NEON_AUTH_BASE_URL` e `NEON_AUTH_JWKS_URL` no `.env` local. Na Vercel, importe este repositório com raiz `.` e habilite **System Environment Variables**. Configure em **Production** `FINPILOT_ENV=production`, `DJANGO_SECRET_KEY` (ao menos 50 caracteres aleatórios), `DATABASE_URL` (pooled), `NEON_AUTH_BASE_URL`, `NEON_AUTH_JWKS_URL` e `DJANGO_HSTS_SECONDS=3600`. As variáveis de sistema `VERCEL_URL`, `VERCEL_BRANCH_URL` e `VERCEL_PROJECT_PRODUCTION_URL` entram em `ALLOWED_HOSTS`.
2. As migrações Django já foram aplicadas no banco Neon de `production`. Para futuras migrações, use `DATABASE_URL_UNPOOLED` como `DATABASE_URL` no processo de migração; o tráfego normal da API usa a URL pooled. Os arquivos `.env` são ignorados pelo Git.

   ```powershell
   $line = Get-Content ../.env | Where-Object { $_ -like 'DATABASE_URL_UNPOOLED=*' } | Select-Object -First 1
   $env:DATABASE_URL = (($line -split '=',2)[1]).Trim('"')
   uv run --locked --env-file ../.env -- python manage.py migrate --noinput
   ```

3. Depois do deploy na Vercel, adicione a origem HTTPS final aos domínios confiáveis do Neon Auth com `neon neon-auth domain add https://SEU_PROJETO.vercel.app --branch production`. Confira `/api/v1/health/`, cadastro, login, lançamento e retorno à sessão após reabrir o ícone no Safari. O Auth passa por `/neondb/auth/*` no mesmo domínio via rewrite, para que os cookies funcionem no Safari. Para Preview, use outro branch Neon; não aponte Preview para o banco de Production.

O banco foi inicializado com o esquema Django, sem importar dados de outra instância. Contas antigas do Django não são automaticamente vinculadas ao Neon Auth.

O backup automático em `ops/backup` é exclusivo do Compose. Antes de usar dados financeiros que precisem ser preservados, configure um `pg_dump` periódico da conexão direct do Neon para armazenamento externo e teste a restauração. A função Django na Vercel não substitui esse processo.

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

O serviço `backup` gera um arquivo `pg_dump` em formato customizado na inicialização e a cada 24 horas. A retenção padrão é de 14 dias, configurável em `BACKUP_RETENTION_DAYS`. O diretório é definido em `FINPILOT_BACKUP_DIR`, com padrão `./backups`, ignorado pelo Git. Cada arquivo recebe um SHA-256. O serviço publica o dump após validar seu catálogo e só remove cópias vencidas após uma nova cópia bem-sucedida. Falhas são registradas no log e uma nova tentativa ocorre após cinco minutos. O healthcheck falha quando a última cópia tem mais de 26 horas.

Configure o diretório de destino em armazenamento persistente. Para proteção contra perda do servidor, configure também a replicação desse diretório para armazenamento externo. O destino e suas credenciais dependem da infraestrutura escolhida.

```powershell
docker compose --env-file .env.production -f compose.production.yaml exec -T backup python3 /opt/backup.py once
docker compose --env-file .env.production -f compose.production.yaml logs --tail 20 backup
```

A CI gera um backup com dados fictícios, restaura em um banco vazio separado e compara registros completos de usuários, lançamentos, séries, metas e sessões. A verificação também confere o SHA-256 e a remoção de uma cópia vencida. Para recuperar dados reais, use `pg_restore --exit-on-error --no-owner` em um banco vazio e valide o resultado antes de trocar a conexão da aplicação.
