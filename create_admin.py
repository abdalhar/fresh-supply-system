from getpass import getpass

from main import app

from core.database import SessionLocal
from core.config import ADMIN

from models.user import UserModel

from schemas.user_schema import UserRegister
from services.auth_service import AuthService


def create_admin():

    with SessionLocal() as db:

        existing = db.query(UserModel).filter(
            UserModel.role == ADMIN
        ).first()

        if existing:
            print("An administrator already exists.")
            return

        username = input("Admin username: ").strip()

        email = input("Admin email: ").strip()

        password = getpass("Admin password: ")

        confirm = getpass("Confirm password: ")

        if password != confirm:
            print("Passwords do not match.")
            return

        data = UserRegister(
            username=username,
            email=email,
            password=password
        )

        admin = AuthService.create_user(
            db,
            data,
            ADMIN
        )

        print("Administrator created successfully.")
        print("Username:", admin.username)
        print("Role:", admin.role)


if __name__ == "__main__":
    create_admin()
