from sqlalchemy.orm import Session
from .models import User
from .auth import hash_password


DEMO_USERS = [
    {"email": "admin@demo.test", "full_name": "Admin Demo", "role": "administrador", "password": "Demo1234!"},
    {"email": "supervisor@demo.test", "full_name": "Supervisor Demo", "role": "supervisor", "password": "Demo1234!"},
    {"email": "tecnico@demo.test", "full_name": "Técnico Demo", "role": "tecnico", "password": "Demo1234!"},
    {"email": "solicitante@demo.test", "full_name": "Solicitante Demo", "role": "solicitante", "password": "Demo1234!"},
    # Evaluator accounts for EVA3 experiment — change password on first use
    {"email": "cristopher@eva3.test", "full_name": "Cristopher Cortinez", "role": "supervisor", "password": "Eva3Demo2026!"},
    {"email": "benjamin@eva3.test", "full_name": "Benjamin Muñoz", "role": "supervisor", "password": "Eva3Demo2026!"},
]


def seed_demo_users(db: Session) -> None:
    for u in DEMO_USERS:
        exists = db.query(User).filter(User.email == u["email"]).first()
        if not exists:
            user = User(
                email=u["email"],
                full_name=u["full_name"],
                role=u["role"],
                hashed_password=hash_password(u["password"]),
                is_active=True,
            )
            db.add(user)
    db.commit()
