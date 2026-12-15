from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.employee import Employee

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
