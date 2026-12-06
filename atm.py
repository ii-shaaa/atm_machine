


import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from datetime import datetime
import os

import database

database.initialize_db()

# Demonstration-only admin credentials.
# Change this password before sharing your project.
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = os.environ.get(
    "ATM_ADMIN_PASSWORD", "ChangeMe123!"
)

BG = "#101827"
PANEL = "#1E293B"
BLUE = "#2563EB"
WHITE = "#FFFFFF"

RECEIPT_DIR = Path(__file__).with_name("receipts")
RECEIPT_DIR.mkdir(exist_ok=True)


class ATM:
    def __init__(self, root):
        self.root = root
        self.root.title("ATM Banking System")
        self.root.geometry("750x700")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)

        self.user = None
        self.active_entry = None
        self.screen = "login"

        self.show_login()

    def clear(self):
        for widget in self.root.winfo_children():
            widget.destroy()

        self.active_entry = None

    def label(self, text, size=14):
        tk.Label(
            self.root,
            text=text,
            font=("Arial", size, "bold"),
            bg=BG,
            fg=WHITE
        ).pack(pady=10)

    def entry(self, parent=None, show=None):
        parent = parent or self.root

        field = tk.Entry(
            parent,
            font=("Arial", 15),
            justify="center",
            show=show,
            width=25
        )
        field.pack(pady=8)

        field.bind(
            "<FocusIn>",
            lambda event: setattr(self, "active_entry", field)
        )

        self.active_entry = field
        return field

    def button(self, parent, text, command):
        tk.Button(
            parent,
            text=text,
            command=command,
            font=("Arial", 11, "bold"),
            bg=BLUE,
            fg=WHITE,
            activebackground="#1D4ED8",
            width=22,
            pady=9,
            relief="flat"
        ).pack(pady=6)

    def keypad(self):
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(pady=12)

        keys = [
            "1", "2", "3",
            "4", "5", "6",
            "7", "8", "9",
            "Clear", "0", "⌫"
        ]

        for index, key in enumerate(keys):
            row, col = divmod(index, 3)

            tk.Button(
                frame,
                text=key,
                width=8,
                height=2,
                font=("Arial", 13, "bold"),
                bg=PANEL,
                fg=WHITE,
                command=lambda value=key: self.key_press(value)
            ).grid(row=row, column=col, padx=5, pady=5)

    def key_press(self, key):
        field = self.active_entry

        if field is None:
            return

        if key == "Clear":
            field.delete(0, tk.END)
        elif key == "⌫":
            field.delete(
                max(0, field.index(tk.INSERT) - 1),
                tk.INSERT
            )
        else:
            field.insert(tk.INSERT, key)

    def show_login(self):
        self.clear()
        self.screen = "login"

        self.label("ATM BANKING SYSTEM", 25)
        self.label("Username or Account Number", 12)

        self.identifier = self.entry()

        self.label("Enter 4-Digit PIN", 12)
        self.pin = self.entry(show="*")

        self.keypad()

        self.button(self.root, "LOGIN", self.login)
        self.button(self.root, "CREATE ACCOUNT", self.create_account)
        self.button(self.root, "ADMIN LOGIN", self.admin_login)

    def create_account(self):
        self.clear()
        self.screen = "create"

        self.label("CREATE NEW ACCOUNT", 23)

        self.label("Enter Username", 12)
        self.new_username = self.entry()

        self.label("Create 4-Digit PIN", 12)
        self.new_pin = self.entry(show="*")

        self.label("Confirm PIN", 12)
        self.confirm_pin = self.entry(show="*")

        self.keypad()

        self.button(
            self.root, "CREATE ACCOUNT", self.save_account
        )
        self.button(self.root, "BACK TO LOGIN", self.show_login)

    def save_account(self):
        username = self.new_username.get().strip()
        pin = self.new_pin.get()
        confirm = self.confirm_pin.get()

        if not username:
            messagebox.showerror("Error", "Enter username")
            return

        if pin != confirm:
            messagebox.showerror("Error", "PINs do not match")
            return

        try:
            account = database.create_account(username, pin)

            messagebox.showinfo(
                "Account Created",
                f"Account created successfully!\n"
                f"Account Number: {account}\n"
                f"Opening Balance: Rs. 10,000"
            )
            self.show_login()

        except Exception as error:
            messagebox.showerror("Error", str(error))

    def login(self):
        user = database.login(
            self.identifier.get(),
            self.pin.get()
        )

        if user is None:
            messagebox.showerror(
                "Login Failed", "Incorrect username/account or PIN"
            )
            return

        self.user = user
        self.show_dashboard()

    def show_dashboard(self):
        self.clear()
        self.screen = "dashboard"

        account, name, balance = database.get_account(
            self.user["id"]
        )

        self.label("ATM CUSTOMER DASHBOARD", 22)

        tk.Label(
            self.root,
            text=f"Welcome, {name}\nAccount Number: {account}",
            font=("Arial", 13),
            bg=BG,
            fg=WHITE,
            justify="center"
        ).pack(pady=15)

        tk.Label(
            self.root,
            text=f"Available Balance: Rs. {balance:,}",
            font=("Arial", 20, "bold"),
            bg=PANEL,
            fg="#4ADE80",
            padx=25,
            pady=18
        ).pack(pady=15)

        self.button(self.root, "CHECK BALANCE", self.balance)
        self.button(self.root, "DEPOSIT MONEY", self.deposit)
        self.button(self.root, "WITHDRAW MONEY", self.withdraw)
        self.button(self.root, "CHANGE PIN", self.change_pin)
        self.button(self.root, "MINI STATEMENT", self.statement)
        self.button(self.root, "LOGOUT", self.show_login)

    def balance(self):
        _, _, amount = database.get_account(self.user["id"])

        messagebox.showinfo(
            "Account Balance",
            f"Your balance is Rs. {amount:,}"
        )

    def amount_dialog(self, title):
        import tkinter.simpledialog as sd

        return sd.askinteger(
            title,
            "Enter amount in rupees:",
            parent=self.root,
            minvalue=1
        )

    def make_receipt(self, transaction, amount, balance):
        account, name, _ = database.get_account(
            self.user["id"]
        )

        now = datetime.now()
        receipt_id = now.strftime("%Y%m%d%H%M%S%f")

        content = f"""
================================
       ATM TRANSACTION RECEIPT
================================

Customer Name : {name}
Account No.   : {account}

Transaction   : {transaction}
Amount        : Rs. {amount:,}
Balance       : Rs. {balance:,}

Date          : {now.strftime('%d-%m-%Y')}
Time          : {now.strftime('%H:%M:%S')}

================================
       THANK YOU
================================
Educational ATM Simulation
"""

        file_path = RECEIPT_DIR / f"receipt_{receipt_id}.txt"
        file_path.write_text(content, encoding="utf-8")

        messagebox.showinfo(
            "Receipt Generated",
            f"Receipt saved successfully:\n{file_path}"
        )

    def deposit(self):
        amount = self.amount_dialog("Deposit Money")

        if amount is None:
            return

        try:
            balance = database.deposit(
                self.user["id"], amount
            )

            messagebox.showinfo(
                "Success", "Deposit successful!"
            )

            self.make_receipt("DEPOSIT", amount, balance)
            self.show_dashboard()

        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def withdraw(self):
        amount = self.amount_dialog("Withdraw Money")

        if amount is None:
            return

        try:
            balance = database.withdraw(
                self.user["id"], amount
            )

            messagebox.showinfo(
                "Success", "Withdrawal successful!"
            )

            self.make_receipt("WITHDRAWAL", amount, balance)
            self.show_dashboard()

        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def change_pin(self):
        self.clear()
        self.screen = "change_pin"

        self.label("CHANGE YOUR PIN", 22)

        self.label("Current PIN", 12)
        self.old_pin = self.entry(show="*")

        self.label("New PIN", 12)
        self.new_pin = self.entry(show="*")

        self.label("Confirm New PIN", 12)
        self.confirm_pin = self.entry(show="*")

        self.keypad()

        self.button(
            self.root, "UPDATE PIN", self.save_pin
        )
        self.button(
            self.root, "BACK", self.show_dashboard
        )

    def save_pin(self):
        old = self.old_pin.get()
        new = self.new_pin.get()
        confirm = self.confirm_pin.get()

        if new != confirm:
            messagebox.showerror("Error", "PINs do not match")
            return

        try:
            database.change_pin(
                self.user["id"], old, new
            )

            messagebox.showinfo(
                "Success", "PIN changed successfully!"
            )
            self.show_dashboard()

        except ValueError as error:
            messagebox.showerror("Error", str(error))

    def statement(self):
        records = database.mini_statement(
            self.user["id"]
        )

        window = tk.Toplevel(self.root)
        window.title("Mini Statement")
        window.geometry("650x350")

        columns = ("type", "amount", "balance", "date")

        table = ttk.Treeview(
            window, columns=columns, show="headings"
        )

        for col, heading in zip(
            columns,
            ["Transaction", "Amount", "Balance After", "Date"]
        ):
            table.heading(col, text=heading)
            table.column(col, width=145)

        for record in records:
            table.insert("", tk.END, values=record)

        table.pack(fill="both", expand=True, padx=10, pady=10)

    # ADMIN SECTION

    def admin_login(self):
        self.clear()
        self.screen = "admin_login"

        self.label("ADMIN LOGIN", 24)

        self.label("Admin Username", 12)
        self.admin_user = self.entry()

        self.label("Admin Password", 12)
        self.admin_pass = self.entry(show="*")

        self.keypad()

        self.button(
            self.root, "LOGIN AS ADMIN", self.verify_admin
        )
        self.button(self.root, "BACK", self.show_login)

    def verify_admin(self):
        import hmac

        valid_user = hmac.compare_digest(
            self.admin_user.get(), ADMIN_USERNAME
        )
        valid_password = hmac.compare_digest(
            self.admin_pass.get(), ADMIN_PASSWORD
        )

        if valid_user and valid_password:
            self.admin_dashboard()
        else:
            messagebox.showerror(
                "Error", "Invalid admin credentials"
            )

    def admin_dashboard(self):
        self.clear()
        self.screen = "admin"

        self.label("ADMIN DASHBOARD", 24)

        users, balance, transactions = (
            database.admin_statistics()
        )

        stats = (
            f"Total Registered Users: {users}\n\n"
            f"Total Account Balances: Rs. {balance:,}\n\n"
            f"Total Transactions: {transactions}"
        )

        tk.Label(
            self.root,
            text=stats,
            font=("Arial", 15),
            bg=PANEL,
            fg=WHITE,
            padx=25,
            pady=25,
            justify="left"
        ).pack(pady=20)

        self.button(
            self.root, "VIEW ALL USERS", self.admin_users
        )

        self.button(
            self.root,
            "VIEW RECENT TRANSACTIONS",
            self.admin_transactions
        )

        self.button(
            self.root, "LOGOUT", self.show_login
        )

    def admin_table(self, title, columns, headings, records):
        window = tk.Toplevel(self.root)
        window.title(title)
        window.geometry("850x450")

        table = ttk.Treeview(
            window, columns=columns, show="headings"
        )

        for col, heading in zip(columns, headings):
            table.heading(col, text=heading)
            table.column(col, width=150)

        for record in records:
            table.insert("", tk.END, values=record)

        table.pack(fill="both", expand=True, padx=10, pady=10)

    def admin_users(self):
        records = database.all_users()

        self.admin_table(
            "All Registered Users",
            ("account", "name", "balance", "created"),
            ("Account Number", "Name", "Balance", "Created"),
            records
        )

    def admin_transactions(self):
        records = database.recent_transactions()

        self.admin_table(
            "Recent Transactions",
            ("account", "name", "type", "amount", "date"),
            ("Account", "Name", "Type", "Amount", "Date"),
            records
        )


if __name__ == "__main__":
    root = tk.Tk()
    app = ATM(root)
    root.mainloop()
