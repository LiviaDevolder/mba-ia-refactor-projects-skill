# code-smells-project

API de E-commerce em Python/Flask (produtos, usuários, pedidos e relatório de vendas), organizada em MVC.

## Como rodar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
export ADMIN_TOKEN=um-token-de-dev   # necessário para /admin/* e /relatorios/vendas
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configurável por `HOST`/`PORT`). O banco SQLite (`DATABASE_PATH`, padrão `loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo (senhas gravadas como hash; ex.: `joao@email.com` / `123456`). Todas as variáveis estão documentadas em `.env.example`.

> No macOS a porta 5000 costuma estar ocupada pelo AirPlay Receiver; use `PORT=5051 python app.py`.

### Rotas administrativas

`POST /admin/reset-db`, `POST /admin/query` (apenas um único `SELECT`) e `GET /relatorios/vendas` exigem o header `X-Admin-Token: <ADMIN_TOKEN>` (ou `Authorization: Bearer <ADMIN_TOKEN>`). Sem token → 401; token errado → 403.

## Estrutura

```
app.py                      # entry point: create_app() + app.run(config)
src/
├── app.py                  # composition root (create_app)
├── config/settings.py      # variáveis de ambiente
├── database.py             # conexão por request, schema, seed
├── models/                 # acesso a dados (SQL parametrizado)
├── controllers/            # casos de uso e regras de negócio
├── services/               # notificações
├── views/                  # Blueprints (camada HTTP)
├── middlewares/            # error handler central, require_admin
└── utils/                  # constantes, exceções, validadores
```
