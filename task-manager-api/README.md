# task-manager-api

API de Task Manager em Python/Flask, organizada em MVC.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O `seed.py` **apaga** os dados e popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo. Os usuários de exemplo têm senhas conhecidas (veja `seed.py`): use só em desenvolvimento.

Configuração por variáveis de ambiente: veja `.env.example`.

## Autenticação

`POST /login` devolve `token`. Envie `Authorization: Bearer <token>`.

| Rotas | Quem pode |
|---|---|
| `GET /`, `GET /health`, `GET /categories`, `POST /login`, `POST /users` | qualquer cliente |
| `/tasks...` | usuário autenticado (só as próprias tasks; admin vê todas) |
| `/users/<id>...`, `GET /reports/user/<id>` | o próprio usuário ou admin |
| `GET /users`, `GET /reports/summary`, escrita em `/categories` | admin |

Admin é um usuário com `role: admin` ou quem envia o `ADMIN_TOKEN`. Só admin define `role`/`active`. Para trocar a própria senha, envie `current_password`.

## Estrutura

```
app.py              entry point
src/app.py          composition root (create_app)
src/config/         configuração
src/models/         entidades
src/controllers/    regras de negócio
src/routes/         camada HTTP
src/middlewares/    autenticação e erros
src/utils/          validadores, constantes, erros
```
