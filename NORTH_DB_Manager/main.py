from pathlib import Path
import tkinter as tk
from tkinter import messagebox

from north_db.data.database import Database
from north_db.data.repositories import AuthRepository, CatalogRepository, OrderRepository, AdminRepository
from north_db.application.services import Services
from north_db.presentation.app import LoginDialog, NorthApp


def main():
    base = Path(__file__).resolve().parent
    db = Database(base / "data" / "north_store.db")
    db.initialize()
    services = Services(AuthRepository(db), CatalogRepository(db), OrderRepository(db), AdminRepository(db))
    root = tk.Tk()
    root.withdraw()
    login = LoginDialog(root, services)
    root.wait_window(login)
    if login.user is None:
        root.destroy()
        return
    root.deiconify()
    try:
        NorthApp(root, services, login.user)
        root.mainloop()
    except Exception as exc:
        messagebox.showerror("Ошибка запуска", str(exc))
        root.destroy()


if __name__ == "__main__":
    main()
