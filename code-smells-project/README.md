# code-smells-project

API de E-commerce em Python/Flask (produtos, usuários, pedidos e relatório de vendas), organizada em MVC.

## Como rodar

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
export ADMIN_TOKEN=dev-admin-token-troque-me   # necessário para /admin/* e /relatorios/vendas
.venv/bin/python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configurável por `HOST`/`PORT`). O banco SQLite (`loja.db`, configurável por `DATABASE_PATH`) é criado automaticamente no primeiro boot, com produtos e usuários de exemplo (senhas gravadas como hash; login de exemplo: `admin@loja.com` / `admin123`). As variáveis estão documentadas em `.env.example`; copie para `.env` e elas são carregadas no boot.

Rotas administrativas exigem o header `X-Admin-Token: <ADMIN_TOKEN>` (ou `Authorization: Bearer <ADMIN_TOKEN>`): sem token → 401, token errado → 403.

## Estrutura

```
app.py                  # entry point: create_app() + app.run com a config
src/
├── app.py              # composition root (create_app)
├── container.py        # monta controllers com models (conexão por request) e services
├── config/settings.py  # configuração via variáveis de ambiente
├── database.py         # conexão por request (flask.g), schema, seed e migração de senhas
├── models/             # acesso a dados por entidade (SQL parametrizado)
├── controllers/        # casos de uso e regras de negócio
├── services/           # notificações
├── views/              # Blueprints HTTP por domínio
├── middlewares/        # error handler central e require_admin
└── utils/              # constantes, erros de domínio e validadores
```
