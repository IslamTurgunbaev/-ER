import csv
import os
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime, timedelta


DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
CARS_FILE = os.path.join(DATA_DIR, "cars.csv")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.csv")

CAR_FIELDS = [
    "id", "brand", "model", "plate", "year", "color", "daily_price",
    "car_class", "gearbox", "status"
]
ORDER_FIELDS = [
    "id", "fio", "iin", "phone", "license", "age", "experience",
    "brand", "model", "car_id", "plate", "start_date", "end_date",
    "days", "base_cost", "services_cost", "discount", "penalty",
    "total", "status", "actual_return", "services"
]

DEFAULT_CARS = [
    ("Toyota", "Camry", "01A 777 AA", "2022", "Белый", 18000, "Комфорт", "Автомат"),
    ("Toyota", "Corolla", "02B 234 BB", "2021", "Чёрный", 14000, "Эконом", "Автомат"),
    ("Toyota", "Land Cruiser", "03C 880 CC", "2023", "Серебристый", 42000, "Внедорожник", "Автомат"),
    ("Hyundai", "Solaris", "04D 401 DD", "2021", "Красный", 12000, "Эконом", "Механика"),
    ("Hyundai", "Sonata", "05E 555 EE", "2022", "Синий", 17000, "Комфорт", "Автомат"),
    ("Kia", "K5", "06F 222 FF", "2023", "Белый", 20000, "Бизнес", "Автомат"),
    ("Kia", "Rio", "07G 333 GG", "2020", "Серый", 11000, "Эконом", "Механика"),
    ("BMW", "5 Series", "08H 505 HH", "2022", "Чёрный", 35000, "Бизнес", "Автомат"),
    ("Mercedes-Benz", "E-Class", "09I 220 II", "2023", "Белый", 38000, "Бизнес", "Автомат"),
    ("Jeep", "Grand Cherokee", "10J 911 JJ", "2021", "Зелёный", 39000, "Внедорожник", "Автомат"),
]

SERVICES = {
    "Детское кресло": 2500,
    "Навигатор": 1500,
    "Дополнительный водитель": 5000,
    "Расширенная страховка": 4000,
    "Доставка автомобиля": 8000,
}


def parse_date(value):
    value = value.strip()
    if not value:
        raise ValueError("Дата не указана")
    return datetime.strptime(value, "%Y-%m-%d").date()


def calculate_rental(base_price, days, selected_services, penalty=0):
    base = base_price * days
    if days >= 30:
        discount_rate = 0.15
    elif days >= 14:
        discount_rate = 0.10
    elif days >= 7:
        discount_rate = 0.05
    else:
        discount_rate = 0
    discount = round(base * discount_rate)
    services_cost = sum(SERVICES[name] for name in selected_services)
    total = base - discount + services_cost + penalty
    return base, services_cost, discount, total


class RentalApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Прокат автомобилей")
        self.root.geometry("1000x700")
        self.root.minsize(850, 600)

        os.makedirs(DATA_DIR, exist_ok=True)
        self.cars = self.load_cars()
        self.orders = self.load_orders()
        self.editing_order_id = None

        self.setup_variables()
        self.create_interface()
        self.refresh_catalog()
        self.refresh_orders()
        self.calculate_live()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def setup_variables(self):
        self.fio_var = tk.StringVar()
        self.iin_var = tk.StringVar()
        self.phone_var = tk.StringVar()
        self.license_var = tk.StringVar()
        self.age_var = tk.StringVar()
        self.experience_var = tk.StringVar()

        self.brand_var = tk.StringVar()
        self.model_var = tk.StringVar()
        self.class_var = tk.StringVar()
        self.gearbox_var = tk.StringVar()
        self.start_var = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        self.end_var = tk.StringVar(value=(date.today() + timedelta(days=1)).strftime("%Y-%m-%d"))

        self.search_var = tk.StringVar()
        self.filter_brand_var = tk.StringVar()
        self.filter_class_var = tk.StringVar()
        self.filter_status_var = tk.StringVar()

        self.base_label_var = tk.StringVar(value="0 ₸")
        self.services_label_var = tk.StringVar(value="0 ₸")
        self.discount_label_var = tk.StringVar(value="0 ₸")
        self.total_label_var = tk.StringVar(value="0 ₸")

        self.service_vars = {name: tk.BooleanVar(value=False) for name in SERVICES}

    def create_interface(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)

        main = ttk.Frame(self.root, padding=8)
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(2, weight=1)

        top = ttk.Frame(main)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(0, weight=1)
        top.columnconfigure(1, weight=1)

        self.create_client_frame(top)
        self.create_car_frame(top)
        self.create_rental_frame(main)
        self.create_orders_section(main)

    def create_client_frame(self, parent):
        frame = ttk.LabelFrame(parent, text="Клиент", padding=8)
        frame.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        frame.columnconfigure(1, weight=1)

        fields = [
            ("Ф. И. О.", self.fio_var),
            ("ИИН", self.iin_var),
            ("Телефон", self.phone_var),
            ("Водительское удостоверение", self.license_var),
            ("Возраст", self.age_var),
            ("Водительский стаж (лет)", self.experience_var),
        ]
        for row, (label, var) in enumerate(fields):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", pady=2)
            ttk.Entry(frame, textvariable=var).grid(row=row, column=1, sticky="ew", pady=2)

    def create_car_frame(self, parent):
        frame = ttk.LabelFrame(parent, text="Автомобиль и дополнительные услуги", padding=8)
        frame.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="Марка").grid(row=0, column=0, sticky="w", pady=2)
        brands = sorted({car["brand"] for car in self.cars})
        self.brand_combo = ttk.Combobox(frame, textvariable=self.brand_var, values=brands, state="readonly")
        self.brand_combo.grid(row=0, column=1, sticky="ew", pady=2)
        self.brand_combo.bind("<<ComboboxSelected>>", self.update_models)

        ttk.Label(frame, text="Модель").grid(row=1, column=0, sticky="w", pady=2)
        self.model_combo = ttk.Combobox(frame, textvariable=self.model_var, state="readonly")
        self.model_combo.grid(row=1, column=1, sticky="ew", pady=2)
        self.model_combo.bind("<<ComboboxSelected>>", self.on_model_selected)

        ttk.Label(frame, text="Класс").grid(row=2, column=0, sticky="w", pady=2)
        self.class_combo = ttk.Combobox(
            frame, textvariable=self.class_var,
            values=["Эконом", "Комфорт", "Бизнес", "Внедорожник"], state="readonly"
        )
        self.class_combo.grid(row=2, column=1, sticky="ew", pady=2)

        ttk.Label(frame, text="Коробка").grid(row=3, column=0, sticky="w", pady=2)
        self.gearbox_combo = ttk.Combobox(
            frame, textvariable=self.gearbox_var,
            values=["Автомат", "Механика"], state="readonly"
        )
        self.gearbox_combo.grid(row=3, column=1, sticky="ew", pady=2)

        for i, (name, var) in enumerate(self.service_vars.items(), start=4):
            ttk.Checkbutton(
                frame, text=f"{name} ({SERVICES[name]} ₸)",
                variable=var, command=self.calculate_live
            ).grid(row=i, column=0, columnspan=2, sticky="w", pady=1)

    def create_rental_frame(self, parent):
        frame = ttk.LabelFrame(parent, text="Срок аренды, расчёт и действия", padding=8)
        frame.grid(row=1, column=0, sticky="ew", pady=(6, 6))

        ttk.Label(frame, text="Дата начала (ГГГГ-ММ-ДД)").grid(row=0, column=0, sticky="w")
        start_entry = ttk.Entry(frame, textvariable=self.start_var)
        start_entry.grid(row=0, column=1, sticky="ew", padx=4)
        start_entry.bind("<KeyRelease>", lambda event: self.calculate_live())

        ttk.Label(frame, text="Дата возврата (ГГГГ-ММ-ДД)").grid(row=0, column=2, sticky="w", padx=(12, 0))
        end_entry = ttk.Entry(frame, textvariable=self.end_var)
        end_entry.grid(row=0, column=3, sticky="ew", padx=4)
        end_entry.bind("<KeyRelease>", lambda event: self.calculate_live())

        self.days_label = ttk.Label(frame, text="Дней: 0")
        self.days_label.grid(row=0, column=4, padx=10)

        ttk.Label(frame, text="Основная стоимость").grid(row=1, column=0, sticky="w")
        ttk.Label(frame, textvariable=self.base_label_var).grid(row=1, column=1, sticky="w")
        ttk.Label(frame, text="Услуги").grid(row=1, column=2, sticky="w")
        ttk.Label(frame, textvariable=self.services_label_var).grid(row=1, column=3, sticky="w")
        ttk.Label(frame, text="Скидка").grid(row=2, column=0, sticky="w")
        ttk.Label(frame, textvariable=self.discount_label_var).grid(row=2, column=1, sticky="w")
        ttk.Label(frame, text="ИТОГО", font=("TkDefaultFont", 10, "bold")).grid(row=2, column=2, sticky="w")
        ttk.Label(frame, textvariable=self.total_label_var, font=("TkDefaultFont", 11, "bold")).grid(row=2, column=3, sticky="w")

        buttons = ttk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=5, pady=(8, 0), sticky="ew")
        ttk.Button(buttons, text="Оформить аренду", command=self.create_order).pack(side="left", padx=3)
        ttk.Button(buttons, text="Изменить заказ", command=self.load_order_for_edit).pack(side="left", padx=3)
        ttk.Button(buttons, text="Сохранить изменения", command=self.save_order_edit).pack(side="left", padx=3)
        ttk.Button(buttons, text="Оформить возврат", command=self.return_car).pack(side="left", padx=3)
        ttk.Button(buttons, text="Отменить аренду", command=self.cancel_order).pack(side="left", padx=3)
        ttk.Button(buttons, text="Удалить запись", command=self.delete_order).pack(side="left", padx=3)
        ttk.Button(buttons, text="Очистить форму", command=self.clear_form).pack(side="left", padx=3)

        for col in range(5):
            frame.columnconfigure(col, weight=1)

    def create_orders_section(self, parent):
        frame = ttk.LabelFrame(parent, text="Каталог автомобилей и заказы", padding=8)
        frame.grid(row=2, column=0, sticky="nsew")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)
        frame.rowconfigure(3, weight=1)

        filters = ttk.Frame(frame)
        filters.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        ttk.Label(filters, text="Поиск").pack(side="left")
        ttk.Entry(filters, textvariable=self.search_var, width=24).pack(side="left", padx=4)
        ttk.Button(filters, text="Найти", command=self.apply_filters).pack(side="left", padx=2)
        ttk.Button(filters, text="Показать все", command=self.show_all).pack(side="left", padx=2)

        ttk.Label(filters, text="Марка").pack(side="left", padx=(10, 2))
        ttk.Combobox(filters, textvariable=self.filter_brand_var, width=12,
                     values=sorted({c["brand"] for c in self.cars}), state="readonly").pack(side="left")
        ttk.Label(filters, text="Класс").pack(side="left", padx=(5, 2))
        ttk.Combobox(filters, textvariable=self.filter_class_var, width=12,
                     values=["Эконом", "Комфорт", "Бизнес", "Внедорожник"], state="readonly").pack(side="left")
        ttk.Label(filters, text="Статус").pack(side="left", padx=(5, 2))
        ttk.Combobox(filters, textvariable=self.filter_status_var, width=12,
                     values=["Свободен", "Арендован"], state="readonly").pack(side="left")

        ttk.Label(frame, text="Каталог").grid(row=0, column=0, sticky="s")
        catalog_frame = ttk.Frame(frame)
        catalog_frame.grid(row=1, column=0, sticky="nsew")
        catalog_frame.columnconfigure(0, weight=1)
        catalog_frame.rowconfigure(0, weight=1)

        catalog_columns = ("Марка", "Модель", "Госномер", "Год", "Цвет", "Цена/сутки", "Класс", "Коробка", "Статус")
        self.catalog_tree = ttk.Treeview(catalog_frame, columns=catalog_columns, show="headings", height=4)
        widths = [90, 100, 100, 55, 75, 90, 90, 75, 85]
        for col, width in zip(catalog_columns, widths):
            self.catalog_tree.heading(col, text=col)
            self.catalog_tree.column(col, width=width, minwidth=55)
        cat_y = ttk.Scrollbar(catalog_frame, orient="vertical", command=self.catalog_tree.yview)
        cat_x = ttk.Scrollbar(catalog_frame, orient="horizontal", command=self.catalog_tree.xview)
        self.catalog_tree.configure(yscrollcommand=cat_y.set, xscrollcommand=cat_x.set)
        self.catalog_tree.grid(row=0, column=0, sticky="nsew")
        cat_y.grid(row=0, column=1, sticky="ns")
        cat_x.grid(row=1, column=0, sticky="ew")
        self.catalog_tree.bind("<<TreeviewSelect>>", self.on_catalog_selected)

        ttk.Label(frame, text="Заказы").grid(row=2, column=0, sticky="w")
        orders_frame = ttk.Frame(frame)
        orders_frame.grid(row=3, column=0, sticky="nsew")
        orders_frame.columnconfigure(0, weight=1)
        orders_frame.rowconfigure(0, weight=1)

        order_columns = ("Клиент", "Автомобиль", "Госномер", "Дата начала", "Дата возврата", "Дней", "Сумма", "Статус")
        self.orders_tree = ttk.Treeview(orders_frame, columns=order_columns, show="headings", height=5)
        order_widths = [150, 150, 100, 95, 95, 55, 100, 90]
        for col, width in zip(order_columns, order_widths):
            self.orders_tree.heading(col, text=col)
            self.orders_tree.column(col, width=width, minwidth=55)
        ord_y = ttk.Scrollbar(orders_frame, orient="vertical", command=self.orders_tree.yview)
        ord_x = ttk.Scrollbar(orders_frame, orient="horizontal", command=self.orders_tree.xview)
        self.orders_tree.configure(yscrollcommand=ord_y.set, xscrollcommand=ord_x.set)
        self.orders_tree.grid(row=0, column=0, sticky="nsew")
        ord_y.grid(row=0, column=1, sticky="ns")
        ord_x.grid(row=1, column=0, sticky="ew")
        self.orders_tree.bind("<Double-1>", lambda event: self.show_order_details())

    def load_cars(self):
        if not os.path.exists(CARS_FILE):
            cars = []
            for index, car in enumerate(DEFAULT_CARS, start=1):
                brand, model, plate, year, color, price, car_class, gearbox = car
                cars.append({
                    "id": str(index), "brand": brand, "model": model, "plate": plate,
                    "year": year, "color": color, "daily_price": str(price),
                    "car_class": car_class, "gearbox": gearbox, "status": "Свободен"
                })
            self.save_cars(cars)
            return cars
        try:
            with open(CARS_FILE, "r", encoding="utf-8-sig", newline="") as file:
                return list(csv.DictReader(file))
        except (OSError, csv.Error) as error:
            messagebox.showerror("Ошибка чтения", f"Не удалось загрузить каталог: {error}")
            return []

    def load_orders(self):
        if not os.path.exists(ORDERS_FILE):
            return []
        try:
            with open(ORDERS_FILE, "r", encoding="utf-8-sig", newline="") as file:
                return list(csv.DictReader(file))
        except (OSError, csv.Error) as error:
            messagebox.showerror("Ошибка чтения", f"Не удалось загрузить заказы: {error}")
            return []

    def save_cars(self, cars=None):
        cars = self.cars if cars is None else cars
        temp_file = CARS_FILE + ".tmp"
        try:
            with open(temp_file, "w", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=CAR_FIELDS)
                writer.writeheader()
                writer.writerows(cars)
            os.replace(temp_file, CARS_FILE)
        except (OSError, csv.Error) as error:
            messagebox.showerror("Ошибка записи", f"Не удалось сохранить автомобили: {error}")

    def save_orders(self):
        temp_file = ORDERS_FILE + ".tmp"
        try:
            with open(temp_file, "w", encoding="utf-8-sig", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=ORDER_FIELDS)
                writer.writeheader()
                writer.writerows(self.orders)
            os.replace(temp_file, ORDERS_FILE)
        except (OSError, csv.Error) as error:
            messagebox.showerror("Ошибка записи", f"Не удалось сохранить заказы: {error}")

    def update_models(self, event=None):
        brand = self.brand_var.get()
        models = sorted({
            car["model"] for car in self.cars
            if car["brand"] == brand
        })
        self.model_combo.configure(values=models)
        self.model_var.set("")
        self.class_var.set("")
        self.gearbox_var.set("")
        self.calculate_live()

    def on_model_selected(self, event=None):
        brand = self.brand_var.get()
        model = self.model_var.get()
        matches = [car for car in self.cars if car["brand"] == brand and car["model"] == model]
        if matches:
            car = matches[0]
            self.class_var.set(car["car_class"])
            self.gearbox_var.set(car["gearbox"])
        self.calculate_live()

    def on_catalog_selected(self, event=None):
        selection = self.catalog_tree.selection()
        if not selection:
            return
        values = self.catalog_tree.item(selection[0], "values")
        if not values:
            return
        plate = values[2]
        car = next((item for item in self.cars if item["plate"] == plate), None)
        if car:
            self.brand_var.set(car["brand"])
            self.update_models()
            self.model_var.set(car["model"])
            self.class_var.set(car["car_class"])
            self.gearbox_var.set(car["gearbox"])
            self.calculate_live()

    def get_selected_car(self):
        brand = self.brand_var.get()
        model = self.model_var.get()
        car_class = self.class_var.get()
        gearbox = self.gearbox_var.get()
        matches = [
            car for car in self.cars
            if car["brand"] == brand and car["model"] == model
            and car["car_class"] == car_class and car["gearbox"] == gearbox
        ]
        if len(matches) == 1:
            return matches[0]
        if matches:
            return matches[0]
        return None

    def get_rental_dates_and_days(self, allow_past=False):
        try:
            start = parse_date(self.start_var.get())
            end = parse_date(self.end_var.get())
            today = date.today()
            if start < today and not allow_past:
                raise ValueError("Дата начала не может быть прошедшей")
            if end <= start:
                raise ValueError("Дата возврата должна быть позже даты начала")
            days = (end - start).days
            if days < 1:
                raise ValueError("Количество дней должно быть положительным")
            return start, end, days
        except (ValueError, TypeError) as error:
            return None, None, 0, str(error)

    def calculate_live(self):
        try:
            date_result = self.get_rental_dates_and_days()
            if len(date_result) == 4:
                _, _, days, _ = date_result
            else:
                _, _, days = date_result
        except Exception:
            days = 0

        car = self.get_selected_car()
        selected_services = [name for name, var in self.service_vars.items() if var.get()]
        if car and days > 0:
            base, services, discount, total = calculate_rental(
                int(car["daily_price"]), days, selected_services
            )
            self.base_label_var.set(f"{base} ₸")
            self.services_label_var.set(f"{services} ₸")
            self.discount_label_var.set(f"{discount} ₸")
            self.total_label_var.set(f"{total} ₸")
        else:
            self.base_label_var.set("0 ₸")
            self.services_label_var.set(str(sum(SERVICES[name] for name in selected_services) or 0) + " ₸")
            self.discount_label_var.set("0 ₸")
            self.total_label_var.set("0 ₸")
        self.days_label.configure(text=f"Дней: {days}")

    def validate_form(self, allow_past=False, allowed_rented_car_id=None):
        if not all([
            self.fio_var.get().strip(), self.iin_var.get().strip(),
            self.phone_var.get().strip(), self.license_var.get().strip(),
            self.age_var.get().strip(), self.experience_var.get().strip()
        ]):
            raise ValueError("Заполните все обязательные поля клиента")

        iin = self.iin_var.get().strip()
        if not iin.isdigit() or len(iin) != 12:
            raise ValueError("ИИН должен содержать ровно 12 цифр")

        try:
            age = int(self.age_var.get().strip())
            experience = int(self.experience_var.get().strip())
        except ValueError:
            raise ValueError("Возраст и стаж должны быть целыми числами")
        if age < 21:
            raise ValueError("Клиент должен быть не младше 21 года")
        if experience < 2:
            raise ValueError("Водительский стаж должен быть не менее 2 лет")

        car = self.get_selected_car()
        if car is None:
            raise ValueError("Выберите автомобиль")
        if car["status"] != "Свободен" and car["id"] != allowed_rented_car_id:
            raise ValueError("Выбранный автомобиль сейчас арендован")

        date_result = self.get_rental_dates_and_days(allow_past=allow_past)
        if len(date_result) == 4:
            _, _, _, error = date_result
            raise ValueError(error)
        start, end, days = date_result
        return car, start, end, days

    def create_order(self):
        try:
            car, start, end, days = self.validate_form()
        except ValueError as error:
            messagebox.showerror("Ошибка оформления", str(error))
            return

        selected_services = [name for name, var in self.service_vars.items() if var.get()]
        base, services, discount, total = calculate_rental(
            int(car["daily_price"]), days, selected_services
        )
        order_id = str(max([int(o["id"]) for o in self.orders if o["id"].isdigit()] or [0]) + 1)
        order = {
            "id": order_id,
            "fio": self.fio_var.get().strip(),
            "iin": self.iin_var.get().strip(),
            "phone": self.phone_var.get().strip(),
            "license": self.license_var.get().strip(),
            "age": self.age_var.get().strip(),
            "experience": self.experience_var.get().strip(),
            "brand": car["brand"],
            "model": car["model"],
            "car_id": car["id"],
            "plate": car["plate"],
            "start_date": start.strftime("%Y-%m-%d"),
            "end_date": end.strftime("%Y-%m-%d"),
            "days": str(days),
            "base_cost": str(base),
            "services_cost": str(services),
            "discount": str(discount),
            "penalty": "0",
            "total": str(total),
            "status": "Активен",
            "actual_return": "",
            "services": "|".join(selected_services),
        }
        self.orders.append(order)
        car["status"] = "Арендован"
        self.save_cars()
        self.save_orders()
        self.refresh_catalog()
        self.refresh_orders()
        self.clear_form()
        messagebox.showinfo("Успешно", f"Аренда оформлена.\nИтоговая сумма: {total} ₸")

    def get_selected_order(self):
        selection = self.orders_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите заказ в таблице")
            return None
        order_id = selection[0]
        return next((order for order in self.orders if order["id"] == order_id), None)

    def load_order_for_edit(self):
        selection = self.orders_tree.selection()
        if not selection:
            messagebox.showerror("Ошибка", "Выберите заказ в таблице")
            return
        order_id = selection[0]
        order = next((item for item in self.orders if item["id"] == order_id), None)
        if not order:
            return
        if order["status"] != "Активен":
            messagebox.showerror("Ошибка", "Изменять можно только активный заказ")
            return

        self.editing_order_id = order["id"]
        self.fio_var.set(order["fio"])
        self.iin_var.set(order["iin"])
        self.phone_var.set(order["phone"])
        self.license_var.set(order["license"])
        self.age_var.set(order["age"])
        self.experience_var.set(order["experience"])
        self.brand_var.set(order["brand"])
        self.update_models()
        self.model_var.set(order["model"])
        self.class_var.set(next((c["car_class"] for c in self.cars if c["id"] == order["car_id"]), ""))
        self.gearbox_var.set(next((c["gearbox"] for c in self.cars if c["id"] == order["car_id"]), ""))
        self.start_var.set(order["start_date"])
        self.end_var.set(order["end_date"])
        selected = set(order["services"].split("|")) if order["services"] else set()
        for name, var in self.service_vars.items():
            var.set(name in selected)
        self.calculate_live()
        messagebox.showinfo("Редактирование", "Данные заказа загружены в форму")

    def save_order_edit(self):
        if not self.editing_order_id:
            messagebox.showerror("Ошибка", "Сначала выберите «Изменить заказ»")
            return
        try:
            new_car, start, end, days = self.validate_form_for_edit()
        except ValueError as error:
            messagebox.showerror("Ошибка изменения", str(error))
            return

        order = next((item for item in self.orders if item["id"] == self.editing_order_id), None)
        if not order:
            messagebox.showerror("Ошибка", "Заказ не найден")
            return
        old_car = next((item for item in self.cars if item["id"] == order["car_id"]), None)
        if old_car:
            old_car["status"] = "Свободен"
        new_car["status"] = "Арендован"

        selected_services = [name for name, var in self.service_vars.items() if var.get()]
        base, services, discount, total = calculate_rental(
            int(new_car["daily_price"]), days, selected_services
        )
        order.update({
            "fio": self.fio_var.get().strip(),
            "iin": self.iin_var.get().strip(),
            "phone": self.phone_var.get().strip(),
            "license": self.license_var.get().strip(),
            "age": self.age_var.get().strip(),
            "experience": self.experience_var.get().strip(),
            "brand": new_car["brand"],
            "model": new_car["model"],
            "car_id": new_car["id"],
            "plate": new_car["plate"],
            "start_date": start.strftime("%Y-%m-%d"),
            "end_date": end.strftime("%Y-%m-%d"),
            "days": str(days),
            "base_cost": str(base),
            "services_cost": str(services),
            "discount": str(discount),
            "penalty": "0",
            "total": str(total),
            "services": "|".join(selected_services),
        })
        self.save_cars()
        self.save_orders()
        self.refresh_catalog()
        self.refresh_orders()
        self.editing_order_id = None
        self.clear_form()
        messagebox.showinfo("Успешно", "Заказ изменён")

    def validate_form_for_edit(self):
        order = next(
            (item for item in self.orders if item["id"] == self.editing_order_id),
            None
        )
        allowed_car_id = order["car_id"] if order else None
        car, start, end, days = self.validate_form(
            allow_past=True,
            allowed_rented_car_id=allowed_car_id
        )
        return car, start, end, days

    def return_car(self):
        order = self.get_selected_order()
        if not order:
            return
        if order["status"] != "Активен":
            messagebox.showerror("Ошибка", "Повторное оформление возврата запрещено")
            return
        actual = date.today()
        planned = parse_date(order["end_date"])
        overdue_days = max((actual - planned).days, 0)

        car = next((item for item in self.cars if item["id"] == order["car_id"]), None)
        if car:
            car["status"] = "Свободен"
        daily_price = int(car["daily_price"]) if car else 0
        penalty = round(overdue_days * daily_price * 1.5)
        order["penalty"] = str(penalty)
        order["total"] = str(int(order["total"]) + penalty)
        order["status"] = "Завершён"
        order["actual_return"] = actual.strftime("%Y-%m-%d")
        self.save_cars()
        self.save_orders()
        self.refresh_catalog()
        self.refresh_orders()
        if overdue_days:
            messagebox.showwarning(
                "Просрочка",
                f"Просрочка: {overdue_days} дн.\nНачислен штраф: {penalty} ₸"
            )
        else:
            messagebox.showinfo("Успешно", "Автомобиль возвращён")

    def cancel_order(self):
        order = self.get_selected_order()
        if not order:
            return
        if order["status"] != "Активен":
            messagebox.showerror("Ошибка", "Можно отменить только активный заказ")
            return
        if not messagebox.askyesno("Подтверждение", "Отменить выбранную аренду?"):
            return
        order["status"] = "Отменён"
        car = next((item for item in self.cars if item["id"] == order["car_id"]), None)
        if car:
            car["status"] = "Свободен"
        self.save_cars()
        self.save_orders()
        self.refresh_catalog()
        self.refresh_orders()
        messagebox.showinfo("Успешно", "Аренда отменена")

    def delete_order(self):
        order = self.get_selected_order()
        if not order:
            return
        if not messagebox.askyesno("Подтверждение", "Удалить выбранную запись?"):
            return
        if order["status"] == "Активен":
            car = next((item for item in self.cars if item["id"] == order["car_id"]), None)
            if car:
                car["status"] = "Свободен"
        self.orders.remove(order)
        self.save_cars()
        self.save_orders()
        self.refresh_catalog()
        self.refresh_orders()

    def show_order_details(self):
        order = self.get_selected_order()
        if not order:
            return
        details = tk.Toplevel(self.root)
        details.title("Подробности заказа")
        details.geometry("420x440")
        details.transient(self.root)
        details.grab_set()

        fields = [
            ("Клиент", order["fio"]),
            ("ИИН", order["iin"]),
            ("Телефон", order["phone"]),
            ("Удостоверение", order["license"]),
            ("Автомобиль", f'{order["brand"]} {order["model"]}'),
            ("Госномер", order["plate"]),
            ("Даты", f'{order["start_date"]} — {order["end_date"]}'),
            ("Дней", order["days"]),
            ("Основная стоимость", f'{order["base_cost"]} ₸'),
            ("Услуги", f'{order["services_cost"]} ₸'),
            ("Скидка", f'{order["discount"]} ₸'),
            ("Штраф", f'{order["penalty"]} ₸'),
            ("Итого", f'{order["total"]} ₸'),
            ("Статус", order["status"]),
            ("Фактический возврат", order["actual_return"] or "—"),
            ("Доп. услуги", order["services"].replace("|", ", ") or "Нет"),
        ]
        for row, (label, value) in enumerate(fields):
            ttk.Label(details, text=label + ":").grid(row=row, column=0, sticky="nw", padx=10, pady=3)
            ttk.Label(details, text=value, wraplength=260).grid(row=row, column=1, sticky="nw", padx=10, pady=3)
        ttk.Button(details, text="Закрыть", command=details.destroy).grid(row=len(fields), column=0, columnspan=2, pady=10)

    def refresh_catalog(self, cars=None):
        if cars is None:
            cars = self.cars
        for item in self.catalog_tree.get_children():
            self.catalog_tree.delete(item)
        for car in cars:
            self.catalog_tree.insert("", "end", values=(
                car["brand"], car["model"], car["plate"], car["year"], car["color"],
                car["daily_price"], car["car_class"], car["gearbox"], car["status"]
            ))
        brands = sorted({car["brand"] for car in self.cars})
        for combo in (getattr(self, "filter_brand_var", None),):
            pass
        self.brand_combo.configure(values=brands)

    def refresh_orders(self, orders=None):
        if orders is None:
            orders = self.orders
        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)
        for order in orders:
            car_name = f'{order["brand"]} {order["model"]}'
            self.orders_tree.insert("", "end", iid=order["id"], values=(
                order["fio"], car_name, order["plate"], order["start_date"],
                order["actual_return"] or order["end_date"], order["days"],
                order["total"], order["status"]
            ))

    def apply_filters(self):
        query = self.search_var.get().strip().lower()
        brand = self.filter_brand_var.get()
        car_class = self.filter_class_var.get()
        status = self.filter_status_var.get()
        filtered_cars = [
            car for car in self.cars
            if (not brand or car["brand"] == brand)
            and (not car_class or car["car_class"] == car_class)
            and (not status or car["status"] == status)
        ]
        self.refresh_catalog(filtered_cars)

        filtered_orders = [
            order for order in self.orders
            if (not query or query in order["fio"].lower() or query in order["plate"].lower())
        ]
        self.refresh_orders(filtered_orders)

    def show_all(self):
        self.search_var.set("")
        self.filter_brand_var.set("")
        self.filter_class_var.set("")
        self.filter_status_var.set("")
        self.refresh_catalog()
        self.refresh_orders()

    def clear_form(self):
        self.editing_order_id = None
        for var in (
            self.fio_var, self.iin_var, self.phone_var, self.license_var,
            self.age_var, self.experience_var, self.brand_var, self.model_var,
            self.class_var, self.gearbox_var
        ):
            var.set("")
        self.start_var.set(date.today().strftime("%Y-%m-%d"))
        self.end_var.set((date.today() + timedelta(days=1)).strftime("%Y-%m-%d"))
        for var in self.service_vars.values():
            var.set(False)
        self.model_combo.configure(values=[])
        self.calculate_live()

    def on_close(self):
        self.save_cars()
        self.save_orders()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = RentalApp(root)
    root.mainloop()
