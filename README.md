# FinPilot

O repositório contém a aplicação atual em `frontend/` e `backend/` e a nova base Django em `backend_django/`. O PostgreSQL do Compose tem um volume próprio e começa apenas com as tabelas das migrations do Django.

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

Clientes JSON devem manter os cookies e enviar o token atual no cabeçalho `X-CSRFToken` em cada POST. A API retorna 403 para acesso anônimo a rotas protegidas ou falha de CSRF e 400 para credenciais inválidas. O limite local de login é de dez requisições por minuto por IP e processo, com resposta 429 ao atingir a cota.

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

## Comparação com a aplicação atual

O frontend React com Vite, TypeScript e Tailwind consulta a API Express com Prisma e SQLite para exibir o painel e cadastrar transações. O painel calcula receitas e despesas a partir dos lançamentos. Metas, planejamento e insights incluem dados demonstrativos definidos no frontend.

Para evoluir essa aplicação, os próximos passos incluem conectar as telas aos dados persistidos, testar os cálculos financeiros e fundamentar os insights nos registros do usuário.

Use dois terminais. Com as dependências Node instaladas e a configuração local do backend disponível em `backend/.env`, rode na pasta `backend`:

```powershell
npm.cmd run dev
```

Na pasta `frontend`:

```powershell
npm.cmd run dev
```

A API Express continua na porta `3001` e o Vite normalmente abre em `5173`. A aplicação atual usa seu banco SQLite e a API Django usa o PostgreSQL do Compose. Nenhum dado legado é importado por esses comandos.

## Configuração para implantação

O Compose deste passo é voltado ao desenvolvimento local. Fora dele, o Django assume `FINPILOT_ENV=production` por padrão, exige uma chave forte, hosts explícitos em `DJANGO_ALLOWED_HOSTS` e uma conexão PostgreSQL configurada por variáveis de ambiente. Esse modo desativa o debug, redireciona para HTTPS e usa cookies seguros. A configuração de um servidor de produção e da terminação TLS pertence à etapa de implantação.
