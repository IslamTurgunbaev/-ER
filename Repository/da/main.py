import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(BASE_DIR, "товары.csv")
OPERATIONS_FILE = os.path.join(BASE_DIR, "журнал.csv")

CATEGORIES = [
    "Продукты",
    "Бытовая техника",
    "Канцелярские товары",
    "Одежда",
    "Строительные материалы",
    "Другие товары",
]
UNITS = ["шт.", "уп.", "кг", "г", "л", "м", "компл."]


class InventoryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система учёта товаров")
        self.geometry("1100x760")
        self.minsize(900, 650)

        self.products = {}
        self.operations = []

        self.load_data()
        self.create_ui()
        self.refresh_product_table()

    def create_ui(self):
        main = ttk.Frame(self, padding=8)
        main.pack(fill=tk.BOTH, expand=True)

        self.form_frame = ttk.LabelFrame(main, text="Данные товара", width=360)
        self.form_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.form_frame.pack_propagate(False)

        right = ttk.Frame(main)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.create_form()

        search_frame = ttk.LabelFrame(right, text="Поиск и обработка списка")
        search_frame.pack(fill=tk.X, pady=(0, 6))
        self.create_search(search_frame)

        table_frame = ttk.LabelFrame(right, text="Товары")
        table_frame.pack(fill=tk.BOTH, expand=True)
        self.create_product_table(table_frame)

        summary_frame = ttk.Frame(right)
        summary_frame.pack(fill=tk.X, pady=(6, 0))
        self.names_label = ttk.Label(summary_frame, text="Наименований: 0")
        self.names_label.pack(side=tk.LEFT, padx=(0, 18))
        self.units_label = ttk.Label(summary_frame, text="Всего единиц: 0")
        self.units_label.pack(side=tk.LEFT, padx=(0, 18))
        self.cost_label = ttk.Label(summary_frame, text="Общая стоимость: 0.00")
        self.cost_label.pack(side=tk.LEFT)

        operations_frame = ttk.LabelFrame(main, text="Журнал операций")
        operations_frame.pack_forget()

        notebook = ttk.Notebook(right)
        notebook.place_forget()

        self.create_operation_area(right)

        self.status_label = ttk.Label(main, text="Готово")
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))

        self.report_low_stock()

    def create_form(self):
        labels = [
            ("Артикул", "sku"),
            ("Название", "name"),
            ("Производитель", "manufacturer"),
            ("Цена", "price"),
            ("Количество", "quantity"),
            ("Минимальный остаток", "minimum"),
            ("Дата поступления", "date"),
        ]
        self.entries = {}
        row = 0

        for text, key in labels:
            ttk.Label(self.form_frame, text=text).grid(row=row, column=0, sticky=tk.W, padx=8, pady=4)
            entry = ttk.Entry(self.form_frame, width=28)
            entry.grid(row=row, column=1, padx=8, pady=4)
            self.entries[key] = entry
            row += 1

        ttk.Label(self.form_frame, text="Категория").grid(row=row, column=0, sticky=tk.W, padx=8, pady=4)
        self.category_combo = ttk.Combobox(self.form_frame, values=CATEGORIES, state="readonly", width=26)
        self.category_combo.set(CATEGORIES[0])
        self.category_combo.grid(row=row, column=1, padx=8, pady=4)
        row += 1

        ttk.Label(self.form_frame, text="Единица").grid(row=row, column=0, sticky=tk.W, padx=8, pady=4)
        self.unit_combo = ttk.Combobox(self.form_frame, values=UNITS, state="readonly", width=26)
        self.unit_combo.set(UNITS[0])
        self.unit_combo.grid(row=row, column=1, padx=8, pady=4)
        row += 1

        self.entries["date"].insert(0, datetime.now().strftime("%d.%m.%Y"))
        self.entries["minimum"].insert(0, "0")

        button_specs = [
            ("Добавить товар", self.add_product),
            ("Изменить товар", self.edit_product),
            ("Удалить товар", self.delete_product),
            ("Подробности", self.show_details),
            ("Очистить форму", self.clear_form),
        ]
        for text, command in button_specs:
            ttk.Button(self.form_frame, text=text, command=command).grid(
                row=row, column=0, columnspan=2, sticky=tk.EW, padx=8, pady=2
            )
            row += 1

        ttk.Separator(self.form_frame).grid(row=row, column=0, columnspan=2, sticky=tk.EW, padx=8, pady=6)
        row += 1

        ttk.Label(self.form_frame, text="Количество операции").grid(row=row, column=0, sticky=tk.W, padx=8, pady=4)
        self.operation_quantity = ttk.Entry(self.form_frame, width=28)
        self.operation_quantity.grid(row=row, column=1, padx=8, pady=4)
        row += 1

        ttk.Button(self.form_frame, text="Оформить приход", command=lambda: self.stock_operation("Приход")).grid(
            row=row, column=0, columnspan=2, sticky=tk.EW, padx=8, pady=2
        )
        row += 1
        ttk.Button(self.form_frame, text="Оформить расход", command=lambda: self.stock_operation("Расход")).grid(
            row=row, column=0, columnspan=2, sticky=tk.EW, padx=8, pady=2
        )

    def create_search(self, parent):
        row1 = ttk.Frame(parent)
        row1.pack(fill=tk.X, padx=6, pady=4)

        ttk.Label(row1, text="Поле поиска").pack(side=tk.LEFT)
        self.search_field = ttk.Combobox(row1, values=["Артикул", "Название", "Производитель"], state="readonly", width=14)
        self.search_field.set("Название")
        self.search_field.pack(side=tk.LEFT, padx=4)
        self.search_entry = ttk.Entry(row1, width=24)
        self.search_entry.pack(side=tk.LEFT)
        self.search_entry.bind("<KeyRelease>", lambda event: self.refresh_product_table())
        ttk.Button(row1, text="Найти", command=self.refresh_product_table).pack(side=tk.LEFT, padx=4)
        ttk.Button(row1, text="Показать все", command=self.show_all).pack(side=tk.LEFT)

        row2 = ttk.Frame(parent)
        row2.pack(fill=tk.X, padx=6, pady=4)

        ttk.Label(row2, text="Категория").pack(side=tk.LEFT)
        self.category_filter = ttk.Combobox(row2, values=["Все"] + CATEGORIES, state="readonly", width=24)
        self.category_filter.set("Все")
        self.category_filter.pack(side=tk.LEFT, padx=4)
        self.category_filter.bind("<<ComboboxSelected>>", lambda event: self.refresh_product_table())

        ttk.Label(row2, text="Наличие").pack(side=tk.LEFT, padx=(8, 0))
        self.stock_filter = ttk.Combobox(row2, values=["Все", "В наличии", "Нет в наличии", "Ниже минимума"], state="readonly", width=16)
        self.stock_filter.set("Все")
        self.stock_filter.pack(side=tk.LEFT, padx=4)
        self.stock_filter.bind("<<ComboboxSelected>>", lambda event: self.refresh_product_table())

        ttk.Label(row2, text="Сортировка").pack(side=tk.LEFT, padx=(8, 0))
        self.sort_field = ttk.Combobox(row2, values=["Название", "Цена", "Количество"], state="readonly", width=12)
        self.sort_field.set("Название")
        self.sort_field.pack(side=tk.LEFT, padx=4)
        self.sort_field.bind("<<ComboboxSelected>>", lambda event: self.refresh_product_table())
        ttk.Button(row2, text="Сортировать", command=self.refresh_product_table).pack(side=tk.LEFT)

    def create_product_table(self, parent):
        columns = ("Артикул", "Название", "Категория", "Производитель", "Цена", "Количество", "Стоимость")
        self.product_tree = ttk.Treeview(parent, columns=columns, show="headings", height=12)
        widths = (90, 160, 150, 130, 90, 100, 100)
        for column, width in zip(columns, widths):
            self.product_tree.heading(column, text=column)
            self.product_tree.column(column, width=width, minwidth=70, anchor=tk.W)
        self.product_tree.tag_configure("low_stock", background="#ffc7c7")

        y_scroll = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.product_tree.yview)
        x_scroll = ttk.Scrollbar(parent, orient=tk.HORIZONTAL, command=self.product_tree.xview)
        self.product_tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.product_tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)
        self.product_tree.bind("<<TreeviewSelect>>", lambda event: None)

    def create_operation_area(self, parent):
        frame = ttk.LabelFrame(parent, text="Журнал операций")
        frame.pack(fill=tk.BOTH, expand=True, pady=(6, 0))

        columns = ("Дата", "Артикул", "Название", "Операция", "Количество", "Остаток")
        self.operation_tree = ttk.Treeview(frame, columns=columns, show="headings", height=6)
        widths = (140, 90, 180, 110, 90, 90)
        for column, width in zip(columns, widths):
            self.operation_tree.heading(column, text=column)
            self.operation_tree.column(column, width=width, minwidth=70)

        y_scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.operation_tree.yview)
        x_scroll = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=self.operation_tree.xview)
        self.operation_tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
        self.operation_tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        buttons = ttk.Frame(parent)
        buttons.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(buttons, text="Сформировать отчёт", command=self.create_report).pack(side=tk.LEFT)
        ttk.Button(buttons, text="Список на закупку", command=self.show_restock_list).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Сохранить отчёт в текстовый файл", command=self.save_report).pack(side=tk.LEFT)

    def validate_product(self, require_unit=True):
        sku = self.entries["sku"].get().strip()
        name = self.entries["name"].get().strip()
        manufacturer = self.entries["manufacturer"].get().strip()
        price_text = self.entries["price"].get().strip().replace(",", ".")
        quantity_text = self.entries["quantity"].get().strip().replace(",", ".")
        minimum_text = self.entries["minimum"].get().strip().replace(",", ".")
        date_text = self.entries["date"].get().strip()

        if not sku or not name:
            messagebox.showerror("Ошибка", "Артикул и название обязательны.")
            return None
        if sku in self.products and getattr(self, "_editing_sku", None) != sku:
            messagebox.showerror("Ошибка", "Товар с таким артикулом уже существует.")
            return None
        try:
            price = float(price_text)
            quantity = float(quantity_text)
            minimum = float(minimum_text)
        except ValueError:
            messagebox.showerror("Ошибка", "Цена, количество и минимальный остаток должны быть числами.")
            return None
        if price <= 0 or quantity <= 0:
            messagebox.showerror("Ошибка", "Цена и количество должны быть положительными числами.")
            return None
        if minimum < 0:
            messagebox.showerror("Ошибка", "Минимальный остаток не может быть отрицательным.")
            return None
        try:
            datetime.strptime(date_text, "%d.%m.%Y")
        except ValueError:
            messagebox.showerror("Ошибка", "Дата должна быть в формате ДД.ММ.ГГГГ.")
            return None
        unit = self.unit_combo.get()
        if require_unit and not unit:
            messagebox.showerror("Ошибка", "Выберите единицу измерения.")
            return None

        return {
            "sku": sku,
            "name": name,
            "category": self.category_combo.get(),
            "manufacturer": manufacturer,
            "price": price,
            "quantity": quantity,
            "minimum": minimum,
            "unit": unit,
            "date": date_text,
        }

    def add_product(self):
        product = self.validate_product()
        if product is None:
            return
        sku = product["sku"]
        self.products[sku] = product
        self.log_operation(sku, product["name"], "Добавление", product["quantity"], product["quantity"])
        self.save_data()
        self.clear_form()
        self.refresh_product_table()
        messagebox.showinfo("Успех", "Товар добавлен.")

    def edit_product(self):
        selection = self.product_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите товар для изменения.")
            return
        old_sku = self.product_tree.item(selection[0], "values")[0]
        if not hasattr(self, "_editing_sku") or self._editing_sku != old_sku:
            product = self.products[old_sku]
            self.entries["sku"].delete(0, tk.END)
            self.entries["sku"].insert(0, product["sku"])
            self.entries["name"].delete(0, tk.END)
            self.entries["name"].insert(0, product["name"])
            self.entries["manufacturer"].delete(0, tk.END)
            self.entries["manufacturer"].insert(0, product["manufacturer"])
            self.entries["price"].delete(0, tk.END)
            self.entries["price"].insert(0, str(product["price"]))
            self.entries["quantity"].delete(0, tk.END)
            self.entries["quantity"].insert(0, str(product["quantity"]))
            self.entries["minimum"].delete(0, tk.END)
            self.entries["minimum"].insert(0, str(product["minimum"]))
            self.entries["date"].delete(0, tk.END)
            self.entries["date"].insert(0, product["date"])
            self.category_combo.set(product["category"])
            self.unit_combo.set(product["unit"])
            self._editing_sku = old_sku
            messagebox.showinfo("Редактирование", "Измените данные и снова нажмите «Изменить товар».")
            return

        product = self.validate_product()
        if product is None:
            return
        old_sku = self._editing_sku
        del self.products[old_sku]
        self.products[product["sku"]] = product
        self.log_operation(product["sku"], product["name"], "Изменение", product["quantity"], product["quantity"])
        del self._editing_sku
        self.save_data()
        self.clear_form()
        self.refresh_product_table()
        messagebox.showinfo("Успех", "Данные товара изменены.")

    def delete_product(self):
        selection = self.product_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите товар для удаления.")
            return
        sku = self.product_tree.item(selection[0], "values")[0]
        product = self.products[sku]
        if not messagebox.askyesno("Подтверждение", f"Удалить товар «{product['name']}»?"):
            return
        self.log_operation(sku, product["name"], "Удаление", 0, 0)
        del self.products[sku]
        if hasattr(self, "_editing_sku"):
            del self._editing_sku
        self.save_data()
        self.clear_form()
        self.refresh_product_table()
        messagebox.showinfo("Успех", "Товар удалён.")

    def stock_operation(self, operation):
        selection = self.product_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите товар.")
            return
        sku = self.product_tree.item(selection[0], "values")[0]
        try:
            amount = float(self.operation_quantity.get().strip().replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Количество операции должно быть числом.")
            return
        if amount <= 0:
            messagebox.showerror("Ошибка", "Количество операции должно быть положительным.")
            return

        product = self.products[sku]
        if operation == "Приход":
            product["quantity"] += amount
        else:
            if amount > product["quantity"]:
                messagebox.showerror("Ошибка", "Недостаточно товара на складе.")
                return
            product["quantity"] -= amount
        self.log_operation(sku, product["name"], operation, amount, product["quantity"])
        self.save_data()
        self.operation_quantity.delete(0, tk.END)
        self.refresh_product_table()
        self.report_low_stock()
        messagebox.showinfo("Успех", f"Операция «{operation}» выполнена.")

    def refresh_product_table(self):
        for item in self.product_tree.get_children():
            self.product_tree.delete(item)

        query = self.search_entry.get().strip().lower()
        search_map = {
            "Артикул": "sku",
            "Название": "name",
            "Производитель": "manufacturer",
        }
        search_key = search_map[self.search_field.get()]
        category_filter = self.category_filter.get()
        stock_filter = self.stock_filter.get()

        filtered = []
        for product in self.products.values():
            if query and query not in str(product[search_key]).lower():
                continue
            if category_filter != "Все" and product["category"] != category_filter:
                continue
            if stock_filter == "В наличии" and product["quantity"] <= 0:
                continue
            if stock_filter == "Нет в наличии" and product["quantity"] != 0:
                continue
            if stock_filter == "Ниже минимума" and product["quantity"] >= product["minimum"]:
                continue
            filtered.append(product)

        sort_key = {"Название": "name", "Цена": "price", "Количество": "quantity"}[self.sort_field.get()]
        filtered.sort(key=lambda item: item[sort_key].lower() if isinstance(item[sort_key], str) else item[sort_key])

        for product in filtered:
            cost = product["price"] * product["quantity"]
            tags = ("low_stock",) if product["quantity"] < product["minimum"] else ()
            self.product_tree.insert(
                "",
                tk.END,
                values=(
                    product["sku"],
                    product["name"],
                    product["category"],
                    product["manufacturer"],
                    f"{product['price']:.2f}",
                    f"{product['quantity']:g}",
                    f"{cost:.2f}",
                ),
                tags=tags,
            )

        total_units = sum(product["quantity"] for product in self.products.values())
        total_cost = sum(product["price"] * product["quantity"] for product in self.products.values())
        self.names_label.config(text=f"Наименований: {len(self.products)}")
        self.units_label.config(text=f"Всего единиц: {total_units:g}")
        self.cost_label.config(text=f"Общая стоимость: {total_cost:.2f}")
        self.refresh_operation_table()
        self.report_low_stock()

    def show_all(self):
        self.search_entry.delete(0, tk.END)
        self.category_filter.set("Все")
        self.stock_filter.set("Все")
        self.refresh_product_table()

    def clear_form(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        self.category_combo.set(CATEGORIES[0])
        self.unit_combo.set(UNITS[0])
        self.entries["date"].insert(0, datetime.now().strftime("%d.%m.%Y"))
        self.entries["minimum"].insert(0, "0")
        if hasattr(self, "_editing_sku"):
            del self._editing_sku

    def log_operation(self, sku, name, operation, amount, balance):
        self.operations.append({
            "date": datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
            "sku": sku,
            "name": name,
            "operation": operation,
            "amount": amount,
            "balance": balance,
        })

    def refresh_operation_table(self):
        for item in self.operation_tree.get_children():
            self.operation_tree.delete(item)
        for operation in reversed(self.operations[-200:]):
            self.operation_tree.insert(
                "",
                tk.END,
                values=(
                    operation["date"],
                    operation["sku"],
                    operation["name"],
                    operation["operation"],
                    f"{float(operation['amount']):g}",
                    f"{float(operation['balance']):g}",
                ),
            )

    def get_low_stock(self):
        return [product for product in self.products.values() if product["quantity"] < product["minimum"]]

    def get_out_of_stock(self):
        return [product for product in self.products.values() if product["quantity"] == 0]

    def report_low_stock(self):
        low = self.get_low_stock()
        if low:
            names = ", ".join(product["name"] for product in low)
            self.status_label.config(text=f"Внимание: низкий остаток — {names}")
        else:
            self.status_label.config(text="Готово")

    def show_restock_list(self):
        low = self.get_low_stock()
        if not low:
            messagebox.showinfo("Закупка", "Нет товаров с остатком ниже минимального.")
            return
        lines = ["Список товаров для закупки:"]
        for product in low:
            needed = max(product["minimum"] - product["quantity"], 0)
            lines.append(
                f"- {product['sku']} | {product['name']} | Остаток: {product['quantity']:g} "
                f"| Минимум: {product['minimum']:g} | Рекомендовано: {needed:g}"
            )
        messagebox.showwarning("Закупка", "\n".join(lines))

    def show_details(self):
        selection = self.product_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите товар.")
            return
        sku = self.product_tree.item(selection[0], "values")[0]
        product = self.products[sku]

        window = tk.Toplevel(self)
        window.title("Подробности товара")
        window.geometry("620x480")
        window.transient(self)

        details = [
            ("Артикул", product["sku"]),
            ("Название", product["name"]),
            ("Категория", product["category"]),
            ("Производитель", product["manufacturer"]),
            ("Цена", f"{product['price']:.2f}"),
            ("Количество", f"{product['quantity']:g}"),
            ("Единица измерения", product["unit"]),
            ("Минимальный остаток", f"{product['minimum']:g}"),
            ("Дата поступления", product["date"]),
            ("Стоимость", f"{product['price'] * product['quantity']:.2f}"),
        ]
        frame = ttk.LabelFrame(window, text="Полные сведения")
        frame.pack(fill=tk.X, padx=8, pady=8)
        for index, (label, value) in enumerate(details):
            ttk.Label(frame, text=f"{label}:").grid(row=index, column=0, sticky=tk.W, padx=8, pady=2)
            ttk.Label(frame, text=str(value)).grid(row=index, column=1, sticky=tk.W, padx=8, pady=2)

        history = ttk.LabelFrame(window, text="Последние операции")
        history.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        text = tk.Text(history, height=10, wrap=tk.NONE)
        text.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        relevant = [item for item in reversed(self.operations) if item["sku"] == sku][:10]
        if relevant:
            for item in relevant:
                text.insert(tk.END, f"{item['date']} | {item['operation']} | "
                                    f"{float(item['amount']):g} | Остаток: {float(item['balance']):g}\n")
        else:
            text.insert(tk.END, "Операций не найдено.")
        text.configure(state=tk.DISABLED)

    def build_report_text(self):
        total_units = sum(product["quantity"] for product in self.products.values())
        total_cost = sum(product["price"] * product["quantity"] for product in self.products.values())
        low = self.get_low_stock()
        out = self.get_out_of_stock()

        lines = [
            "ОТЧЁТ ПО СКЛАДУ",
            f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
            f"Количество наименований: {len(self.products)}",
            f"Общее количество единиц: {total_units:g}",
            f"Общая стоимость: {total_cost:.2f}",
            "",
            "Товары с низким остатком:",
        ]
        if low:
            lines.extend(
                f"- {p['sku']} | {p['name']} | Остаток: {p['quantity']:g} | Минимум: {p['minimum']:g}"
                for p in low
            )
        else:
            lines.append("- Нет товаров с низким остатком")

        lines.extend(["", "Отсутствующие товары:"])
        if out:
            lines.extend(f"- {p['sku']} | {p['name']}" for p in out)
        else:
            lines.append("- Нет отсутствующих товаров")
        return "\n".join(lines)

    def create_report(self):
        window = tk.Toplevel(self)
        window.title("Отчёт")
        window.geometry("700x500")
        text = tk.Text(window, wrap=tk.NONE)
        text.pack(fill=tk.BOTH, expand=True)
        text.insert(tk.END, self.build_report_text())
        text.configure(state=tk.DISABLED)

    def save_report(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Текстовый файл", "*.txt")],
            initialfile=f"отчет_{datetime.now().strftime('%Y-%m-%d')}.txt",
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as file:
                file.write(self.build_report_text())
            messagebox.showinfo("Успех", "Отчёт сохранён.")
        except Exception as error:
            messagebox.showerror("Ошибка", f"Не удалось сохранить отчёт: {error}")

    def save_data(self):
        try:
            with open(PRODUCTS_FILE, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=[
                    "sku", "name", "category", "manufacturer", "price",
                    "quantity", "minimum", "unit", "date"
                ])
                writer.writeheader()
                writer.writerows(self.products.values())
            with open(OPERATIONS_FILE, "w", newline="", encoding="utf-8-sig") as file:
                writer = csv.DictWriter(file, fieldnames=["date", "sku", "name", "operation", "amount", "balance"])
                writer.writeheader()
                writer.writerows(self.operations)
        except Exception as error:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить данные: {error}")

    def load_data(self):
        try:
            if os.path.exists(PRODUCTS_FILE):
                with open(PRODUCTS_FILE, "r", newline="", encoding="utf-8-sig") as file:
                    for row in csv.DictReader(file):
                        row["price"] = float(row["price"])
                        row["quantity"] = float(row["quantity"])
                        row["minimum"] = float(row["minimum"])
                        self.products[row["sku"]] = row
        except Exception as error:
            messagebox.showerror("Ошибка загрузки товаров", f"Не удалось загрузить товары: {error}")

        try:
            if os.path.exists(OPERATIONS_FILE):
                with open(OPERATIONS_FILE, "r", newline="", encoding="utf-8-sig") as file:
                    for row in csv.DictReader(file):
                        row["amount"] = float(row["amount"])
                        row["balance"] = float(row["balance"])
                        self.operations.append(row)
        except Exception as error:
            messagebox.showerror("Ошибка загрузки журнала", f"Не удалось загрузить журнал: {error}")


if __name__ == "__main__":
    app = InventoryApp()
    app.mainloop()
