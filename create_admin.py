"""
Cria o usuário administrador. Rode UMA vez:
    python create_admin.py

A senha é digitada no terminal (não aparece na tela) e nunca fica
escrita em nenhum arquivo do projeto.
"""

import sys
import os
import getpass

# Garante que os caminhos de importação apontem para os arquivos corretos
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from db.database import init_db
# Certifique-se de importar exatamente da mesma origem do seu dashboard:
from dashboard.auth import create_user 

init_db()  # garante que a tabela users e as colunas existem no banco

username = input("Usuário admin: ").strip()
password = getpass.getpass("Senha (mínimo 8 caracteres): ")
confirm = getpass.getpass("Repita a senha: ")

if password != confirm:
    print("As senhas não conferem. Nada foi criado.")
else:
    try:
        create_user(username, password, role="admin")
        print(f"✅ Admin '{username}' criado com sucesso!")
    except ValueError as e:
        print(e)
    except Exception as e:
        print("Erro ao criar usuário:", e)