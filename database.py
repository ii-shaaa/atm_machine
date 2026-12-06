

import sqlite3
import secrets
import hashlib
import hmac
from pathlib import Path

DB_PATH = Path(__file__).with_name("atm.db")


def connect():
    return sqlite3.connect(DB_PATH)


def hash_pin(pin, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode(),
        bytes.fromhex(salt),
        200000
    ).hex()


def initialize_db():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_no TEXT UNIQUE NOT NULL,
                username TEXT UNIQUE COLLATE NOCASE NOT NULL,
                salt TEXT NOT NULL,
                pin_hash TEXT NOT NULL,
                balance INTEGER NOT NULL DEFAULT 10000,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                amount INTEGER NOT NULL,
                balance_after INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                amount REAL NOT NULL,
                balance_after REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


def generate_account_number(conn):
    while True:
        number = "10" + "".join(
            str(secrets.randbelow(10)) for _ in range(10)
        )

        exists = conn.execute(
            "SELECT id FROM users WHERE account_no = ?",
            (number,)
        ).fetchone()

        if not exists:
            return number


def create_account(username, pin):
    username = username.strip()

    if not username:
        raise ValueError("Username is required.")

    if len(pin) != 4 or not pin.isdigit():
        raise ValueError("PIN must contain exactly 4 digits.")

    salt = secrets.token_hex(16)
    pin_hash = hash_pin(pin, salt)

    with connect() as conn:
        account_no = generate_account_number(conn)

        cursor = conn.execute("""
            INSERT INTO users
            (account_no, username, salt, pin_hash, balance)
            VALUES (?, ?, ?, ?, ?)
        """, (account_no, username, salt, pin_hash, 10000))

        user_id = cursor.lastrowid

        conn.execute("""
            INSERT INTO transactions
            (user_id, transaction_type, amount, balance_after)
            VALUES (?, 'Opening Balance', 10000, 10000)
        """, (user_id,))

    return account_no


def login(identifier, pin):
    with connect() as conn:
        user = conn.execute("""
            SELECT id, username, salt, pin_hash
            FROM users
            WHERE username = ? OR account_no = ?
        """, (identifier.strip(), identifier.strip())).fetchone()

    if user is None:
        return None

    user_id, username, salt, stored_hash = user
    entered_hash = hash_pin(pin, salt)

    if hmac.compare_digest(entered_hash, stored_hash):
        return {
            "id": user_id,
            "username": username
        }

    return None


def change_pin(user_id, old_pin, new_pin):
    if len(new_pin) != 4 or not new_pin.isdigit():
        raise ValueError("New PIN must contain exactly 4 digits.")

    with connect() as conn:
        user = conn.execute("""
            SELECT salt, pin_hash FROM users WHERE id = ?
        """, (user_id,)).fetchone()

        if user is None:
            raise ValueError("Account not found.")

        salt, stored_hash = user

        if not hmac.compare_digest(
            hash_pin(old_pin, salt), stored_hash
        ):
            raise ValueError("Incorrect current PIN.")

        new_salt = secrets.token_hex(16)
        new_hash = hash_pin(new_pin, new_salt)

        conn.execute("""
            UPDATE users SET salt = ?, pin_hash = ?
            WHERE id = ?
        """, (new_salt, new_hash, user_id))


def get_account(user_id):
    with connect() as conn:
        return conn.execute("""
            SELECT account_no, username, balance
            FROM users WHERE id = ?
        """, (user_id,)).fetchone()


def deposit(user_id, amount):
    if amount <= 0:
        raise ValueError("Amount must be positive.")

    with connect() as conn:
        cursor = conn.execute("""
            UPDATE users
            SET balance = balance + ?
            WHERE id = ?
        """, (amount, user_id))

        if cursor.rowcount != 1:
            raise ValueError("Account not found.")

        balance = conn.execute("""
            SELECT balance FROM users WHERE id = ?
        """, (user_id,)).fetchone()[0]

        conn.execute("""
            INSERT INTO transactions
            (user_id, transaction_type, amount, balance_after)
            VALUES (?, 'Deposit', ?, ?)
        """, (user_id, amount, balance))

        return balance


def withdraw(user_id, amount):
    if amount <= 0:
        raise ValueError("Amount must be positive.")

    with connect() as conn:
        cursor = conn.execute("""
            UPDATE users
            SET balance = balance - ?
            WHERE id = ? AND balance >= ?
        """, (amount, user_id, amount))

        if cursor.rowcount != 1:
            raise ValueError("Insufficient balance or account unavailable.")

        balance = conn.execute("""
            SELECT balance FROM users WHERE id = ?
        """, (user_id,)).fetchone()[0]

        conn.execute("""
            INSERT INTO transactions
            (user_id, transaction_type, amount, balance_after)
            VALUES (?, 'Withdrawal', ?, ?)
        """, (user_id, amount, balance))

        return balance


def mini_statement(user_id):
    with connect() as conn:
        return conn.execute("""
            SELECT transaction_type, amount,
                   balance_after, created_at
            FROM transactions
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 5
        """, (user_id,)).fetchall()


def admin_statistics():
    with connect() as conn:
        total_users = conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        total_balance = conn.execute(
            "SELECT COALESCE(SUM(balance), 0) FROM users"
        ).fetchone()[0]

        total_transactions = conn.execute(
            "SELECT COUNT(*) FROM transactions"
        ).fetchone()[0]

        return total_users, total_balance, total_transactions


def all_users():
    with connect() as conn:
        return conn.execute("""
            SELECT account_no, username, balance, created_at
            FROM users ORDER BY id DESC
        """).fetchall()


def recent_transactions():
    with connect() as conn:
        return conn.execute("""
            SELECT u.account_no, u.username,
                   t.transaction_type, t.amount, t.created_at
            FROM transactions t
            JOIN users u ON u.id = t.user_id
            ORDER BY t.id DESC
            LIMIT 20
        """).fetchall()
