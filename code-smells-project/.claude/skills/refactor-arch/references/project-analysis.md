# Análise de Projeto — Heurísticas (Fase 1)

Objetivo: em poucos minutos, descobrir **o que** é o projeto (stack, domínio) e **como** ele está organizado (arquitetura, endpoints, dados), com evidência de arquivo para cada afirmação.

## 1. Inventário de arquivos

```bash
# Arquivos-fonte (ajuste as extensões à stack encontrada)
find . -type f \( -name "*.py" -o -name "*.js" -o -name "*.ts" -o -name "*.go" -o -name "*.java" -o -name "*.rb" -o -name "*.php" -o -name "*.cs" \) \
  -not -path "*/node_modules/*" -not -path "*/.venv/*" -not -path "*/venv/*" \
  -not -path "*/__pycache__/*" -not -path "*/.git/*" -not -path "*/.claude/*" | sort
# Linhas de código
... | xargs wc -l
```

- Conte **só código-fonte** da aplicação (inclua scripts como `seed.py`; exclua lockfiles, `.http`, READMEs, bancos).
- Arquivos `__init__.py` vazios contam como arquivo, mas mencione que são vazios se isso for relevante.

## 2. Detecção de linguagem e runtime

| Evidência | Linguagem/runtime |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `*.py` | Python (versão: `python_requires`, `.python-version`, `runtime.txt`; senão "3.x") |
| `package.json` (+ `package-lock.json`/`yarn.lock`/`pnpm-lock.yaml`), `*.js`/`*.ts` | Node.js (versão: `engines.node`, `.nvmrc`); TypeScript se houver `tsconfig.json` |
| `go.mod` | Go |
| `pom.xml`, `build.gradle` | Java/Kotlin |
| `Gemfile` | Ruby |
| `composer.json` | PHP |
| `*.csproj` | C#/.NET |

## 3. Detecção de framework (e versão)

Leia a versão **do manifesto** (ex.: `flask==3.1.1`, `"express": "^4.18.2"`).

| Sinal no código | Framework |
|---|---|
| `from flask import Flask`, `Blueprint`, `@app.route`, `app.add_url_rule` | Flask |
| `from fastapi import FastAPI`, `@app.get` | FastAPI |
| `django` em deps, `urls.py`, `settings.py`, `INSTALLED_APPS` | Django |
| `require('express')` / `import express`, `app.get(`, `express.Router()` | Express |
| `@nestjs/*` em deps, decorators `@Controller` | NestJS |
| `fastify` em deps | Fastify |
| `github.com/gin-gonic/gin` | Gin |
| `spring-boot-starter-web` | Spring Boot |

Dependências relevantes para listar: ORM/driver de banco, CORS, validação (marshmallow, pydantic, joi, zod), HTTP clients, auth (jwt, bcrypt), dotenv.

## 4. Detecção de banco de dados e acesso a dados

| Sinal | Banco / estilo de acesso |
|---|---|
| `import sqlite3`, `sqlite3.connect(` | SQLite via driver cru (SQL manual) |
| `require('sqlite3')`, `new sqlite3.Database(':memory:')` | SQLite via driver cru, **em memória** (dados somem no restart) |
| `flask_sqlalchemy`, `SQLAlchemy()`, `db.Model` | ORM SQLAlchemy (URI em `SQLALCHEMY_DATABASE_URI`) |
| `psycopg2`, `pg`, `mysql`, `mysql2`, `pymongo`, `mongoose` | Postgres / MySQL / MongoDB |
| `sequelize`, `prisma`, `typeorm`, `knex` | ORM/query builder Node |

**Tabelas/entidades**: extraia de `CREATE TABLE <nome>`, `__tablename__ = '<nome>'`, `class X(db.Model)`, schemas do ORM, migrations.

## 5. Inferência de domínio

Derive o domínio dos **nomes de tabelas, entidades e rotas** (e confirme no README):

- `produtos`, `pedidos`, `itens_pedido`, `carrinho` → E-commerce
- `courses`, `enrollments`, `lessons`, `payments` + `checkout` → LMS / plataforma de cursos com checkout
- `tasks`, `categories`, `due_date`, `priority`, `status` → Task Manager / gestão de tarefas
- `accounts`, `transactions` → financeiro; `patients`, `appointments` → saúde; etc.

Descreva como: `<Tipo> API (<entidades principais em linguagem natural>)`.

## 6. Inventário de endpoints

| Framework | Padrão de busca |
|---|---|
| Flask | `grep -rn -E "@[a-z_]+\.route\(|add_url_rule\(" --include=*.py .` — o método vem de `methods=[...]` (padrão GET); para Blueprints, some o `url_prefix` |
| FastAPI | `grep -rn -E "@(app|router)\.(get|post|put|patch|delete)\(" ` |
| Express | `grep -rn -E "(app|router)\.(get|post|put|patch|delete|all)\(" --include=*.js .` — some o prefixo de `app.use('/prefix', router)` |
| Django | `path(` / `re_path(` em `urls.py` |
| Spring | `@(Get|Post|Put|Delete|Request)Mapping` |

Registre `MÉTODO path → arquivo:linha (handler)`. Atenção a **rotas com mesmo path e métodos diferentes** e à **ordem de registro** (ex.: `/tasks/search` vs `/tasks/<int:id>` — conversores tipados evitam conflito; em Express, rotas literais precisam vir antes das paramétricas).

Para cada endpoint de escrita, localize um **payload de exemplo** (arquivos `*.http`, README, testes, seeds) — ele será usado na baseline e na validação da Fase 3.

## 7. Entry point e configuração

- Python: arquivo com `if __name__ == '__main__':` / `app.run(`; ou `create_app()` (factory). Porta em `app.run(port=...)` (padrão Flask 5000).
- Node: `main`/`scripts.start` do `package.json`; `app.listen(<porta>)`.
- Configuração: procure `app.config[...]`, objetos `config = {...}`, `os.environ`, `process.env`, `.env`.

## 8. Classificação da arquitetura atual

| Classe | Sinais | Implicação para a Fase 3 |
|---|---|---|
| **Monolítica / flat** | Poucos arquivos na raiz; um arquivo concentra rotas + SQL + regra de negócio; nomes como `models.py`/`controllers.py` que **não** respeitam o papel (ex.: "models" com regra de negócio e SQL de 4 domínios) | Reestruturação completa em camadas |
| **God Class** | Uma classe/arquivo (ex.: `AppManager`) que cria o banco, faz seed, define rotas e contém regra de negócio | Quebrar por responsabilidade e por domínio |
| **Parcialmente em camadas** | Pastas `models/`, `routes/`, `services/`, `utils/` existem, mas rotas contêm regra de negócio/queries, services pouco usados, helpers não reutilizados | Preservar o que está certo; extrair controllers/services; corrigir vazamentos entre camadas |
| **Em camadas (MVC/Clean)** | Rotas finas, controllers/serviços, models/repositórios, config e error handling centralizados | Só correções pontuais |

Justifique a classe em uma frase citando a evidência (ex.: "Monolítica — 4 arquivos na raiz; `models.py` mistura SQL e regra de 4 domínios").

## 9. Checklist de saída da Fase 1

- [ ] Linguagem e framework com versão do manifesto
- [ ] Banco e estilo de acesso (driver cru vs ORM; arquivo vs memória)
- [ ] Domínio com entidades principais
- [ ] Nº de arquivos e linhas condizente com o `find`/`wc`
- [ ] Tabelas/entidades
- [ ] Entry point e porta
- [ ] Inventário completo de endpoints com `arquivo:linha`
