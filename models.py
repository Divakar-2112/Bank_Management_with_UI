from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import re
import random

db = SQLAlchemy()

def generate_account_number():
    # 10-digit account number
    return str(random.randint(10**9, 10**10 - 1))

# ========================= USER MODEL =========================
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    _password = db.Column('password', db.String(255), nullable=False)
    account_number = db.Column(db.String(10), unique=True, nullable=False, default=generate_account_number)
    ifsc_code = db.Column(db.String(11), nullable=False, default="BANK0001234")
    branch_name = db.Column(db.String(100), nullable=False, default="Chennai")
    account_type = db.Column(db.String(20), nullable=False, default="Savings")
    address = db.Column(db.String(255), nullable=True)
    phone = db.Column(db.String(15), nullable=True)
    balance = db.Column(db.Float, default=0.0)
    status = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now) 

    transactions = db.relationship('Transaction', backref='user', lazy=True)

    @property
    def password(self):
        raise AttributeError("Password is not readable.")

    @password.setter
    def password(self, plain_text_password):
        self._password = generate_password_hash(plain_text_password)

    def check_password(self, password):
        return check_password_hash(self._password, password)


# ========================= TRANSACTION MODEL =========================
class Transaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)


# ========================= HELPERS =========================
def create_user(name, email, password):
    """Create a new user with validation"""
    valid_mail = r"^[a-zA-Z0-9._%+-]+@gmail\.com$"
    valid_pass = r"^.{8,}$"

    if not re.match(valid_mail, email.lower()):
        return False, "⚠️ Only Gmail accounts are allowed."
    if not re.match(valid_pass, password):
        return False, "⚠️ Password must be at least 8 characters long."

    existing = User.query.filter_by(email=email.lower()).first()
    if existing:
        return False, "⚠️ Email already exists."

    user = User(name=name.upper(), email=email.lower())
    user.password = password
    db.session.add(user)
    db.session.commit()
    return True, "✅ Account created successfully!"


def get_user_name(user_id):
    user = User.query.get(user_id)
    return user.name if user else "Unknown"

def get_user_by_email(email):
    if not email:
        return None
    return User.query.filter_by(email=email.lower()).first()


def add_transaction(user_id, description):
    txn = Transaction(user_id=user_id, description=description)
    db.session.add(txn)
    db.session.commit()


def get_transactions(user_id):
    return Transaction.query.filter_by(user_id=user_id).order_by(Transaction.id.desc()).all()
