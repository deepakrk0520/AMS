"""Creates the first admin: python -m ams.create_admin <email> <name>. Asks for the password."""

import sys
from getpass import getpass

from ams.database import SessionLocal
from ams.users.models import Role
from ams.users.schemas import UserCreate
from ams.users.service import create_user

if __name__ == "__main__":
    email, name = sys.argv[1:]
    data = UserCreate(email=email, name=name, password=getpass("Password (at least 12 characters): "), role=Role.ADMIN)
    with SessionLocal.begin() as session:
        create_user(session, "command line", data)
    print(f"Admin {data.email} created")
