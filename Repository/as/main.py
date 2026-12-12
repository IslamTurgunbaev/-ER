import csv
import os
import tkinter as tk
import tkinter.font as tkfont
import tkinter.messagebox as messagebox
from datetime import datetime
from tkinter import ttk
from uuid import uuid4


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MENU_FILE = os.path.join(BASE_DIR, "menu.csv")
ORDERS_FILE = os.path.join(BASE_DIR, "orders.csv")

EXTRA_PRICES = {
    "Сыр": 400,
    "Соус": 150,
    "Овощи": 250,
    "Мясо": 800,
    "Хлеб": 200,
}

DEFAULT_MENU = [
    ("Бефстроганов", "Горячие блюда", 3200, 30, "Да"),
    ("Курица гриль", "Горячие блюда", 2800, 25, "Да"),
    ("Плов с бараниной", "Горячие блюда", 3500, 35, "Да"),
    ("Цезарь", "Салаты", 2400, 15, "Да"),
    ("Греческий салат", "Салаты", 2100, 12, "Да"),
    ("Овощной салат", "Салаты", 1800, 10, "Нет"),
    ("Борщ", "Супы", 1900, 20, "Да"),
    ("Солянка", "Супы", 2200, 22, "Да"),
    ("Крем-суп из грибов", "Супы", 2000, 18, "Да"),
    ("Чай", "Напитки", 700, 5, "Да"),
    ("Кофе", "Напитки", 900, 7, "Да"),
    ("Апельсиновый сок", "Напитки", 1100, 5, "Да"),
    ("Чизкейк", "Десерты", 1500, 10, "Да"),
    ("Панкейки", "Десерты", 1700, 15, "Да"),
    ("Шоколадный торт", "Десерты", 1600, 12, "Да"),
]


class FoodOrderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система заказа еды")
        self.geometry("1200x800")
        self.minsize(900, 650)

        self.menu = []
        self.cart = []
        self.orders = []
        self.delivery_price = 800

        self.load_menu()
        self.load_orders()
        self.build_ui()
        self.refresh_menu()
        self.refresh_cart()
        self.refresh_orders()

    def ensure_menu_file(self):
        try:
            if not os.path.exists(MENU_FILE):
                with open(MENU_FILE, "w", newline="", encoding="utf-8-sig") as file:
                    writer = csv.writer(file)
                    writer.writerow(["Название", "Категория", "Цена", "Время приготовления", "Наличие"])
                    writer.writerows(DEFAULT_MENU)
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось сохранить menu.csv:\n{exc}")

    def load_menu(self):
        self.ensure_menu_file()
        try:
            with open(MENU_FILE, "r", newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    self.menu.append({
                        "name": row["Название"].strip(),
                        "category": row["Категория"].strip(),
                        "price": int(row["Цена"]),
                        "time": int(row["Время приготовления"]),
                        "available": row["Наличие"].strip(),
                    })
            if not self.menu:
                raise ValueError("Файл menu.csv не содержит блюд")
        except Exception as exc:
            messagebox.showerror("Ошибка чтения menu.csv", str(exc))
            self.menu = [
                {
                    "name": name,
                    "category": category,
                    "price": price,
                    "time": minutes,
                    "available": available,
                }
                for name, category, price, minutes, available in DEFAULT_MENU
            ]

    def load_orders(self):
        if not os.path.exists(ORDERS_FILE):
            return
        try:
            with open(ORDERS_FILE, "r", newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)
                self.orders = list(reader)
        except Exception as exc:
            messagebox.showerror("Ошибка чтения orders.csv", str(exc))

    def save_orders(self):
        try:
            fields = ["Номер", "Клиент", "Состав заказа", "Получение", "Оплата", "Сумма", "Статус"]
            with open(ORDERS_FILE, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=fields)
                writer.writeheader()
                writer.writerows(self.orders)
        except Exception as exc:
            messagebox.showerror("Ошибка записи orders.csv", str(exc))

    def build_ui(self):
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=8)

        ordering_tab = ttk.Frame(notebook)
        orders_tab = ttk.Frame(notebook)
        notebook.add(ordering_tab, text="Заказ")
        notebook.add(orders_tab, text="Заказы")

        ordering_tab.columnconfigure(0, weight=3)
        ordering_tab.columnconfigure(1, weight=2)
        ordering_tab.rowconfigure(0, weight=1)

        left = ttk.Frame(ordering_tab)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        right = ttk.Frame(ordering_tab)
        right.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.build_menu_block(left)
        self.build_cart_block(right)
        self.build_client_block(right)
        self.build_summary_block(right)
        self.build_orders_block(orders_tab)

        style = ttk.Style(self)
        style.configure("Title.TLabelframe.Label", font=("TkDefaultFont", 10, "bold"))

    def build_menu_block(self, parent):
        frame = ttk.LabelFrame(parent, text="Меню")
        frame.pack(fill="both", expand=True)

        filters = ttk.Frame(frame)
        filters.pack(fill="x", padx=6, pady=6)
        ttk.Label(filters, text="Поиск:").grid(row=0, column=0)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(filters, textvariable=self.search_var)
        search_entry.grid(row=0, column=1, padx=5)
        search_entry.bind("<KeyRelease>", lambda event: self.refresh_menu())

        ttk.Label(filters, text="Категория:").grid(row=0, column=2)
        self.category_var = tk.StringVar(value="Все")
        categories = ["Все"] + sorted({item["category"] for item in self.menu})
        category_box = ttk.Combobox(filters, textvariable=self.category_var, values=categories, state="readonly", width=18)
        category_box.grid(row=0, column=3, padx=5)
        category_box.bind("<<ComboboxSelected>>", lambda event: self.refresh_menu())

        ttk.Label(filters, text="Цена до:").grid(row=0, column=4)
        self.max_price_var = tk.StringVar()
        ttk.Entry(filters, textvariable=self.max_price_var, width=10).grid(row=0, column=5, padx=5)
        self.available_only_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(filters, text="Только доступные", variable=self.available_only_var,
                        command=self.refresh_menu).grid(row=0, column=6, padx=5)
        ttk.Button(filters, text="Показать всё", command=self.reset_filters).grid(row=0, column=7, padx=5)

        table_frame = ttk.Frame(frame)
        table_frame.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        columns = ("Название", "Категория", "Цена", "Время", "Наличие")
        self.menu_tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        widths = (180, 130, 90, 150, 90)
        for name, width in zip(columns, widths):
            self.menu_tree.heading(name, text=name)
            self.menu_tree.column(name, width=width, anchor="w")
        menu_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.menu_tree.yview)
        self.menu_tree.configure(yscrollcommand=menu_scroll.set)
        self.menu_tree.pack(side="left", fill="both", expand=True)
        menu_scroll.pack(side="right", fill="y")
        self.menu_tree.bind("<Double-1>", lambda event: self.open_position_dialog())

        ttk.Button(frame, text="Выбрать блюдо", command=self.open_position_dialog).pack(pady=(0, 6))

    def reset_filters(self):
        self.search_var.set("")
        self.category_var.set("Все")
        self.max_price_var.set("")
        self.available_only_var.set(False)
        self.refresh_menu()

    def refresh_menu(self):
        if not hasattr(self, "menu_tree"):
            return
        for item in self.menu_tree.get_children():
            self.menu_tree.delete(item)

        search = self.search_var.get().strip().lower()
        category = self.category_var.get()
        try:
            max_price = int(self.max_price_var.get()) if self.max_price_var.get().strip() else None
        except ValueError:
            max_price = None

        for item in self.menu:
            if search and search not in item["name"].lower():
                continue
            if category != "Все" and item["category"] != category:
                continue
            if max_price is not None and item["price"] > max_price:
                continue
            if self.available_only_var.get() and item["available"] != "Да":
                continue
            self.menu_tree.insert("", "end", values=(
                item["name"], item["category"], f"{item['price']} тг",
                f"{item['time']} мин.", item["available"]
            ))

    def open_position_dialog(self):
        selection = self.menu_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите блюдо из меню.")
            return
        values = self.menu_tree.item(selection[0], "values")
        name = values[0]
        item = next((dish for dish in self.menu if dish["name"] == name), None)
        if not item:
            return
        if item["available"] != "Да":
            messagebox.showerror("Ошибка", "Это блюдо сейчас недоступно.")
            return

        dialog = tk.Toplevel(self)
        dialog.title("Параметры блюда")
        dialog.geometry("420x430")
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text=item["name"], font=("TkDefaultFont", 12, "bold")).pack(pady=8)
        ttk.Label(dialog, text=f"{item['category']} - {item['price']} тг").pack()

        quantity_frame = ttk.Frame(dialog)
        quantity_frame.pack(pady=8)
        ttk.Label(quantity_frame, text="Количество порций:").grid(row=0, column=0, padx=5)
        quantity_var = tk.StringVar(value="1")
        ttk.Entry(quantity_frame, textvariable=quantity_var, width=8).grid(row=0, column=1)

        ttk.Label(dialog, text="Размер порции:").pack()
        size_var = tk.StringVar(value="Стандартный")
        size_box = ttk.Combobox(dialog, textvariable=size_var,
                                values=["Малый", "Стандартный", "Большой"], state="readonly", width=20)
        size_box.pack(pady=4)

        ttk.Label(dialog, text="Дополнительные ингредиенты:").pack(pady=(8, 2))
        extra_vars = {}
        extras_frame = ttk.Frame(dialog)
        extras_frame.pack()
        for extra, price in EXTRA_PRICES.items():
            var = tk.BooleanVar(value=False)
            extra_vars[extra] = var
            ttk.Checkbutton(extras_frame, text=f"{extra} (+{price} тг)", variable=var).pack(anchor="w")

        ttk.Label(dialog, text="Пожелания по приготовлению:").pack(pady=(8, 2))
        wishes_var = tk.StringVar()
        ttk.Entry(dialog, textvariable=wishes_var, width=40).pack()

        def add_position():
            try:
                quantity = int(quantity_var.get())
                if quantity <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка", "Количество должно быть целым положительным числом.")
                return

            size_multiplier = {"Малый": 0.9, "Стандартный": 1.0, "Большой": 1.25}[size_var.get()]
            extras = [name_extra for name_extra, var in extra_vars.items() if var.get()]
            extras_price = sum(EXTRA_PRICES[extra] for extra in extras)
            unit_price = round(item["price"] * size_multiplier + extras_price)
            wishes = wishes_var.get().strip()

            key = (item["name"], size_var.get(), tuple(sorted(extras)), wishes)
            existing = next((position for position in self.cart if position["key"] == key), None)
            if existing:
                existing["quantity"] += quantity
            else:
                self.cart.append({
                    "key": key,
                    "name": item["name"],
                    "quantity": quantity,
                    "size": size_var.get(),
                    "extras": extras,
                    "wishes": wishes,
                    "unit_price": unit_price,
                })
            self.refresh_cart()
            dialog.destroy()

        ttk.Button(dialog, text="Добавить в корзину", command=add_position).pack(pady=12)

    def build_cart_block(self, parent):
        frame = ttk.LabelFrame(parent, text="Корзина")
        frame.pack(fill="both", expand=True)

        table_frame = ttk.Frame(frame)
        table_frame.pack(fill="both", expand=True, padx=6, pady=6)
        columns = ("Блюдо", "Количество", "Добавки", "Цена за единицу", "Стоимость")
        self.cart_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=8)
        widths = (180, 70, 130, 110, 100)
        for name, width in zip(columns, widths):
            self.cart_tree.heading(name, text=name)
            self.cart_tree.column(name, width=width, anchor="w")
        cart_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.cart_tree.yview)
        self.cart_tree.configure(yscrollcommand=cart_scroll.set)
        self.cart_tree.pack(side="left", fill="both", expand=True)
        cart_scroll.pack(side="right", fill="y")

        buttons = ttk.Frame(frame)
        buttons.pack(pady=(0, 6))
        ttk.Button(buttons, text="Изменить количество", command=self.change_cart_quantity).pack(side="left", padx=4)
        ttk.Button(buttons, text="Удалить позицию", command=self.remove_cart_position).pack(side="left", padx=4)
        ttk.Button(buttons, text="Очистить корзину", command=self.clear_cart).pack(side="left", padx=4)

    def refresh_cart(self):
        if not hasattr(self, "cart_tree"):
            return
        for item in self.cart_tree.get_children():
            self.cart_tree.delete(item)
        for position in self.cart:
            extras = ", ".join(position["extras"]) if position["extras"] else "Нет"
            if position["size"] != "Стандартный":
                extras = f"{position['size']}; {extras}"
            if position["wishes"]:
                extras = f"{extras}; {position['wishes']}"
            cost = position["unit_price"] * position["quantity"]
            self.cart_tree.insert("", "end", values=(
                position["name"], position["quantity"], extras,
                f"{position['unit_price']} тг", f"{cost} тг"
            ))
        self.update_total()

    def change_cart_quantity(self):
        selection = self.cart_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите позицию в корзине.")
            return
        index = self.cart_tree.index(selection[0])
        position = self.cart[index]

        dialog = tk.Toplevel(self)
        dialog.title("Изменение количества")
        dialog.geometry("300x140")
        dialog.transient(self)
        dialog.grab_set()
        ttk.Label(dialog, text="Новое количество:").pack(pady=10)
        quantity_var = tk.StringVar(value=str(position["quantity"]))
        ttk.Entry(dialog, textvariable=quantity_var).pack()

        def save_quantity():
            try:
                quantity = int(quantity_var.get())
                if quantity <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка", "Количество должно быть целым положительным числом.")
                return
            position["quantity"] = quantity
            self.refresh_cart()
            dialog.destroy()

        ttk.Button(dialog, text="Сохранить", command=save_quantity).pack(pady=12)

    def remove_cart_position(self):
        selection = self.cart_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите позицию в корзине.")
            return
        index = self.cart_tree.index(selection[0])
        del self.cart[index]
        self.refresh_cart()

    def clear_cart(self):
        if not self.cart:
            return
        if messagebox.askyesno("Подтверждение", "Очистить корзину?"):
            self.cart.clear()
            self.refresh_cart()

    def build_client_block(self, parent):
        frame = ttk.LabelFrame(parent, text="Данные клиента")
        frame.pack(fill="x", pady=(6, 0))
        form = ttk.Frame(frame)
        form.pack(fill="x", padx=6, pady=6)

        self.full_name_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.address_var = tk.StringVar()
        self.comment_text = tk.Text(form, height=3, width=35)

        labels = ["Ф. И. О.", "Телефон", "Электронная почта", "Адрес доставки"]
        variables = [self.full_name_var, self.phone_var, self.email_var, self.address_var]
        for row, (label, variable) in enumerate(zip(labels, variables)):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2)
            ttk.Entry(form, textvariable=variable, width=35).grid(row=row, column=1, sticky="ew", pady=2)

        ttk.Label(form, text="Комментарий").grid(row=4, column=0, sticky="nw", pady=2)
        self.comment_text.grid(row=4, column=1, sticky="ew", pady=2)
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="Способ получения").grid(row=5, column=0, sticky="w", pady=(8, 2))
        receiving_frame = ttk.Frame(form)
        receiving_frame.grid(row=5, column=1, sticky="w")
        self.receiving_var = tk.StringVar(value="")
        for text in ("Доставка курьером", "Самовывоз", "Заказ в заведении"):
            ttk.Radiobutton(receiving_frame, text=text, variable=self.receiving_var,
                            value=text, command=self.update_total).pack(anchor="w")

        ttk.Label(form, text="Способ оплаты").grid(row=6, column=0, sticky="w", pady=(8, 2))
        self.payment_var = tk.StringVar()
        payments = ("Наличные", "Банковская карта", "Перевод", "Оплата при получении")
        ttk.Combobox(form, textvariable=self.payment_var, values=payments, state="readonly",
                     width=32).grid(row=6, column=1, sticky="w")

        ttk.Label(form, text="Промокод").grid(row=7, column=0, sticky="w", pady=(8, 2))
        promo_frame = ttk.Frame(form)
        promo_frame.grid(row=7, column=1, sticky="w")
        self.promo_var = tk.StringVar()
        ttk.Entry(promo_frame, textvariable=self.promo_var, width=20).pack(side="left")
        ttk.Button(promo_frame, text="Применить", command=self.apply_promo).pack(side="left", padx=5)

    def apply_promo(self):
        code = self.promo_var.get().strip().upper()
        if code == "STUDENT":
            self.update_total()
            messagebox.showinfo("Скидка", "Промокод STUDENT применён.")
        elif code:
            messagebox.showerror("Ошибка", "Промокод неверный.")
            self.update_total()
        else:
            self.update_total()

    def build_summary_block(self, parent):
        frame = ttk.LabelFrame(parent, text="Расчёт")
        frame.pack(fill="x", pady=(6, 0))
        grid = ttk.Frame(frame)
        grid.pack(fill="x", padx=6, pady=6)

        self.dishes_label = tk.StringVar(value="Стоимость блюд: 0 тг")
        self.extras_label = tk.StringVar(value="Стоимость добавок: 0 тг")
        self.delivery_label = tk.StringVar(value="Доставка: 0 тг")
        self.discount_label = tk.StringVar(value="Скидка: 0 тг")
        self.total_label = tk.StringVar(value="Итого: 0 тг")

        for row, variable in enumerate((
            self.dishes_label, self.extras_label, self.delivery_label,
            self.discount_label, self.total_label
        ), start=0):
            label = ttk.Label(grid, textvariable=variable)
            label.grid(row=row, column=0, sticky="w", pady=1)
            if row == 4:
                label.configure(font=("TkDefaultFont", 11, "bold"))
        ttk.Button(frame, text="Оформить заказ", command=self.place_order).pack(pady=(0, 8))

    def calculate_totals(self):
        dish_cost = 0
        extras_cost = 0
        for position in self.cart:
            base_total = round(position["unit_price"] - sum(EXTRA_PRICES[e] for e in position["extras"]))
            extras_cost += sum(EXTRA_PRICES[e] for e in position["extras"]) * position["quantity"]
            dish_cost += base_total * position["quantity"]

        delivery = self.delivery_price if self.receiving_var.get() == "Доставка курьером" else 0
        merchandise = dish_cost + extras_cost
        if merchandise >= 20000:
            discount_percent = 10
        elif merchandise >= 10000:
            discount_percent = 5
        else:
            discount_percent = 0
        if self.promo_var.get().strip().upper() == "STUDENT":
            discount_percent += 5
        discount = round((dish_cost + extras_cost) * discount_percent / 100)
        total = merchandise + delivery - discount
        return dish_cost, extras_cost, delivery, discount, total

    def update_total(self, event=None):
        dish_cost, extras_cost, delivery, discount, total = self.calculate_totals()
        self.dishes_label.set(f"Стоимость блюд: {dish_cost} тг")
        self.extras_label.set(f"Стоимость добавок: {extras_cost} тг")
        self.delivery_label.set(f"Доставка: {delivery} тг")
        self.discount_label.set(f"Скидка: {discount} тг")
        self.total_label.set(f"Итого: {total} тг")

    def build_orders_block(self, parent):
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)
        frame = ttk.Frame(parent)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        table_frame = ttk.Frame(frame)
        table_frame.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        columns = ("Номер", "Клиент", "Состав заказа", "Получение", "Оплата", "Сумма", "Статус")
        self.orders_tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        widths = (130, 150, 300, 140, 140, 100, 130)
        for name, width in zip(columns, widths):
            self.orders_tree.heading(name, text=name)
            self.orders_tree.column(name, width=width, anchor="w")
        vertical = ttk.Scrollbar(table_frame, orient="vertical", command=self.orders_tree.yview)
        horizontal = ttk.Scrollbar(table_frame, orient="horizontal", command=self.orders_tree.xview)
        self.orders_tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.orders_tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        buttons = ttk.Frame(frame)
        buttons.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 8))
        ttk.Button(buttons, text="Просмотр", command=self.view_order).pack(side="left", padx=4)
        ttk.Button(buttons, text="Изменить", command=self.edit_order).pack(side="left", padx=4)
        ttk.Button(buttons, text="Отменить", command=self.cancel_order).pack(side="left", padx=4)
        ttk.Button(buttons, text="Удалить запись", command=self.delete_order).pack(side="left", padx=4)
        ttk.Button(buttons, text="Очистить форму", command=self.clear_form).pack(side="left", padx=4)

    def refresh_orders(self):
        if not hasattr(self, "orders_tree"):
            return
        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)
        for order in self.orders:
            self.orders_tree.insert("", "end", values=(
                order["Номер"], order["Клиент"], order["Состав заказа"],
                order["Получение"], order["Оплата"], order["Сумма"], order["Статус"]
            ))

    def validate_client(self):
        name = self.full_name_var.get().strip()
        phone = self.phone_var.get().strip()
        if len(name) < 3 or any(char.isdigit() for char in name):
            messagebox.showerror("Ошибка", "Введите корректное Ф. И. О.")
            return False
        phone_digits = "".join(char for char in phone if char.isdigit())
        if len(phone_digits) < 10:
            messagebox.showerror("Ошибка", "Введите корректный номер телефона.")
            return False
        if not self.cart:
            messagebox.showerror("Ошибка", "Корзина пуста.")
            return False
        if not self.receiving_var.get():
            messagebox.showerror("Ошибка", "Выберите способ получения.")
            return False
        if not self.payment_var.get():
            messagebox.showerror("Ошибка", "Выберите способ оплаты.")
            return False
        if self.receiving_var.get() == "Доставка курьером" and not self.address_var.get().strip():
            messagebox.showerror("Ошибка", "Для доставки укажите адрес.")
            return False
        return True

    def place_order(self):
        if not self.validate_client():
            return
        _, _, _, _, total = self.calculate_totals()

        composition = "; ".join(
            f"{position['name']} x{position['quantity']}" +
            (f" ({', '.join(position['extras'])})" if position["extras"] else "")
            for position in self.cart
        )
        number = f"ORD-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:4].upper()}"
        order = {
            "Номер": number,
            "Клиент": self.full_name_var.get().strip(),
            "Состав заказа": composition,
            "Получение": self.receiving_var.get(),
            "Оплата": self.payment_var.get(),
            "Сумма": f"{total} тг",
            "Статус": "Новый",
        }
        self.orders.append(order)
        self.save_orders()
        self.refresh_orders()
        messagebox.showinfo("Успех", f"Заказ оформлен.\nНомер заказа: {number}")
        self.clear_form()

    def get_selected_order_index(self):
        selection = self.orders_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите заказ в таблице.")
            return None
        return self.orders_tree.index(selection[0])

    def view_order(self):
        index = self.get_selected_order_index()
        if index is None:
            return
        order = self.orders[index]
        dialog = tk.Toplevel(self)
        dialog.title(f"Заказ {order['Номер']}")
        dialog.geometry("520x320")
        dialog.transient(self)

        details = (
            f"Номер: {order['Номер']}\n"
            f"Клиент: {order['Клиент']}\n"
            f"Состав: {order['Состав заказа']}\n"
            f"Получение: {order['Получение']}\n"
            f"Оплата: {order['Оплата']}\n"
            f"Сумма: {order['Сумма']}\n"
            f"Статус: {order['Статус']}"
        )
        text = tk.Text(dialog, wrap="word", padx=12, pady=12)
        text.insert("1.0", details)
        text.configure(state="disabled")
        text.pack(fill="both", expand=True)

    def edit_order(self):
        index = self.get_selected_order_index()
        if index is None:
            return
        order = self.orders[index]
        dialog = tk.Toplevel(self)
        dialog.title("Изменение заказа")
        dialog.geometry("420x260")
        dialog.transient(self)
        dialog.grab_set()

        ttk.Label(dialog, text=f"Заказ {order['Номер']}").pack(pady=8)
        ttk.Label(dialog, text="Получение:").pack()
        receiving_var = tk.StringVar(value=order["Получение"])
        ttk.Combobox(dialog, textvariable=receiving_var, state="readonly", width=30,
                     values=("Доставка курьером", "Самовывоз", "Заказ в заведении")).pack(pady=4)
        ttk.Label(dialog, text="Оплата:").pack()
        payment_var = tk.StringVar(value=order["Оплата"])
        ttk.Combobox(dialog, textvariable=payment_var, state="readonly", width=30,
                     values=("Наличные", "Банковская карта", "Перевод", "Оплата при получении")).pack(pady=4)
        ttk.Label(dialog, text="Статус:").pack()
        status_var = tk.StringVar(value=order["Статус"])
        statuses = ("Новый", "Готовится", "Готов", "Передан курьеру", "Доставлен", "Отменён")
        ttk.Combobox(dialog, textvariable=status_var, state="readonly", width=30,
                     values=statuses).pack(pady=4)

        def save_changes():
            order["Получение"] = receiving_var.get()
            order["Оплата"] = payment_var.get()
            order["Статус"] = status_var.get()
            self.save_orders()
            self.refresh_orders()
            dialog.destroy()

        ttk.Button(dialog, text="Сохранить", command=save_changes).pack(pady=12)

    def cancel_order(self):
        index = self.get_selected_order_index()
        if index is None:
            return
        if messagebox.askyesno("Подтверждение", "Отменить выбранный заказ?"):
            self.orders[index]["Статус"] = "Отменён"
            self.save_orders()
            self.refresh_orders()

    def delete_order(self):
        index = self.get_selected_order_index()
        if index is None:
            return
        if messagebox.askyesno("Подтверждение", "Удалить запись о заказе?"):
            del self.orders[index]
            self.save_orders()
            self.refresh_orders()

    def clear_form(self):
        self.full_name_var.set("")
        self.phone_var.set("")
        self.email_var.set("")
        self.address_var.set("")
        self.comment_text.delete("1.0", "end")
        self.receiving_var.set("")
        self.payment_var.set("")
        self.promo_var.set("")
        self.cart.clear()
        self.refresh_cart()


if __name__ == "__main__":
    app = FoodOrderApp()
    app.mainloop()
