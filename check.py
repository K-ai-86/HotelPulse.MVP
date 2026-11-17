from db.database import init_db, run_query
from dashboard.auth import create_user, verify_login

init_db()
create_user("Admin", "senha-forte-123", role="admin")

print("senha certa    ->", verify_login("admin", "senha-forte-123"))
print("senha errada   ->", verify_login("admin", "outra-senha-xx"))
print("usuario falso  ->", verify_login("fulano", "senha-forte-123"))
print("no banco       ->", run_query("SELECT username, password_hash, salt FROM users")[0])