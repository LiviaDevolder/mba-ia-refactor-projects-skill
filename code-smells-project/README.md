# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
SEED_DATABASE=true python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado no primeiro boot com produtos de exemplo. `SEED_DATABASE=true` cria também os usuários de exemplo (só para desenvolvimento).

No macOS a porta 5000 costuma estar ocupada pelo AirPlay: use `PORT=5055`.

## Configuração

Variáveis de ambiente, documentadas em `.env.example`: `SECRET_KEY`, `ADMIN_TOKEN`, `DEBUG`, `HOST`, `PORT`, `DATABASE_PATH`, `CORS_ORIGINS`, `SEED_DATABASE`, `TOKEN_MAX_AGE`.

## Autenticação

`POST /login` devolve `token`; envie `Authorization: Bearer <token>`.

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `GET /produtos*`, `POST /usuarios`, `POST /login` |
| Próprio usuário ou admin | `GET /usuarios/<id>`, `POST /pedidos`, `GET /pedidos` (não admin vê só os próprios), `GET /pedidos/usuario/<id>` |
| Admin | `POST/PUT/DELETE /produtos`, `GET /usuarios`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /admin/reset-db` |

## Estrutura

```
app.py            entry point
src/app.py        composition root
src/config/       configuração via ambiente
src/database.py   conexão por request, schema, migração e seed
src/models/       acesso a dados
src/controllers/  casos de uso e regras
src/views/        rotas HTTP
src/services/     notificações e token
src/middlewares/  autenticação e erros
src/utils/        validação, constantes, exceções
```

Um `loja.db` criado pela versão anterior é migrado no boot (senhas viram hash, FKs são adicionadas). Ele mantém os usuários que já tinha, inclusive o admin de exemplo com senha conhecida: troque-o antes de expor a API.
