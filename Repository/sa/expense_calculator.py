import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox


CATEGORIES = (
    "продукты",
    "транспорт",
    "коммунальные услуги",
    "развлечения",
    "образование",
    "здоровье",
    "одежда",
    "другие расходы",
)

PAYMENT_METHODS = ("наличные", "банковская карта", "перевод", "электронный кошелёк")
CSV_FIELDS = ["record_type", "number", "name", "category", "amount", "date", "payment", "note", "budget"]
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "расходы.csv")


class ExpenseStore:
    def __init__(self, data_file=DATA_FILE):
        self.data_file = data_file
        self.expenses = []
        self.budget = 0.0

    def load(self):
        if not os.path.exists(self.data_file):
            return

        try:
            with open(self.data_file, "r", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                if reader.fieldnames is None:
                    return
                if "record_type" not in reader.fieldnames:
                    reader.fieldnames = CSV_FIELDS
                    file.seek(0)
                    reader = csv.DictReader(file)

                loaded = []
                self.budget = 0.0
                for row in reader:
                    try:
                        record_type = (row.get("record_type") or "").strip()
                        if record_type == "budget":
                            self.budget = max(0.0, float(row.get("budget") or 0))
                        elif record_type in ("", "expense"):
                            amount = float(row.get("amount") or 0)
                            if amount <= 0:
                                continue
                            loaded.append({
                                "number": int(row.get("number") or len(loaded) + 1),
                                "name": (row.get("name") or "").strip(),
                                "category": (row.get("category") or "").strip(),
                                "amount": amount,
                                "date": (row.get("date") or "").strip(),
                                "payment": (row.get("payment") or "").strip(),
                                "note": (row.get("note") or "").strip(),
                            })
                    except (TypeError, ValueError):
                        continue

                if loaded or not os.path.exists(self.data_file):
                    self.expenses = loaded
        except (OSError, csv.Error):
            self.expenses = []
            self.budget = 0.0

    def save(self):
        try:
            with open(self.data_file, "w", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
                writer.writeheader()
                writer.writerow({
                    "record_type": "budget",
                    "number": "",
                    "name": "",
                    "category": "",
                    "amount": "",
                    "date": "",
                    "payment": "",
                    "note": "",
                    "budget": self.budget,
                })
                for expense in self.expenses:
                    writer.writerow({
                        "record_type": "expense",
                        "number": expense["number"],
                        "name": expense["name"],
                        "category": expense["category"],
                        "amount": expense["amount"],
                        "date": expense["date"],
                        "payment": expense["payment"],
                        "note": expense["note"],
                        "budget": "",
                    })
            return True
        except OSError:
            return False


class ExpenseCalculatorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Калькулятор расходов")
        self.geometry("1000x750")
        self.minsize(900, 650)

        self.store = ExpenseStore()
        self.store.load()
        self.next_number = max((e["number"] for e in self.store.expenses), default=0) + 1
        self.selected_number = None

        self._create_styles()
        self._create_layout()
        self._bind_events()
        self.apply_filters()
        self.update_statistics()

    def _create_styles(self):
        style = ttk.Style(self)
        style.configure("TLabel", padding=2)
        style.configure("TButton", padding=5)

    def _create_layout(self):
        main = ttk.Frame(self, padding=10)
        main.pack(fill="both", expand=True)

        form = ttk.LabelFrame(main, text="Форма расхода", padding=8)
        form.pack(fill="x")

        fields = [
            ("Название:", "name"),
            ("Сумма:", "amount"),
            ("Категория:", "category"),
            ("Дата (ДД.ММ.ГГГГ):", "date"),
            ("Способ оплаты:", "payment"),
            ("Примечание:", "note"),
        ]
        self.vars = {}
        for index, (label, key) in enumerate(fields):
            row, column = divmod(index, 3)
            ttk.Label(form, text=label).grid(row=row * 2, column=column, sticky="w", padx=5)
            var = tk.StringVar()
            self.vars[key] = var
            if key == "category":
                widget = ttk.Combobox(form, textvariable=var, values=CATEGORIES, state="readonly", width=22)
            elif key == "payment":
                widget = ttk.Combobox(form, textvariable=var, values=PAYMENT_METHODS, state="readonly", width=22)
            else:
                widget = ttk.Entry(form, textvariable=var, width=25)
            widget.grid(row=row * 2 + 1, column=column, sticky="ew", padx=5, pady=(0, 5))

        for column in range(3):
            form.columnconfigure(column, weight=1)

        form_buttons = ttk.Frame(form)
        form_buttons.grid(row=4, column=0, columnspan=3, pady=(5, 0), sticky="w")
        ttk.Button(form_buttons, text="Добавить расход", command=self.add_expense).pack(side="left", padx=3)
        ttk.Button(form_buttons, text="Изменить выбранное", command=self.edit_expense).pack(side="left", padx=3)
        ttk.Button(form_buttons, text="Удалить выбранное", command=self.delete_expense).pack(side="left", padx=3)
        ttk.Button(form_buttons, text="Очистить форму", command=self.clear_form).pack(side="left", padx=3)

        search = ttk.LabelFrame(main, text="Поиск, фильтрация и сортировка", padding=8)
        search.pack(fill="x", pady=(8, 0))

        ttk.Label(search, text="Поиск по названию:").grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        ttk.Entry(search, textvariable=self.search_var, width=28).grid(row=1, column=0, padx=(0, 8), sticky="ew")

        ttk.Label(search, text="Категория:").grid(row=0, column=1, sticky="w")
        self.filter_category = tk.StringVar()
        ttk.Combobox(search, textvariable=self.filter_category, values=("Все",) + CATEGORIES,
                     state="readonly", width=20).grid(row=1, column=1, padx=(0, 8))

        ttk.Label(search, text="Способ оплаты:").grid(row=0, column=2, sticky="w")
        self.filter_payment = tk.StringVar()
        ttk.Combobox(search, textvariable=self.filter_payment, values=("Все",) + PAYMENT_METHODS,
                     state="readonly", width=20).grid(row=1, column=2, padx=(0, 8))

        ttk.Label(search, text="Дата:").grid(row=0, column=3, sticky="w")
        self.filter_date = tk.StringVar()
        ttk.Entry(search, textvariable=self.filter_date, width=13).grid(row=1, column=3, padx=(0, 8))

        ttk.Label(search, text="Сумма от:").grid(row=0, column=4, sticky="w")
        ttk.Label(search, text="Сумма до:").grid(row=0, column=5, sticky="w")
        self.min_amount = tk.StringVar()
        self.max_amount = tk.StringVar()
        ttk.Entry(search, textvariable=self.min_amount, width=10).grid(row=1, column=4, padx=(0, 5))
        ttk.Entry(search, textvariable=self.max_amount, width=10).grid(row=1, column=5, padx=(0, 8))

        ttk.Label(search, text="Сортировка:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.sort_field = tk.StringVar(value="name")
        ttk.Combobox(search, textvariable=self.sort_field,
                     values=("name", "amount", "date", "category"), state="readonly", width=15).grid(
                         row=3, column=0, sticky="w")

        ttk.Label(search, text="Направление:").grid(row=2, column=1, sticky="w", pady=(8, 0))
        self.sort_direction = tk.StringVar(value="По возрастанию")
        ttk.Combobox(search, textvariable=self.sort_direction,
                     values=("По возрастанию", "По убыванию"), state="readonly", width=17).grid(
                         row=3, column=1, sticky="w")

        button_frame = ttk.Frame(search)
        button_frame.grid(row=3, column=2, columnspan=4, sticky="w", pady=(8, 0))
        ttk.Button(button_frame, text="Применить", command=self.apply_filters).pack(side="left", padx=3)
        ttk.Button(button_frame, text="Сбросить поиск", command=self.reset_search).pack(side="left", padx=3)
        ttk.Button(button_frame, text="Показать все", command=self.show_all).pack(side="left", padx=3)
        ttk.Button(button_frame, text="Статистика по категориям", command=self.show_category_statistics).pack(side="left", padx=3)

        table_frame = ttk.Frame(main)
        table_frame.pack(fill="both", expand=True, pady=(8, 0))

        columns = ("number", "name", "category", "amount", "date", "payment", "note")
        headings = ("Номер", "Название", "Категория", "Сумма", "Дата", "Способ оплаты", "Примечание")
        widths = (60, 180, 140, 100, 100, 140, 180)
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        for column, heading, width in zip(columns, headings, widths):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, anchor="w")

        vertical = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        bottom = ttk.Frame(main)
        bottom.pack(fill="x", pady=(8, 0))

        budget_frame = ttk.LabelFrame(bottom, text="Месячный бюджет", padding=8)
        budget_frame.pack(side="left", fill="x")
        ttk.Label(budget_frame, text="Бюджет:").pack(side="left")
        self.budget_var = tk.StringVar(value=self.format_number(self.store.budget))
        ttk.Entry(budget_frame, textvariable=self.budget_var, width=14).pack(side="left", padx=5)
        ttk.Button(budget_frame, text="Установить бюджет", command=self.set_budget).pack(side="left")

        ttk.Button(bottom, text="Очистить все данные", command=self.clear_all).pack(side="right")

        stats = ttk.LabelFrame(main, text="Итоги", padding=8)
        stats.pack(fill="x", pady=(8, 0))
        self.stat_vars = {key: tk.StringVar() for key in (
            "count", "total", "average", "max", "min", "budget", "balance")}
        labels = (
            ("count", "Количество записей:"),
            ("total", "Общая сумма:"),
            ("average", "Средняя сумма:"),
            ("max", "Самый крупный расход:"),
            ("min", "Самый маленький расход:"),
            ("budget", "Бюджет:"),
            ("balance", "Остаток:"),
        )
        for index, (key, label) in enumerate(labels):
            ttk.Label(stats, text=label).grid(row=0, column=index * 2, sticky="w", padx=(5, 2))
            label_widget = ttk.Label(stats, textvariable=self.stat_vars[key], font=("TkDefaultFont", 9, "bold"))
            label_widget.grid(row=0, column=index * 2 + 1, sticky="w", padx=(2, 8))
            if key == "balance":
                self.balance_label = label_widget

    def _bind_events(self):
        self.search_var.trace_add("write", lambda *_: self.apply_filters())
        self.filter_category.trace_add("write", lambda *_: self.apply_filters())
        self.filter_payment.trace_add("write", lambda *_: self.apply_filters())
        self.filter_date.trace_add("write", lambda *_: self.apply_filters())
        self.min_amount.trace_add("write", lambda *_: self.apply_filters())
        self.max_amount.trace_add("write", lambda *_: self.apply_filters())
        self.sort_field.trace_add("write", lambda *_: self.apply_filters())
        self.sort_direction.trace_add("write", lambda *_: self.apply_filters())
        self.tree.bind("<<TreeviewSelect>>", self.load_selected)

    @staticmethod
    def format_number(value):
        return f"{value:.2f}".replace(".00", "")

    @staticmethod
    def validate_date(value):
        import datetime
        try:
            datetime.datetime.strptime(value, "%d.%m.%Y")
            return True
        except ValueError:
            return False

    def clear_form(self):
        self.selected_number = None
        for var in self.vars.values():
            var.set("")
        if self.tree.selection():
            self.tree.selection_remove(self.tree.selection())

    def validate_expense(self):
        name = self.vars["name"].get().strip()
        amount_text = self.vars["amount"].get().strip().replace(",", ".")
        category = self.vars["category"].get().strip()
        date = self.vars["date"].get().strip()
        payment = self.vars["payment"].get().strip()
        note = self.vars["note"].get().strip()

        if not name or not amount_text or not category or not date or not payment:
            messagebox.showerror("Ошибка", "Заполните все обязательные поля.")
            return None
        try:
            amount = float(amount_text)
        except ValueError:
            messagebox.showerror("Ошибка", "Сумма должна быть числом.")
            return None
        if amount <= 0:
            messagebox.showerror("Ошибка", "Сумма должна быть положительным числом.")
            return None
        if category not in CATEGORIES:
            messagebox.showerror("Ошибка", "Выберите корректную категорию.")
            return None
        if payment not in PAYMENT_METHODS:
            messagebox.showerror("Ошибка", "Выберите корректный способ оплаты.")
            return None
        if not self.validate_date(date):
            messagebox.showerror("Ошибка", "Неверный формат даты. Используйте ДД.ММ.ГГГГ.")
            return None
        return {
            "name": name,
            "amount": amount,
            "category": category,
            "date": date,
            "payment": payment,
            "note": note,
        }

    def add_expense(self):
        data = self.validate_expense()
        if data is None:
            return
        data["number"] = self.next_number
        self.next_number += 1
        self.store.expenses.append(data)
        if not self.store.save():
            messagebox.showerror("Ошибка", "Не удалось сохранить данные в CSV-файл.")
        self.clear_form()
        self.apply_filters()
        self.update_statistics()

    def load_selected(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        values = self.tree.item(selection[0], "values")
        number = int(values[0])
        expense = next((item for item in self.store.expenses if item["number"] == number), None)
        if expense is None:
            return
        self.selected_number = number
        for key in ("name", "category", "date", "payment", "note"):
            self.vars[key].set(expense[key])
        self.vars["amount"].set(self.format_number(expense["amount"]))

    def edit_expense(self):
        if self.selected_number is None:
            messagebox.showerror("Ошибка", "Выберите запись для изменения.")
            return
        data = self.validate_expense()
        if data is None:
            return
        expense = next((item for item in self.store.expenses if item["number"] == self.selected_number), None)
        if expense is None:
            messagebox.showerror("Ошибка", "Выбранная запись не найдена.")
            return
        expense.update(data)
        if not self.store.save():
            messagebox.showerror("Ошибка", "Не удалось сохранить данные в CSV-файл.")
        self.clear_form()
        self.apply_filters()
        self.update_statistics()

    def delete_expense(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите запись для удаления.")
            return
        number = int(self.tree.item(selection[0], "values")[0])
        if not messagebox.askyesno("Подтверждение", "Удалить выбранный расход?"):
            return
        self.store.expenses = [item for item in self.store.expenses if item["number"] != number]
        if not self.store.save():
            messagebox.showerror("Ошибка", "Не удалось сохранить данные в CSV-файл.")
        self.clear_form()
        self.apply_filters()
        self.update_statistics()

    def set_budget(self):
        try:
            budget = float(self.budget_var.get().strip().replace(",", "."))
            if budget < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Бюджет должен быть неотрицательным числом.")
            return
        self.store.budget = budget
        if not self.store.save():
            messagebox.showerror("Ошибка", "Не удалось сохранить бюджет в CSV-файл.")
        self.update_statistics()

    def apply_filters(self):
        search = self.search_var.get().strip().lower()
        category = self.filter_category.get()
        payment = self.filter_payment.get()
        date = self.filter_date.get().strip()

        try:
            minimum = float(self.min_amount.get().strip().replace(",", ".")) if self.min_amount.get().strip() else None
        except ValueError:
            minimum = None
        try:
            maximum = float(self.max_amount.get().strip().replace(",", ".")) if self.max_amount.get().strip() else None
        except ValueError:
            maximum = None

        filtered = []
        for expense in self.store.expenses:
            if search and search not in expense["name"].lower():
                continue
            if category and category != "Все" and expense["category"] != category:
                continue
            if payment and payment != "Все" and expense["payment"] != payment:
                continue
            if date and date not in expense["date"]:
                continue
            if minimum is not None and expense["amount"] < minimum:
                continue
            if maximum is not None and expense["amount"] > maximum:
                continue
            filtered.append(expense)

        field = self.sort_field.get()
        reverse = self.sort_direction.get() == "По убыванию"
        try:
            if field == "date":
                filtered.sort(key=lambda item: tuple(map(int, item["date"].split(".")[::-1])), reverse=reverse)
            else:
                filtered.sort(key=lambda item: item[field], reverse=reverse)
        except (KeyError, ValueError):
            pass

        for item in self.tree.get_children():
            self.tree.delete(item)
        for expense in filtered:
            self.tree.insert("", "end", values=(
                expense["number"],
                expense["name"],
                expense["category"],
                self.format_number(expense["amount"]),
                expense["date"],
                expense["payment"],
                expense["note"],
            ))

    def reset_search(self):
        self.search_var.set("")

    def show_all(self):
        self.search_var.set("")
        self.filter_category.set("Все")
        self.filter_payment.set("Все")
        self.filter_date.set("")
        self.min_amount.set("")
        self.max_amount.set("")
        self.apply_filters()

    def update_statistics(self):
        expenses = self.store.expenses
        count = len(expenses)
        total = sum(item["amount"] for item in expenses)
        average = total / count if count else 0.0
        largest = max(expenses, key=lambda item: item["amount"]) if expenses else None
        smallest = min(expenses, key=lambda item: item["amount"]) if expenses else None
        balance = self.store.budget - total

        self.stat_vars["count"].set(str(count))
        self.stat_vars["total"].set(self.format_number(total) + " ₽")
        self.stat_vars["average"].set(self.format_number(average) + " ₽")
        self.stat_vars["max"].set(
            f'{self.format_number(largest["amount"])} ₽ ({largest["name"]})' if largest else "нет")
        self.stat_vars["min"].set(
            f'{self.format_number(smallest["amount"])} ₽ ({smallest["name"]})' if smallest else "нет")
        self.stat_vars["budget"].set(self.format_number(self.store.budget) + " ₽")
        self.stat_vars["balance"].set(self.format_number(balance) + " ₽")

        if balance < 0:
            self.balance_label.configure(foreground="red")
            self.balance_label.after(100, lambda: messagebox.showwarning(
                "Превышение бюджета", f"Бюджет превышен на {self.format_number(-balance)} ₽"))
        else:
            self.balance_label.configure(foreground="black")

    def clear_all(self):
        if not messagebox.askyesno("Подтверждение", "Очистить все расходы и бюджет?"):
            return
        self.store.expenses = []
        self.store.budget = 0.0
        self.next_number = 1
        self.budget_var.set("")
        if not self.store.save():
            messagebox.showerror("Ошибка", "Не удалось сохранить изменения в CSV-файл.")
        self.clear_form()
        self.show_all()
        self.update_statistics()

    def show_category_statistics(self):
        window = tk.Toplevel(self)
        window.title("Статистика по категориям")
        window.geometry("550x450")
        window.transient(self)

        columns = ("category", "amount", "percent")
        tree = ttk.Treeview(window, columns=columns, show="headings")
        tree.heading("category", text="Категория")
        tree.heading("amount", text="Сумма")
        tree.heading("percent", text="Процент")
        tree.column("category", width=250)
        tree.column("amount", width=130)
        tree.column("percent", width=130)
        tree.pack(fill="both", expand=True, padx=10, pady=10)

        total = sum(item["amount"] for item in self.store.expenses)
        for category in CATEGORIES:
            amount = sum(item["amount"] for item in self.store.expenses if item["category"] == category)
            percent = amount / total * 100 if total else 0.0
            tree.insert("", "end", values=(category, f"{self.format_number(amount)} ₽", f"{percent:.2f}%"))


if __name__ == "__main__":
    app = ExpenseCalculatorApp()
    app.mainloop()
