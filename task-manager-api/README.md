# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, organizada em MVC: rotas finas (`routes/`), controllers com as regras de caso de uso (`controllers/`), models SQLAlchemy com acesso a dados e regras da entidade (`models/`), integrações (`services/`), autenticação e error handler central (`middlewares/`), configuração via ambiente (`config/`) e a composition root em `app.py` (`create_app`).

## Como rodar

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env        # gere SECRET_KEY e ADMIN_TOKEN (vazios no exemplo)
.venv/bin/python seed.py
.venv/bin/python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configure `HOST`/`PORT`/`DEBUG` no `.env`; no macOS a porta 5000 costuma estar ocupada pelo AirPlay Receiver — use, por exemplo, `PORT=5050`). O `seed.py` recria o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**.

## Autenticação

- `POST /login` com um usuário do seed (ex.: `joao@email.com` / `1234`, admin; `maria@email.com` / `abcd`) devolve `token`, assinado e com expiração (`TOKEN_MAX_AGE`).
- Envie `Authorization: Bearer <token>` nas rotas protegidas. Para automação, `ADMIN_TOKEN` (header `X-Admin-Token` ou `Authorization: Bearer`) tem acesso de administrador.
- Sem credencial → `401`; credencial sem permissão → `403`.

| Endpoints | Acesso |
|---|---|
| `GET /`, `/health`, `/tasks`, `/tasks/<id>`, `/tasks/search`, `/tasks/stats`, `/categories` | público |
| `GET /users/<id>`, `/users/<id>/tasks` | o próprio usuário ou admin |
| `GET /users` | admin |
| `POST /users` (cadastro), `POST /login` | público (`role` diferente de `user` só por admin) |
| `POST /tasks`, `PUT/DELETE /tasks/<id>` | usuário autenticado; só nas próprias tasks (admin em qualquer) |
| `PUT /users/<id>` | o próprio usuário ou admin; `role`/`active` só admin; troca de senha por não admin exige `current_password` |
| `GET /reports/user/<id>` | o próprio usuário ou admin |
| `DELETE /users/<id>`, `GET /reports/summary`, `POST/PUT/DELETE /categories` | admin |

## Notificações por e-mail

Ao atribuir uma task a um usuário, a API envia um e-mail pelo SMTP configurado (`SMTP_*`). Com `SMTP_HOST` vazio (padrão), o envio fica desativado e só é registrado no log.
