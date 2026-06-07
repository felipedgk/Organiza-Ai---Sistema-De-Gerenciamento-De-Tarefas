"""
Felipe Camargo Do Nascimento  RA: 22504535
Pedro Henrique Soares Puccinelli  RA: 22504533
pytest tests/test_app.py -v
"""

import pytest
from app import app, db, Usuario, Tarefa
from flask_bcrypt import Bcrypt

bcrypt = Bcrypt(app)


# ──────────────────────────────────────────────
# Configuração do ambiente de testes

@pytest.fixture
def cliente():
    """Cria um cliente de teste com banco em memória."""
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["JWT_SECRET_KEY"] = "chave-de-teste"

    with app.test_client() as cliente:
        with app.app_context():
            db.create_all()
            yield cliente
            db.drop_all()


def registrar_e_logar(cliente):
    """Registra um usuário e retorna o token JWT."""
    cliente.post("/api/auth/registrar", json={
        "nome": "Usuário Teste",
        "email": "teste@organizaai.com",
        "senha": "senha123"
    })
    res   = cliente.post("/api/auth/login", json={"email": "teste@organizaai.com", "senha": "senha123"})
    token = res.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


# ──────────────────────────────────────────────
# Testes de Autenticação

def test_registrar_usuario(cliente):
    """Deve registrar um novo usuário e retornar token."""
    res  = cliente.post("/api/auth/registrar", json={"nome": "Ana", "email": "ana@teste.com", "senha": "123456"})
    data = res.get_json()
    assert res.status_code == 201
    assert "token" in data


def test_registrar_email_duplicado(cliente):
    """Não deve permitir dois usuários com o mesmo e-mail."""
    cliente.post("/api/auth/registrar", json={"nome": "Ana", "email": "ana@teste.com", "senha": "123456"})
    res = cliente.post("/api/auth/registrar", json={"nome": "Ana2", "email": "ana@teste.com", "senha": "654321"})
    assert res.status_code == 409


def test_login_correto(cliente):
    """Login com credenciais válidas deve retornar token."""
    cliente.post("/api/auth/registrar", json={"nome": "João", "email": "joao@teste.com", "senha": "minhasenha"})
    res  = cliente.post("/api/auth/login", json={"email": "joao@teste.com", "senha": "minhasenha"})
    data = res.get_json()
    assert res.status_code == 200
    assert "token" in data


def test_login_senha_errada(cliente):
    """Login com senha incorreta deve retornar 401."""
    cliente.post("/api/auth/registrar", json={"nome": "João", "email": "joao@teste.com", "senha": "minhasenha"})
    res = cliente.post("/api/auth/login", json={"email": "joao@teste.com", "senha": "senhaerrada"})
    assert res.status_code == 401


def test_login_usuario_inexistente(cliente):
    """Login com e-mail não cadastrado deve retornar 401."""
    res = cliente.post("/api/auth/login", json={"email": "naoexiste@teste.com", "senha": "qualquer"})
    assert res.status_code == 401


# ──────────────────────────────────────────────
# Testes de Tarefas (CRUD)

def test_criar_tarefa(cliente):
    """Deve criar uma tarefa para o usuário autenticado."""
    headers = registrar_e_logar(cliente)
    res     = cliente.post("/api/tarefas", json={"titulo": "Estudar Python"}, headers=headers)
    data    = res.get_json()
    assert res.status_code == 201
    assert data["titulo"] == "Estudar Python"
    assert data["status"] == "pendente"


def test_listar_tarefas(cliente):
    """Deve retornar a lista de tarefas do usuário."""
    headers = registrar_e_logar(cliente)
    cliente.post("/api/tarefas", json={"titulo": "Tarefa 1"}, headers=headers)
    cliente.post("/api/tarefas", json={"titulo": "Tarefa 2"}, headers=headers)
    res  = cliente.get("/api/tarefas", headers=headers)
    data = res.get_json()
    assert res.status_code == 200
    assert len(data) == 2


def test_buscar_tarefa_por_id(cliente):
    """Deve retornar uma tarefa específica pelo ID."""
    headers = registrar_e_logar(cliente)
    criada  = cliente.post("/api/tarefas", json={"titulo": "Minha tarefa"}, headers=headers).get_json()
    res     = cliente.get(f"/api/tarefas/{criada['id']}", headers=headers)
    assert res.status_code == 200
    assert res.get_json()["titulo"] == "Minha tarefa"


def test_atualizar_tarefa(cliente):
    """Deve atualizar os campos de uma tarefa existente."""
    headers = registrar_e_logar(cliente)
    criada  = cliente.post("/api/tarefas", json={"titulo": "Original"}, headers=headers).get_json()
    res     = cliente.put(f"/api/tarefas/{criada['id']}", json={"titulo": "Atualizado", "status": "concluida"}, headers=headers)
    data    = res.get_json()
    assert res.status_code == 200
    assert data["titulo"] == "Atualizado"
    assert data["status"] == "concluida"


def test_deletar_tarefa(cliente):
    """Deve remover a tarefa e retornar 404 na busca seguinte."""
    headers = registrar_e_logar(cliente)
    criada  = cliente.post("/api/tarefas", json={"titulo": "Para deletar"}, headers=headers).get_json()
    del_res = cliente.delete(f"/api/tarefas/{criada['id']}", headers=headers)
    get_res = cliente.get(f"/api/tarefas/{criada['id']}", headers=headers)
    assert del_res.status_code == 200
    assert get_res.status_code == 404


def test_criar_tarefa_sem_titulo(cliente):
    """Deve recusar a criação de tarefa sem título."""
    headers = registrar_e_logar(cliente)
    res     = cliente.post("/api/tarefas", json={"descricao": "sem titulo"}, headers=headers)
    assert res.status_code == 400


def test_isolamento_entre_usuarios(cliente):
    """Usuário não deve ver as tarefas de outro usuário."""
    cliente.post("/api/auth/registrar", json={"nome": "A", "email": "a@teste.com", "senha": "aaa111"})
    res_a   = cliente.post("/api/auth/login", json={"email": "a@teste.com", "senha": "aaa111"})
    hdrs_a  = {"Authorization": f"Bearer {res_a.get_json()['token']}"}
    cliente.post("/api/tarefas", json={"titulo": "Tarefa do A"}, headers=hdrs_a)

    cliente.post("/api/auth/registrar", json={"nome": "B", "email": "b@teste.com", "senha": "bbb222"})
    res_b   = cliente.post("/api/auth/login", json={"email": "b@teste.com", "senha": "bbb222"})
    hdrs_b  = {"Authorization": f"Bearer {res_b.get_json()['token']}"}
    tarefas = cliente.get("/api/tarefas", headers=hdrs_b).get_json()

    assert len(tarefas) == 0