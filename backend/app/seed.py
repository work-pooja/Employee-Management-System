from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import hash_password
from app.models.employee import Employee
from app.models.user import ROLE_ADMIN, User

SEED = [
    Employee(
        name="John Doe", role="Software Engineer", age=30, projects=["Project A", "Project B"]
    ),
    Employee(name="Jane Smith", role="Product Manager", age=35, projects=["Project C"]),
    Employee(name="Alice Johnson", role="UX Designer", age=28, projects=["Project D", "Project E"]),
]


def seed_if_empty(session: Session) -> None:
    if session.scalar(select(Employee.id).limit(1)) is None:
        session.add_all(
            Employee(name=e.name, role=e.role, age=e.age, projects=list(e.projects)) for e in SEED
        )
        session.commit()


def ensure_admin(session: Session, settings: Settings) -> None:
    """Create the bootstrap admin from EMS_ADMIN_EMAIL / EMS_ADMIN_PASSWORD if configured."""
    if not (settings.admin_email and settings.admin_password):
        return
    email = settings.admin_email.strip().lower()
    if session.scalar(select(User.id).where(User.email == email)) is None:
        session.add(
            User(
                name="Administrator",
                email=email,
                password_hash=hash_password(settings.admin_password),
                role=ROLE_ADMIN,
            )
        )
        session.commit()
