"""
Organiza Aí — Sistema de Gerenciamento de Tarefas
Felipe Camargo Do Nascimento  RA: 22504535
Pedro Henrique Soares Puccinelli  RA: 22504533
Disciplina: Desenvolvimento de Sistemas — 2025
"""

from flask import Flask, request, jsonify, send_from_directory
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from datetime import timedelta, datetime
import os

# ──────────────────────────────────────────────
# Configuração do app
app = Flask(__name__, static_folder="frontend", static_url_path="")

app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///organiza.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET", "organizaai-chave-secreta-2025")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=2)

db     = SQLAlchemy(app)
bcrypt = Bcrypt(app)
jwt    = JWTManager(app)


# ──────────────────────────────────────────────
# Modelos (banco de dados)
class Usuario(db.Model):
    __tablename__ = "usuarios"

    id           = db.Column(db.Integer, primary_key=True)
    nome         = db.Column(db.String(120), nullable=False)
    email        = db.Column(db.String(200), unique=True, nullable=False)
    senha_hash   = db.Column(db.String(200), nullable=False)
    criado_em    = db.Column(db.DateTime, default=datetime.utcnow)
    tarefas      = db.relationship("Tarefa", backref="usuario", lazy=True, cascade="all, delete-orphan")

    def checar_senha(self, senha):
        return bcrypt.check_password_hash(self.senha_hash, senha)


class Tarefa(db.Model):
    __tablename__ = "tarefas"

    id            = db.Column(db.Integer, primary_key=True)
    titulo        = db.Column(db.String(200), nullable=False)
    descricao     = db.Column(db.Text, default="")
    status        = db.Column(db.String(20), default="pendente")   # pendente | em_andamento | concluida
    prioridade    = db.Column(db.String(10), default="media")      # baixa | media | alta
    prazo         = db.Column(db.Date, nullable=True)
    criado_em     = db.Column(db.DateTime, default=datetime.utcnow)
    atualizado_em = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    usuario_id    = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)

    def to_dict(self):
        return {
            "id":           self.id,
            "titulo":       self.titulo,
            "descricao":    self.descricao,
            "status":       self.status,
            "prioridade":   self.prioridade,
            "prazo":        self.prazo.isoformat() if self.prazo else None,
            "criado_em":    self.criado_em.isoformat(),
            "atualizado_em": self.atualizado_em.isoformat(),
        }


# ──────────────────────────────────────────────
# Rotas de Autenticação
@app.post("/api/auth/registrar")
def registrar():
    dados = request.get_json()
    nome  = dados.get("nome", "").strip()
    email = dados.get("email", "").strip().lower()
    senha = dados.get("senha", "")

    if not nome or not email or not senha:
        return jsonify({"erro": "Nome, e-mail e senha são obrigatórios."}), 400

    if Usuario.query.filter_by(email=email).first():
        return jsonify({"erro": "E-mail já cadastrado."}), 409

    hash_senha = bcrypt.generate_password_hash(senha).decode("utf-8")
    usuario = Usuario(nome=nome, email=email, senha_hash=hash_senha)
    db.session.add(usuario)
    db.session.commit()

    token = create_access_token(identity=str(usuario.id))
    return jsonify({"token": token, "nome": usuario.nome}), 201


@app.post("/api/auth/login")
def login():
    dados  = request.get_json()
    email  = dados.get("email", "").strip().lower()
    senha  = dados.get("senha", "")

    usuario = Usuario.query.filter_by(email=email).first()
    if not usuario or not usuario.checar_senha(senha):
        return jsonify({"erro": "E-mail ou senha incorretos."}), 401

    token = create_access_token(identity=str(usuario.id))
    return jsonify({"token": token, "nome": usuario.nome}), 200


# ──────────────────────────────────────────────
# Rotas de Tarefas (CRUD)
@app.get("/api/tarefas")
@jwt_required()
def listar_tarefas():
    usuario_id = int(get_jwt_identity())
    tarefas = Tarefa.query.filter_by(usuario_id=usuario_id).order_by(Tarefa.criado_em.desc()).all()
    return jsonify([t.to_dict() for t in tarefas])


@app.post("/api/tarefas")
@jwt_required()
def criar_tarefa():
    usuario_id = int(get_jwt_identity())
    dados      = request.get_json()

    titulo = dados.get("titulo", "").strip()
    if not titulo:
        return jsonify({"erro": "Título é obrigatório."}), 400

    prazo = None
    if dados.get("prazo"):
        prazo = datetime.fromisoformat(dados["prazo"]).date()

    tarefa = Tarefa(
        titulo     = titulo,
        descricao  = dados.get("descricao", ""),
        status     = dados.get("status", "pendente"),
        prioridade = dados.get("prioridade", "media"),
        prazo      = prazo,
        usuario_id = usuario_id,
    )
    db.session.add(tarefa)
    db.session.commit()
    return jsonify(tarefa.to_dict()), 201


@app.get("/api/tarefas/<int:id>")
@jwt_required()
def buscar_tarefa(id):
    usuario_id = int(get_jwt_identity())
    tarefa = Tarefa.query.filter_by(id=id, usuario_id=usuario_id).first_or_404()
    return jsonify(tarefa.to_dict())


@app.put("/api/tarefas/<int:id>")
@jwt_required()
def atualizar_tarefa(id):
    usuario_id = int(get_jwt_identity())
    tarefa     = Tarefa.query.filter_by(id=id, usuario_id=usuario_id).first_or_404()
    dados      = request.get_json()

    if "titulo"     in dados: tarefa.titulo     = dados["titulo"]
    if "descricao"  in dados: tarefa.descricao  = dados["descricao"]
    if "status"     in dados: tarefa.status      = dados["status"]
    if "prioridade" in dados: tarefa.prioridade  = dados["prioridade"]
    if "prazo"      in dados:
        tarefa.prazo = datetime.fromisoformat(dados["prazo"]).date() if dados["prazo"] else None

    tarefa.atualizado_em = datetime.utcnow()
    db.session.commit()
    return jsonify(tarefa.to_dict())


@app.delete("/api/tarefas/<int:id>")
@jwt_required()
def deletar_tarefa(id):
    usuario_id = int(get_jwt_identity())
    tarefa     = Tarefa.query.filter_by(id=id, usuario_id=usuario_id).first_or_404()
    db.session.delete(tarefa)
    db.session.commit()
    return jsonify({"mensagem": "Tarefa removida com sucesso."})


# ──────────────────────────────────────────────
# Servir frontend
@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# ──────────────────────────────────────────────
# Inicialização
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000, debug=True)