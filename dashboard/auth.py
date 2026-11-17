"""
Autenticação: criação de usuários e verificação de senha.

Senhas NUNCA são guardadas em texto puro. Guardamos só o "hash"
(uma versão embaralhada, de mão única) e um "salt" (tempero aleatório
diferente para cada usuário).
"""

"""
Autenticação: criação de usuários e verificação de senha.
"""

import os
import sys
import hmac
import hashlib
import secrets

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.database import run_query, execute

ITERATIONS = 200_000


def _hash(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS).hex()


def create_user(username: str, password: str, role: str = "hotel", hotel_id: int = None):
    if len(password) < 8:
        raise ValueError("A senha precisa ter pelo menos 8 caracteres.")

    salt = secrets.token_bytes(16)
    execute(
        """
        INSERT INTO users (username, password_hash, salt, role, hotel_id)
        VALUES (:u, :h, :s, :r, :hid)
        """,
        {
            "u": username, "h": _hash(password, salt),
            "s": salt.hex(), "r": role, "hid": hotel_id,
        },
    )


def log_login_attempt(username: str, status: str, user_id: int = None):
    """Grava o log de tentativa de login no banco SQLite."""
    execute("""
        CREATE TABLE IF NOT EXISTS login_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            login_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT
        )
    """)
    execute("""
        INSERT INTO login_logs (user_id, username, status)
        VALUES (:user_id, :username, :status)
    """, {"user_id": user_id, "username": username, "status": status})


def verify_login(username: str, password: str):
    """Devolve um dict com os dados do usuário se a senha estiver certa, senão None."""
    u_clean = username.strip().lower()
    rows = run_query("SELECT * FROM users WHERE username = :u", {"u": u_clean})

    if not rows:
        _hash(password, b"0" * 16)  # gasta o mesmo tempo
        log_login_attempt(username=u_clean, status="FALHA_USUARIO_INEXISTENTE")
        return None

    user = rows[0]
    candidate = _hash(password, bytes.fromhex(user["salt"]))
    if hmac.compare_digest(candidate, user["password_hash"]):
        user_dict = {
            "id": user["id"], "username": user["username"],
            "role": user["role"], "hotel_id": user["hotel_id"],
        }
        log_login_attempt(username=u_clean, status="SUCESSO", user_id=user["id"])
        return user_dict
    
    log_login_attempt(username=u_clean, status="FALHA_SENHA_INCORRETA", user_id=user["id"])
    return None