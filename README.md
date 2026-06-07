# Organiza Aí
Sistema de Gerenciamento de Tarefas — Python/Flask

**Felipe Camargo Do Nascimento** — RA: 22504535  
**Pedro Henrique Soares Puccinelli** — RA: 22504533

---

## Instalação e uso
```bash
pip install -r requirements.txt
python app.py
```

Acesse: **http://localhost:5000**

## Testes
```bash
pytest tests/test_app.py -v
```

---

## Estrutura
```
OrganizaAi/
├── app.py              → API completa (modelos + rotas)
├── requirements.txt    → dependências
├── frontend/index.html → interface web
└── tests/test_app.py   → 10 testes automatizados
```

## Endpoints
| Método | Rota | Auth |
|--------|------|:----:|
| POST | `/api/auth/registrar` | ❌ |
| POST | `/api/auth/login` | ❌ |
| GET | `/api/tarefas` | ✅ |
| POST | `/api/tarefas` | ✅ |
| GET | `/api/tarefas/<id>` | ✅ |
| PUT | `/api/tarefas/<id>` | ✅ |
| DELETE | `/api/tarefas/<id>` | ✅ |

## Tecnologias
Python · Flask · SQLAlchemy · SQLite · JWT · BCrypt · Pytest
