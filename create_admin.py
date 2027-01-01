from getpass import getpass

from app import app
from extensions import db
from models import User
from werkzeug.security import generate_password_hash


with app.app_context():

    print("CREATE ADMIN ACCOUNT")

    name = input("Enter admin name: ").strip()
    email = input("Enter admin email: ").strip().lower()
    password = getpass("Enter admin password: ")

    if not name or not email or not password:
        print("All fields are required.")

    elif User.query.filter_by(email=email).first():
        print("This email already exists.")

    else:
        admin = User(
            name=name,
            email=email,
            password=generate_password_hash(password),
            role="admin"
        )

        db.session.add(admin)
        db.session.commit()

        print("Admin account created successfully!")