# task-manager-api

API de Task Manager em Python/Flask, organizada em camadas MVC.

## Como rodar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # ajuste SECRET_KEY / ADMIN_TOKEN
python seed.py         # popula o SQLite (instance/tasks.db); rode antes do primeiro boot
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configure `HOST`/`PORT` no `.env`). Também funciona com `flask --app app run`.

> Bancos criados pela versão anterior guardam senhas em MD5 e não autenticam mais: rode `python seed.py` de novo.

## Estrutura

```
app.py                 # entry point + composition root (create_app)
config/settings.py     # configuração via variáveis de ambiente
database.py            # instância do Flask-SQLAlchemy
models/                # User, Task, Category (persistência + regras da entidade)
controllers/           # casos de uso: tasks, users, categories, reports, auth
services/              # integrações: tokens assinados, e-mail (SMTP)
routes/                # Blueprints (camada HTTP), sem regra de negócio
middlewares/           # error handler central e autorização de admin
utils/                 # constantes, validadores, datas, exceções de domínio
seed.py                # dados de exemplo
```

## Autenticação de administrador

As rotas abaixo exigem `X-Admin-Token: <ADMIN_TOKEN>` ou `Authorization: Bearer <token>` (o token de `POST /login` de um usuário `admin` também vale):

- `DELETE /users/<id>`, `DELETE /categories/<id>`
- `GET /reports/summary`
- `PUT /users/<id>` quando o corpo altera `role` ou `active`

Sem token → 401; token inválido → 403.
