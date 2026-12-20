# task-manager-api

API de Task Manager em Python/Flask (Flask-SQLAlchemy + SQLite), organizada em MVC.

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # ajuste SECRET_KEY e ADMIN_TOKEN
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configurável por `HOST`/`PORT`). O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**. Bancos criados antes da refatoração guardam senhas em MD5 e precisam ser recriados com o seed.

## Estrutura

```
app.py            entry point + composition root (create_app)
config/           Settings lidas de variáveis de ambiente (.env)
database.py       extensão Flask-SQLAlchemy
models/           entidades Task, User, Category (regras intrínsecas e serialização)
controllers/      regras de negócio e consultas por domínio
routes/           Blueprints (camada HTTP)
services/         notificação por e-mail e tokens de login assinados
middlewares/      error handler central e require_admin
utils/            constantes, validadores, exceções de domínio, helpers de data
seed.py           dados de exemplo
```

## Endpoints administrativos

`DELETE /users/<id>`, `DELETE /categories/<id>`, `GET /reports/summary` e `GET /reports/user/<id>` exigem o header `X-Admin-Token: <ADMIN_TOKEN>` (ou `Authorization: Bearer <ADMIN_TOKEN>`). Sem token → 401; token inválido → 403.
