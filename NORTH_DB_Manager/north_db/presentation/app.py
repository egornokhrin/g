from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from north_db.domain.models import Role, User
from north_db.domain.permissions import can
from north_db.application.services import Services


class LoginDialog(tk.Toplevel):
    def __init__(self, master: tk.Tk, services: Services):
        super().__init__(master)
        self.services = services
        self.user: User | None = None
        self.title("Вход — NORTH DB Manager")
        self.resizable(False, False)
        self.configure(padx=24, pady=20)
        ttk.Label(self, text="NORTH", font=("Segoe UI", 22, "bold")).grid(row=0, column=0, columnspan=2, sticky="w")
        ttk.Label(self, text="Управление базой данных магазина одежды", foreground="#666").grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 18))
        ttk.Label(self, text="Логин").grid(row=2, column=0, sticky="w", pady=5)
        self.login = ttk.Entry(self, width=30)
        self.login.grid(row=2, column=1, pady=5)
        ttk.Label(self, text="Пароль").grid(row=3, column=0, sticky="w", pady=5)
        self.password = ttk.Entry(self, width=30, show="•")
        self.password.grid(row=3, column=1, pady=5)
        ttk.Button(self, text="Войти", command=self.submit).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(16, 5))
        ttk.Label(self, text="Демо: admin / north2026", foreground="#777").grid(row=5, column=0, columnspan=2, sticky="w")
        self.bind("<Return>", lambda _e: self.submit())
        self.transient(master)
        self.grab_set()
        self.login.focus_set()

    def submit(self):
        user = self.services.login(self.login.get(), self.password.get())
        if user is None:
            messagebox.showerror("Ошибка входа", "Не удалось войти. Проверьте логин и пароль.", parent=self)
            self.password.delete(0, tk.END)
            return
        self.user = user
        self.destroy()


class NorthApp:
    def __init__(self, root: tk.Tk, services: Services, user: User):
        self.root, self.services, self.user = root, services, user
        self.root.title(f"NORTH DB Manager — {user.display_name} ({user.role.value})")
        self.root.geometry("1120x720")
        self.root.minsize(900, 600)
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self.style.configure("Treeview", rowheight=27)
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))
        self._build_header()
        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self._build_products()
        self._build_categories()
        self._build_orders()
        if can(user.role, "users.manage"):
            self._build_users()
        if can(user.role, "schema.view"):
            self._build_database()
        if can(user.role, "audit.view"):
            self._build_audit()
        self.refresh_all()

    def _build_header(self):
        header = ttk.Frame(self.root, padding=(18, 14))
        header.pack(fill="x")
        ttk.Label(header, text="NORTH", font=("Segoe UI", 19, "bold")).pack(side="left")
        ttk.Label(header, text=f"{self.user.display_name}  ·  {self.user.role.value}", foreground="#666").pack(side="right")
        ttk.Button(header, text="Сменить пароль", command=self.change_password).pack(side="right", padx=12)

    def _tab(self, title: str):
        frame = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(frame, text=title)
        return frame

    def _toolbar(self, parent, buttons):
        bar = ttk.Frame(parent)
        bar.pack(fill="x", pady=(0, 10))
        for label, command in buttons:
            ttk.Button(bar, text=label, command=command).pack(side="left", padx=(0, 7))

    def _tree(self, parent, columns):
        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True)
        tree = ttk.Treeview(container, columns=columns, show="headings", selectmode="browse")
        for name, title, width in columns:
            tree.heading(name, text=title)
            tree.column(name, width=width, anchor="w")
        y = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        x = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        tree.grid(row=0, column=0, sticky="nsew")
        y.grid(row=0, column=1, sticky="ns")
        x.grid(row=1, column=0, sticky="ew")
        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)
        return tree

    def _build_products(self):
        tab = self._tab("Товары")
        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 9))
        ttk.Label(bar, text="Поиск:").pack(side="left")
        self.product_search = ttk.Entry(bar, width=34)
        self.product_search.pack(side="left", padx=8)
        ttk.Button(bar, text="Найти", command=self.refresh_products).pack(side="left")
        buttons = []
        if can(self.user.role, "products.create"): buttons.append(("Добавить", self.add_product))
        if can(self.user.role, "products.update"): buttons.append(("Изменить", self.edit_product))
        if can(self.user.role, "products.delete"): buttons.append(("Удалить", self.delete_product))
        if can(self.user.role, "schema.alter"): buttons.append(("Новое поле", self.add_custom_field))
        self._toolbar(tab, buttons)
        self.products_tree = self._tree(tab, [("id","ID",55),("sku","Артикул",120),("name","Название",270),("category","Категория",180),("price","Цена",100),("stock","Остаток",90),("active","Активен",80)])
        self.products_tree.bind("<Double-1>", lambda _e: self.edit_product() if can(self.user.role,"products.update") else None)

    def _build_categories(self):
        tab = self._tab("Категории")
        buttons = []
        if can(self.user.role, "categories.manage"):
            buttons = [("Добавить",self.add_category),("Изменить",self.edit_category),("Удалить",self.delete_category)]
        self._toolbar(tab, buttons)
        self.categories_tree = self._tree(tab, [("id","ID",65),("name","Название",260),("description","Описание",520)])

    def _build_orders(self):
        tab = self._tab("Заказы")
        buttons = []
        if can(self.user.role, "orders.create"):
            buttons.append(("Создать заказ", self.create_order))
        buttons.append(("Обновить", self.refresh_orders))
        self._toolbar(tab, buttons)
        self.orders_tree = self._tree(tab, [("id","ID",55),("order_no","Номер",190),("customer","Покупатель",220),("status","Статус",110),("total","Сумма",110),("created","Создан",180),("by","Автор",120)])

    def _build_users(self):
        tab = self._tab("Пользователи")
        self._toolbar(tab, [("Создать пользователя",self.add_user),("Включить / отключить",self.toggle_user),("Обновить",self.refresh_users)])
        self.users_tree = self._tree(tab, [("id","ID",55),("username","Логин",170),("display","Имя",230),("role","Роль",110),("active","Активен",90),("created","Создан",180)])

    def _build_database(self):
        tab = self._tab("База данных")
        bar = ttk.Frame(tab)
        bar.pack(fill="x", pady=(0, 9))
        ttk.Label(bar, text="Таблица:").pack(side="left")
        self.table_choice = ttk.Combobox(bar, state="readonly", width=28)
        self.table_choice.pack(side="left", padx=8)
        ttk.Button(bar, text="Показать", command=self.show_table).pack(side="left", padx=3)
        ttk.Button(bar, text="Health Checker", command=self.run_health).pack(side="left", padx=8)
        self.db_tree = self._tree(tab, [("value","Результат / данные",950)])

    def _build_audit(self):
        tab = self._tab("Журнал действий")
        self._toolbar(tab, [("Обновить", self.refresh_audit)])
        self.audit_tree = self._tree(tab, [("created","Дата",165),("username","Пользователь",130),("action","Действие",160),("entity","Объект",120),("id","ID",70),("details","Описание",330)])

    def refresh_all(self):
        self.refresh_products()
        self.refresh_categories()
        self.refresh_orders()
        if hasattr(self, "users_tree"): self.refresh_users()
        if hasattr(self, "table_choice"):
            self.table_choice["values"] = self.services.table_names(self.user)
            self.refresh_database_summary()
        if hasattr(self, "audit_tree"): self.refresh_audit()

    @staticmethod
    def _fill(tree, rows, mapper):
        tree.delete(*tree.get_children())
        for row in rows:
            tree.insert("", "end", values=mapper(row))

    def refresh_products(self):
        rows = self.services.products(self.user, self.product_search.get() if hasattr(self,"product_search") else "")
        self._fill(self.products_tree, rows, lambda r:(r["id"],r["sku"],r["name"],r["category_name"] or "—",f'{r["price"]:.2f}',r["stock"],"Да" if r["active"] else "Нет"))

    def refresh_categories(self):
        self._fill(self.categories_tree, self.services.categories(self.user), lambda r:(r["id"],r["name"],r["description"]))

    def refresh_orders(self):
        self._fill(self.orders_tree, self.services.order_list(self.user), lambda r:(r["id"],r["order_no"],r["customer_name"],r["status"],f'{r["total"]:.2f}',r["created_at"],r["username"] or "—"))

    def refresh_users(self):
        self._fill(self.users_tree, self.services.users(self.user), lambda r:(r["id"],r["username"],r["display_name"],r["role_code"],"Да" if r["is_active"] else "Нет",r["created_at"]))

    def refresh_audit(self):
        self._fill(self.audit_tree, self.services.audit_rows(self.user), lambda r:(r["created_at"],r["username"],r["action"],r["entity_type"] or "",r["entity_id"] or "",r["details"]))

    def refresh_database_summary(self):
        self.db_tree.delete(*self.db_tree.get_children())
        for name in self.services.table_names(self.user):
            self.db_tree.insert("","end",values=(f"Таблица: {name}",))

    def show_table(self):
        table = self.table_choice.get()
        if not table: return
        rows = self.services.table_rows(self.user, table)
        self.db_tree.delete(*self.db_tree.get_children())
        if not rows:
            self.db_tree.insert("","end",values=("Таблица пуста",))
            return
        for row in rows:
            self.db_tree.insert("","end",values=(" | ".join(f"{key}={row[key]}" for key in row.keys()),))

    def run_health(self):
        results = self.services.health_check(self.user)
        self.db_tree.delete(*self.db_tree.get_children())
        for status, message in results:
            self.db_tree.insert("","end",values=(f"[{status}] {message}",))

    def _selected_id(self, tree):
        selected = tree.selection()
        if not selected: raise ValueError("Сначала выберите запись в таблице")
        return int(tree.item(selected[0],"values")[0])

    def _form(self, title, fields, initial=None, on_save=None):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.resizable(False,False)
        win.transient(self.root)
        win.grab_set()
        entries = {}
        initial = initial or {}
        for i,(key,label,kind,values) in enumerate(fields):
            ttk.Label(win,text=label).grid(row=i,column=0,sticky="w",padx=12,pady=7)
            if kind == "combo":
                widget = ttk.Combobox(win,values=values,state="readonly",width=30)
            else:
                widget = ttk.Entry(win,width=33)
            widget.grid(row=i,column=1,padx=12,pady=7)
            value = initial.get(key,"")
            if kind == "combo": widget.set(value)
            else: widget.insert(0,str(value))
            entries[key] = widget
        def save():
            try:
                values = {key:widget.get() for key,widget in entries.items()}
                on_save(values)
                win.destroy()
                self.refresh_all()
            except Exception as exc:
                messagebox.showerror("Не удалось сохранить",str(exc),parent=win)
        ttk.Button(win,text="Сохранить",command=save).grid(row=len(fields),column=0,columnspan=2,sticky="ew",padx=12,pady=12)
        win.bind("<Return>",lambda _e:save())

    def add_product(self):
        cats = self.services.categories(self.user)
        choices = ["—"] + [f'{c["id"]}: {c["name"]}' for c in cats]
        self._form("Новый товар",[("sku","Артикул","entry",[]),("name","Название","entry",[]),("category","Категория","combo",choices),("price","Цена","entry",[]),("stock","Остаток","entry",[])],
            on_save=lambda v:self.services.add_product(self.user,v["sku"],v["name"],self._category_id(v["category"]),float(v["price"]),int(v["stock"])))

    def edit_product(self):
        try: pid = self._selected_id(self.products_tree)
        except Exception as exc: messagebox.showinfo("Выбор товара",str(exc)); return
        row = self.services.catalog.product(pid)
        cats = self.services.categories(self.user)
        choices = ["—"] + [f'{c["id"]}: {c["name"]}' for c in cats]
        cat = (f'{row["category_id"]}: '+next((c["name"] for c in cats if c["id"]==row["category_id"]),"")) if row["category_id"] else "—"
        self._form("Изменить товар",[("sku","Артикул","entry",[]),("name","Название","entry",[]),("category","Категория","combo",choices),("price","Цена","entry",[]),("stock","Остаток","entry",[])],
            {"sku":row["sku"],"name":row["name"],"category":cat,"price":row["price"],"stock":row["stock"]},
            lambda v:self.services.update_product(self.user,pid,v["sku"],v["name"],self._category_id(v["category"]),float(v["price"]),int(v["stock"]),bool(row["active"])))

    @staticmethod
    def _category_id(value):
        return int(value.split(":",1)[0]) if value and value != "—" else None

    def delete_product(self):
        try: pid = self._selected_id(self.products_tree)
        except Exception as exc: messagebox.showinfo("Выбор товара",str(exc)); return
        if messagebox.askyesno("Удаление",f"Удалить товар ID {pid}?"):
            try: self.services.delete_product(self.user,pid); self.refresh_all()
            except Exception as exc: messagebox.showerror("Ошибка",str(exc))

    def add_category(self):
        self._form("Новая категория",[("name","Название","entry",[]),("description","Описание","entry",[])],
            on_save=lambda v:self.services.add_category(self.user,v["name"],v["description"]))

    def edit_category(self):
        try: cid = self._selected_id(self.categories_tree)
        except Exception as exc: messagebox.showinfo("Выбор категории",str(exc)); return
        row = next(r for r in self.services.categories(self.user) if r["id"]==cid)
        self._form("Изменить категорию",[("name","Название","entry",[]),("description","Описание","entry",[])],
            {"name":row["name"],"description":row["description"]},
            lambda v:self.services.update_category(self.user,cid,v["name"],v["description"]))

    def delete_category(self):
        try: cid = self._selected_id(self.categories_tree)
        except Exception as exc: messagebox.showinfo("Выбор категории",str(exc)); return
        if messagebox.askyesno("Удаление",f"Удалить категорию ID {cid}? Товары останутся без категории."):
            try: self.services.delete_category(self.user,cid); self.refresh_all()
            except Exception as exc: messagebox.showerror("Ошибка",str(exc))

    def create_order(self):
        products = self.services.products(self.user)
        choices = [f'{p["id"]}: {p["sku"]} — {p["name"]} (остаток {p["stock"]})' for p in products if p["active"]]
        if not choices:
            messagebox.showinfo("Заказ","Нет доступных товаров")
            return
        self._form("Новый заказ",[("customer","Покупатель","entry",[]),("product","Товар","combo",choices),("quantity","Количество","entry",[])],
            on_save=lambda v:self.services.create_order(self.user,v["customer"],int(v["product"].split(":",1)[0]),int(v["quantity"])))

    def add_user(self):
        self._form("Новый пользователь",[("username","Логин","entry",[]),("display","Отображаемое имя","entry",[]),("password","Пароль","entry",[]),("role","Роль","combo",["manager","viewer","admin"])],
            on_save=lambda v:self.services.create_user(self.user,v["username"],v["display"],v["password"],v["role"]))

    def toggle_user(self):
        try: user_id = self._selected_id(self.users_tree)
        except Exception as exc: messagebox.showinfo("Выбор пользователя",str(exc)); return
        values = self.users_tree.item(self.users_tree.selection()[0],"values")
        active = values[4] != "Да"
        try: self.services.set_user_active(self.user,user_id,active); self.refresh_users()
        except Exception as exc: messagebox.showerror("Ошибка",str(exc))

    def add_custom_field(self):
        name = simpledialog.askstring("Новое поле","Имя поля (например custom_color):",parent=self.root)
        if not name: return
        kind = simpledialog.askstring("Тип поля","Тип: TEXT, INTEGER или REAL",initialvalue="TEXT",parent=self.root)
        if not kind: return
        try:
            self.services.add_custom_product_field(self.user,name,kind)
            messagebox.showinfo("Готово","Поле добавлено")
            self.refresh_products()
        except Exception as exc:
            messagebox.showerror("Ошибка",str(exc))

    def change_password(self):
        old = simpledialog.askstring("Смена пароля","Текущий пароль:",show="•",parent=self.root)
        if old is None: return
        new = simpledialog.askstring("Смена пароля","Новый пароль (от 8 символов):",show="•",parent=self.root)
        if new is None: return
        try:
            self.services.change_password(self.user,old,new)
            messagebox.showinfo("Пароль","Пароль изменён")
        except Exception as exc:
            messagebox.showerror("Ошибка",str(exc))
