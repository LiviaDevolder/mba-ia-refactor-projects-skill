# Playbook de Refatoração (Fase 3)

Transformações concretas, cada uma ligada aos anti-patterns do catálogo. Os exemplos mostram Python/Flask e Node/Express. Para outra stack, aplique o mesmo princípio no idioma da linguagem.

| ID | Transformação | Resolve |
|---|---|---|
| P-01 | Extrair configuração e segredos para módulo de config + env | AP-01, AP-12 |
| P-02 | Parametrizar queries SQL | AP-02 |
| P-03 | Quebrar God Class/File em Model + Controller + View por domínio | AP-03 |
| P-04 | Extrair regra de negócio da rota para controller/service com DI | AP-07, AP-09 |
| P-05 | Hash de senha forte | AP-05 |
| P-06 | Serialização segura (remover campos sensíveis) e logs sem dados sensíveis | AP-06 |
| P-07 | Error handling centralizado com exceções de domínio | AP-15 |
| P-08 | Eliminar N+1 com JOIN / agregação / eager loading | AP-13 |
| P-09 | Callback hell → async/await | AP-17 |
| P-10 | Validação centralizada | AP-14 |
| P-11 | Substituir APIs deprecated | AP-16 |
| P-12 | Constantes nomeadas e remoção de duplicação | AP-18, AP-19 |
| P-13 | Remoção de rotas que executam código do cliente; autenticação e autorização: admin, dono do recurso, troca de senha e de privilégio | AP-04, AP-11 |
| P-14 | Transação para escrita multi-etapa e exclusão com dependentes | AP-10 |
| P-15 | Logging estruturado, nomes claros, remoção de código morto | AP-20, AP-21, AP-22 |
| P-16 | Remover estado global mutável (composition root + injeção) | AP-08 |
| P-17 | Isolar simulações de segurança (gateway de pagamento, token) com falha fechada | AP-11 |

---

## P-01 — Configuração e segredos via ambiente

**Antes (Python)**
```python
app = Flask(__name__)
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
...
app.run(host="0.0.0.0", port=5000, debug=True)
```
**Depois**
```python
# src/config/settings.py
import os, secrets

class Settings:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)  # sem segredo literal
    DEBUG = os.environ.get("DEBUG", "false").lower() == "true"
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))           # default = porta original
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN")           # None => rotas admin negam acesso
    CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]  # vazio => nenhuma

# app.py (entry point)
from src.app import create_app
app = create_app()
if __name__ == "__main__":
    s = app.config["SETTINGS"]
    app.run(host=s.HOST, port=s.PORT, debug=s.DEBUG)
```
**Node**
```js
// antes: const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_...", port: 3000 };
// depois: src/config/index.js
module.exports = Object.freeze({
  port: Number(process.env.PORT) || 3000,
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  adminToken: process.env.ADMIN_TOKEN || '',
});
```
Crie `.env.example` com todas as chaves. Segredos e tokens ficam **vazios**, com o comando para gerar (`mvc-guidelines.md` §3.1); as demais trazem o valor de desenvolvimento. Se usar `python-dotenv`/`dotenv` já presente nas deps, carregue o `.env` na config.

## P-02 — Queries parametrizadas

**Antes**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
query += " AND (nome LIKE '%" + termo + "%')"
```
**Depois**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))
clauses, params = ["1=1"], []
if termo:
    clauses.append("(nome LIKE ? OR descricao LIKE ?)")
    params += [f"%{termo}%", f"%{termo}%"]
cursor.execute(f"SELECT * FROM produtos WHERE {' AND '.join(clauses)}", params)  # só placeholders interpolados
```
**Node**
```js
// antes: db.get(`SELECT * FROM users WHERE email = '${email}'`)
await db.get('SELECT * FROM users WHERE email = ?', [email]);
```

## P-03 — Quebrar God Class / God File

**Antes** — um arquivo com conexão, seed, rotas e regras:
```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  initDb() { /* CREATE TABLE + INSERT seed */ }
  setupRoutes(app) {
    app.post('/api/checkout', (req, res) => { /* validação + SQL + pagamento + log */ });
    app.get('/api/admin/financial-report', (req, res) => { /* SQL em loop */ });
  }
}
```
**Depois** — uma responsabilidade por módulo:
```
src/database/connection.js      → abre o banco (wrapper Promise)
src/database/schema.js          → CREATE TABLE + seed
src/models/courseModel.js       → findActiveById(id)
src/models/userModel.js         → findByEmail, create, remove (exclusão conforme mvc-guidelines §3.2)
src/services/paymentGateway.js  → charge(card, amount)
src/controllers/checkoutController.js → checkout({ name, email, password, courseId, card })
src/routes/checkoutRoutes.js    → router.post('/api/checkout', ...)
src/app.js                      → composition root
```
Em Python, o mesmo: `models.py` gigante → `src/models/produto_model.py`, `usuario_model.py`, `pedido_model.py`; regras (descontos, validação) → `src/controllers/*_controller.py`; `add_url_rule` → `src/views/*_routes.py` (Blueprints).

## P-04 — Regra de negócio fora da rota (controller/service com DI)

**Antes**
```python
@task_bp.route('/tasks', methods=['POST'])
def create_task():
    data = request.get_json()
    if len(data['title']) < 3: return jsonify({'error': 'Título muito curto'}), 400
    user = User.query.get(data['user_id'])
    ...
    db.session.add(task); db.session.commit()
    return jsonify(task.to_dict()), 201
```
**Depois**
```python
# src/controllers/task_controller.py
class TaskController:
    def __init__(self, session):
        self.session = session

    def create(self, payload: dict) -> Task:
        data = validate_task_payload(payload, partial=False)   # P-10, lança ValidationError
        if data.get("user_id") and not self.session.get(User, data["user_id"]):
            raise NotFoundError("Usuário não encontrado")
        task = Task(**data)
        self.session.add(task)
        self.session.commit()
        return task

# src/routes/task_routes.py  (View: só HTTP)
@task_bp.post("/tasks")
def create_task():
    task = controller().create(request.get_json(silent=True))
    return jsonify(task.to_dict()), 201
```
Efeitos colaterais (e-mail/SMS/push) vão para um service injetado no controller (`NotificationService.order_created(order)`), nunca `print` no controller.

## P-05 — Hash de senha forte

**Antes**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
```
```js
function badCrypto(pwd) { let h = ""; for (...) h += Buffer.from(pwd).toString('base64').substring(0, 2); return h.substring(0, 10); }
```
**Depois (Python)**
```python
from werkzeug.security import generate_password_hash, check_password_hash  # Werkzeug já vem com Flask

def set_password(self, raw): self.password = generate_password_hash(raw)
def check_password(self, raw): return check_password_hash(self.password, raw)
```
Login com SQL cru: buscar por e-mail (parametrizado) e só então `check_password_hash(row["senha"], senha)` — nunca comparar senha no `WHERE`.

**Depois (Node, sem dependências novas)**
```js
const crypto = require('crypto');
function hashPassword(raw) {
  const salt = crypto.randomBytes(16).toString('hex');
  const hash = crypto.scryptSync(raw, salt, 64).toString('hex');
  return `${salt}:${hash}`;
}
function verifyPassword(raw, stored) {
  const [salt, hash] = stored.split(':');
  const candidate = crypto.scryptSync(raw, salt, 64);
  return crypto.timingSafeEqual(Buffer.from(hash, 'hex'), candidate);
}
```
Seeds: grave `hash_password('<mesma senha de exemplo>')` para que o login de exemplo continue funcionando.

Migração de banco existente: converta **só** o que ainda não é hash (no Werkzeug, valores sem o prefixo `scrypt:` ou `pbkdf2:`). Aplicar hash sobre hash inutiliza todos os logins, sem volta. Inclua contas sem e-mail e não deixe dois e-mails que só diferem por maiúsculas derrubarem o boot.

## P-06 — Serialização segura e logs sem dados sensíveis

**Antes**
```python
def to_dict(self):
    return {'id': self.id, 'email': self.email, 'password': self.password}
```
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
**Depois**
```python
def to_dict(self):
    return {'id': self.id, 'name': self.name, 'email': self.email, 'role': self.role}
```
```js
logger.info('Processando pagamento', { last4: card.slice(-4) });
```
Endpoints de health devolvem só status/contagens — nunca `secret_key`, caminho de banco ou flag de debug.

## P-07 — Error handling centralizado

**Antes** (repetido em todo handler)
```python
try:
    ...
except Exception as e:
    return jsonify({"erro": str(e)}), 500
```
**Depois**
```python
# src/utils/errors.py
class AppError(Exception):
    status = 400
    def __init__(self, message, status=None):
        super().__init__(message); self.message = message
        if status: self.status = status
class ValidationError(AppError): status = 400
class NotFoundError(AppError): status = 404
class ConflictError(AppError): status = 409
class UnauthorizedError(AppError): status = 401
class ForbiddenError(AppError): status = 403

# src/middlewares/error_handler.py
def register_error_handlers(app, error_key="erro"):          # mantenha a chave que o projeto usava
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({error_key: err.message, "sucesso": False}), err.status
    @app.errorhandler(HTTPException)                         # werkzeug.exceptions: 404, 405, 413, 415... mantêm o status
    def handle_http(err):
        messages = {400: "Requisição inválida", 404: "Recurso não encontrado", 405: "Método não permitido",
                    413: "Requisição grande demais", 415: "Envie o corpo como application/json"}   # no idioma da API
        message = messages.get(err.code, "Requisição não atendida")
        return jsonify({error_key: message}), err.code
    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Erro inesperado")
        return jsonify({error_key: "Erro interno do servidor"}), 500
```
**Node**
```js
// src/middlewares/errorHandler.js
module.exports = (err, req, res, next) => {
  const status = err.status || 500;
  if (status >= 500) console.error(err);
  // erros do parser (400/413/415) trazem texto em inglês do framework: troque por mensagem no idioma da API
  res.status(status).send(status >= 500 ? 'Erro interno' : (PARSER_MESSAGES[err.type] || err.message)); // mesmo formato (texto/JSON) que o endpoint já usava
};
// src/utils/asyncHandler.js
module.exports = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
```
Atenção: preserve o formato de erro original de cada endpoint (texto puro vs JSON, chave `erro` vs `error`).

## P-08 — Eliminar N+1

**Antes**
```python
for row in pedidos:
    cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in cursor2.fetchall():
        cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
**Depois** (1 query com JOIN, agrupada em memória)
```python
rows = db.execute("""
    SELECT p.id AS pedido_id, i.produto_id, i.quantidade, i.preco_unitario,
           COALESCE(pr.nome, 'Desconhecido') AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE (? IS NULL OR p.usuario_id = ?)
    ORDER BY p.id
""", (usuario_id, usuario_id)).fetchall()
```
**ORM (SQLAlchemy)**
```python
# antes: for t in Task.query.all(): User.query.get(t.user_id) ...
tasks = db.session.execute(
    db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
).scalars().all()
# contagens: um GROUP BY em vez de N .count()
counts = dict(db.session.execute(
    db.select(Task.category_id, db.func.count()).group_by(Task.category_id)).all())
```
**Node**
```js
// antes: courses.forEach(c => db.all('SELECT * FROM enrollments WHERE course_id = ?', ...))
const rows = await db.all(`
  SELECT c.id, c.title, u.name AS student, p.amount, p.status
  FROM courses c
  LEFT JOIN enrollments e ON e.course_id = c.id
  LEFT JOIN users u ON u.id = e.user_id
  LEFT JOIN payments p ON p.enrollment_id = e.id`);
```

## P-09 — Callback hell → async/await

**Antes**
```js
db.get(sqlA, [a], (err, course) => {
  db.get(sqlB, [b], (err, user) => {
    db.run(sqlC, [c], function (err) {
      self.db.run(sqlD, [this.lastID], function (err) { res.json(...); });
    });
  });
});
```
**Depois**
```js
// src/database/connection.js — wrapper Promise sobre o driver de callbacks
const run = (sql, params = []) => new Promise((resolve, reject) =>
  db.run(sql, params, function (err) { err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); }));
const get = (sql, params = []) => new Promise((resolve, reject) =>
  db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row))));
const all = (sql, params = []) => new Promise((resolve, reject) =>
  db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows))));

// controller
async checkout(input) {
  const course = await this.courses.findActiveById(input.courseId);
  if (!course) throw new NotFoundError('Curso não encontrado');
  const userId = await this.users.findOrCreate(input);
  const enrollmentId = await this.enrollments.enrollWithPayment(userId, course, status);
  return { msg: 'Sucesso', enrollment_id: enrollmentId };
}
```

## P-10 — Validação centralizada

**Antes** (duplicada em create e update, e quebra com body vazio)
```python
dados = request.get_json()
email = dados.get("email", "")            # AttributeError se body vazio → 500
if data['priority'] < 1 or data['priority'] > 5: ...   # TypeError se string → 500
```
**Depois**
```python
# src/utils/validators.py
VALID_STATUSES = ("pending", "in_progress", "done", "cancelled")

def require_json(payload):
    if not isinstance(payload, dict) or not payload:
        raise ValidationError("Dados inválidos")
    return payload

def validate_priority(value):
    try:
        p = int(value)
    except (TypeError, ValueError):
        raise ValidationError("Prioridade inválida")
    if not MIN_PRIORITY <= p <= MAX_PRIORITY:
        raise ValidationError("Prioridade deve ser entre 1 e 5")
    return p
```
Limites: inteiros vindos do cliente cabem na coluna (SQLite: até `2**63 - 1`; acima disso, id → 404 e campo → 400); `float` só se `math.isfinite`; texto nunca aceita `dict`/`list`.

Todo número tem também **mínimo e máximo de domínio** (`0 <= preco <= MAX_PRECO`), não só finitude: `1e308` é finito e vira `Infinity` na primeira multiplicação. Antes de serializar um total calculado, ele precisa ser finito.

Corpo hostil: limite o tamanho (Flask `MAX_CONTENT_LENGTH`; Express `express.json({ limit })`) e trate o aninhamento profundo:

```python
def read_json():                      # único ponto que lê o corpo
    try:
        return require_json(request.get_json())
    except RecursionError:            # 100 mil "[" estouram o parser → 500 sem isto
        raise ValidationError("JSON inválido")
```

Create e update chamam o mesmo validador (`partial=True` no update). Se o projeto já tem um helper de validação não usado (ex.: `process_task_data`), **reaproveite-o** no controller.

## P-11 — Substituir APIs deprecated

```python
# antes
from datetime import datetime
created_at = db.Column(db.DateTime, default=datetime.utcnow)
user = User.query.get(user_id)
if type(tags) == list: ...

# depois
from datetime import datetime, timezone
def utcnow():                       # naive UTC para manter compatível com colunas DateTime existentes
    return datetime.now(timezone.utc).replace(tzinfo=None)
created_at = db.Column(db.DateTime, default=utcnow)
user = db.session.get(User, user_id)
if isinstance(tags, list): ...
```
```js
// antes
const b = new Buffer(pwd); const u = url.parse(req.url); var x = 1;
// depois
const b = Buffer.from(pwd); const u = new URL(req.url, 'http://localhost'); const x = 1;
```
Depois de trocar, rode o app/seed e confirme que não há mais `DeprecationWarning`.

## P-12 — Constantes nomeadas e remoção de duplicação

**Antes**
```python
if faturamento > 10000: desconto = faturamento * 0.1
elif faturamento > 5000: desconto = faturamento * 0.05
...
if t.due_date and t.due_date < datetime.utcnow() and t.status not in ('done', 'cancelled'):  # copiado em 5 rotas
```
**Depois**
```python
# src/utils/constants.py
DISCOUNT_TIERS = ((10_000, 0.10), (5_000, 0.05), (1_000, 0.02))   # (faturamento mínimo exclusivo, taxa)

def discount_for(revenue):
    return next((revenue * rate for floor, rate in DISCOUNT_TIERS if revenue > floor), 0)

# src/models/task.py — regra no model, usada por todos
FINAL_STATUSES = ("done", "cancelled")
def is_overdue(self, now=None):
    now = now or utcnow()
    return bool(self.due_date and self.due_date < now and self.status not in FINAL_STATUSES)
```

## P-13 — Autenticação e autorização (admin, dono do recurso, senha e privilégio)

**Primeiro, remova o que não se protege.** Rota que executa SQL, comando ou código do request é **apagada**, não autenticada: `POST /admin/query` → 404 para todos, inclusive admin. Limitar a um `SELECT` não resolve, porque `SELECT senha FROM usuarios` continua funcionando. Detalhes em `mvc-guidelines.md` §3.4.

**Antes**
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json()["sql"])     # SQL arbitrário, sem auth
```
```python
return jsonify({'token': 'fake-jwt-token-' + str(user.id)})
```
**Depois**
```python
# src/middlewares/auth.py
from functools import wraps
import hmac

def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = current_app.config["SETTINGS"].ADMIN_TOKEN
        provided = request.headers.get("X-Admin-Token") or \
                   request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        if not provided:
            raise UnauthorizedError("Autenticação de administrador requerida")
        if not expected or not hmac.compare_digest(provided.encode(), expected.encode()):
            raise ForbiddenError("Acesso negado")
        return fn(*args, **kwargs)
    return wrapper

# /admin/query NÃO existe mais: rota, controller, model e conexão de apoio foram apagados (mvc-guidelines.md §3.4).
# require_admin protege só operações administrativas fixas:
@admin_bp.post("/admin/reset-db")
@require_admin
def resetar_banco():
    return jsonify(admin_controller.reset_database())

# token assinado (itsdangerous vem com Flask)
from itsdangerous import URLSafeTimedSerializer
token = URLSafeTimedSerializer(settings.SECRET_KEY, salt="auth").dumps({"user_id": user.id})
```

**Usuário autenticado, dono do recurso e troca de senha/privilégio** (`mvc-guidelines.md` §3.1)

Antes: `PUT /users/<id>` público aceita `{"password": "x"}` ou `{"role": "admin"}` de qualquer cliente.

```python
# src/middlewares/auth.py (esboço: tokens, settings, admin_token_ok e Actor vêm da composition root)
def current_user():
    """Usuário do token Bearer, ou None. Token inválido/expirado → 401."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        data = tokens.loads(header.removeprefix("Bearer ").strip(), max_age=settings.TOKEN_MAX_AGE)
    except BadSignature:                      # inclui SignatureExpired
        raise UnauthorizedError("Token inválido ou expirado")
    user = db.session.get(User, data["user_id"])
    if user is None:
        raise UnauthorizedError("Token inválido ou expirado")
    if not user.active:
        raise ForbiddenError("Usuário inativo")
    return user

def require_user(fn):                         # injeta o usuário autenticado
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None and not admin_token_ok():
            raise UnauthorizedError("Autenticação requerida")
        return fn(*args, actor=Actor(user, is_admin=admin_token_ok() or (user and user.role == "admin")), **kwargs)
    return wrapper

# controllers/user_controller.py — a regra fica no controller
PRIVILEGED_FIELDS = ("role", "active")

def update(self, user_id, payload, actor):
    if not actor.is_admin and actor.user_id != user_id:
        raise ForbiddenError("Sem permissão para alterar este usuário")
    if not actor.is_admin and any(f in payload for f in PRIVILEGED_FIELDS):
        raise ForbiddenError("Só administradores alteram role/active")
    ...

def create(self, payload, actor=None):        # cadastro público, mas sem escolher o próprio papel
    if "role" in payload and payload["role"] != DEFAULT_ROLE and not (actor and actor.is_admin):
        raise ForbiddenError("Só administradores definem role")
```
Rotas: `@require_user` nas escritas de dono e `@require_admin` (aceitando também token de usuário admin) nas administrativas. A validação chama cada uma **sem token** (401), com **token de outro usuário** (403) e com o token certo (status da baseline).
**Node**
```js
module.exports = (config) => (req, res, next) => {
  const provided = req.get('x-admin-token') || (req.get('authorization') || '').replace(/^Bearer /, '');
  if (!provided) return res.status(401).send('Autenticação de administrador requerida');
  const ok = config.adminToken && provided.length === config.adminToken.length &&
    crypto.timingSafeEqual(Buffer.from(provided), Buffer.from(config.adminToken));
  return ok ? next() : res.status(403).send('Acesso negado');
};
```

## P-14 — Transação e integridade referencial

**Antes**
```python
for item in itens:                      # valida e pode dar return no meio
    ...
cursor.execute("INSERT INTO pedidos ...")
for item in itens:
    cursor.execute("INSERT INTO itens_pedido ...")
    cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()
```
**Depois**
```python
with db:                                # sqlite3: commit no sucesso, rollback em exceção
    pedido_id = db.execute("INSERT INTO pedidos (usuario_id, status, total) VALUES (?, ?, ?)",
                           (usuario_id, STATUS_PENDENTE, total)).lastrowid
    for item in itens:
        db.execute("INSERT INTO itens_pedido (...) VALUES (?, ?, ?, ?)", (...))
        updated = db.execute("UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                             (qtd, produto_id, qtd)).rowcount
        if updated == 0:
            raise ValidationError(f"Estoque insuficiente para {nome}")
```
**Node**
```js
await db.run('BEGIN');
try {
  // dependente sem valor histórico: cascata. Pagamentos e pedidos: soft delete do pai, abaixo
  await db.run('DELETE FROM sessions WHERE user_id = ?', [id]);
  await db.run('DELETE FROM users WHERE id = ?', [id]);
  await db.run('COMMIT');
} catch (e) { await db.run('ROLLBACK'); throw e; }
```
ORM: `cascade="all, delete-orphan"` no relacionamento ou exclusão explícita dos filhos na mesma sessão antes do `commit()`.

**Exclusão de pai com histórico** (`mvc-guidelines.md` §3.2). Antes: `DELETE FROM produtos WHERE id = ?` deixa `itens_pedido.produto_id` apontando para um produto que não existe.

```python
# models/produto_model.py — soft delete: o histórico de pedidos continua íntegro
def delete(self, produto_id):
    with self.db:
        self.db.execute("UPDATE produtos SET ativo = 0 WHERE id = ?", (produto_id,))

def find_by_id(self, produto_id):            # leituras públicas e novos pedidos só enxergam ativos
    row = self.db.execute("SELECT * FROM produtos WHERE id = ? AND ativo = 1", (produto_id,)).fetchone()
    ...
# listagem/busca: "... WHERE ativo = 1"; listagem de pedidos lê o nome do produto mesmo inativo (JOIN sem filtro)
```
Checagem de órfãos na validação: `SELECT COUNT(*) FROM itens_pedido i LEFT JOIN produtos p ON p.id = i.produto_id WHERE p.id IS NULL` → `0`.

**Node, conexão única**: se transações e consultas avulsas compartilham uma conexão, passe **todas** pela mesma fila (ou use `AsyncLocalStorage` para distinguir os comandos de dentro da transação); senão uma leitura concorrente enxerga dados ainda não confirmados.

SQLite com ORM: ligue as FKs em toda conexão e traduza a violação.

```python
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import ObjectDeletedError, StaleDataError

@event.listens_for(Engine, "connect")
def enable_foreign_keys(connection, _record):
    if connection.__class__.__module__.startswith("sqlite3"):
        connection.execute("PRAGMA foreign_keys = ON")

@app.errorhandler(IntegrityError)
@app.errorhandler(ObjectDeletedError)
@app.errorhandler(StaleDataError)
def handle_conflict(err):
    db.session.rollback()
    return jsonify({"error": "O registro foi alterado ou removido; tente novamente"}), 409
```

Depois do `commit`, não releia objetos que outra requisição pode ter apagado (ex.: o usuário autenticado): guarde antes os valores de que vai precisar.

## P-15 — Logging, nomes e código morto

**Antes**
```python
import os, sys, json, time          # não usados
print("ERRO: " + str(e))
let u = req.body.usr; let e = req.body.eml; let cc = req.body.card;
```
**Depois**
```python
import logging
logger = logging.getLogger(__name__)
logger.info("Pedido %s criado para usuário %s", pedido_id, usuario_id)
```
```js
const { usr: name, eml: email, pwd: password, c_id: courseId, card } = req.body; // contrato externo preservado
```
Remova imports e funções não usados; renomeie classes enganosas (`AppManager` → módulos por responsabilidade, `badCrypto` → `passwordHasher`).

## P-16 — Remover estado global mutável

**Antes**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```
```js
let globalCache = {}; let totalRevenue = 0; module.exports = { globalCache, totalRevenue };
```
**Depois**
```python
# src/database.py — uma conexão por request, fechada no teardown
from flask import g, current_app

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["SETTINGS"].DATABASE_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_app(app):
    app.teardown_appcontext(close_db)
```
```js
// src/services/cache.js — instância criada na composition root e injetada
class InMemoryCache { #store = new Map(); set(k, v) { this.#store.set(k, v); } get(k) { return this.#store.get(k); } }
module.exports = InMemoryCache;
// src/app.js
const cache = new InMemoryCache();
const checkoutController = new CheckoutController({ db, cache, paymentGateway });
```

## P-17 — Isolar simulações de segurança (falha fechada)

**Antes**: `if (cc.startsWith('4')) status = 'PAID'` dentro da rota de checkout.

**Depois** (`mvc-guidelines.md` §3.3)
```js
// src/services/paymentGateway.js — mesma interface para simulado e real
class SimulatedPaymentGateway { async charge({ cardNumber }) { return cardNumber.startsWith('4') ? 'PAID' : 'DENIED'; } }
class UnconfiguredPaymentGateway { async charge() { throw new ServiceUnavailableError('Gateway de pagamento não configurado'); } } // 503

// src/app.js — composition root escolhe pela config
const gateway = config.paymentGateway === 'simulated' ? new SimulatedPaymentGateway(...) : new UnconfiguredPaymentGateway();
```
O `.env.example` traz a linha comentada (`# PAYMENT_GATEWAY=simulated`) e o README mostra como ligar em desenvolvimento; sem ela, nenhum cartão é aprovado. A validação roda o checkout nos dois modos.
