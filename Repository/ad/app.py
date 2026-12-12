import csv
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog, simpledialog

from parcel_service import (
    BASE_TARIFF,
    CATEGORIES,
    DELIVERY_METHODS,
    RECEIPT_METHODS,
    STATUSES,
    ParcelStore,
    calculate_cost,
    calculate_delivery_date,
    parse_non_negative,
    validate_email,
    validate_phone,
)


class DeliveryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Система доставки посылок")
        self.geometry("1000x700")
        self.minsize(1000, 700)

        self.store = ParcelStore("parcel_data.json")
        if self.store.load_error:
            messagebox.showerror("Ошибка загрузки", self.store.load_error)
        self.calculated_cost = None
        self.calculated_delivery_date = None

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=8, pady=8)

        self.registration_tab = ttk.Frame(notebook)
        self.list_tab = ttk.Frame(notebook)
        self.status_tab = ttk.Frame(notebook)
        self.tracking_tab = ttk.Frame(notebook)
        self.reports_tab = ttk.Frame(notebook)

        notebook.add(self.registration_tab, text="Регистрация посылки")
        notebook.add(self.list_tab, text="Список отправлений")
        notebook.add(self.status_tab, text="Изменение статуса")
        notebook.add(self.tracking_tab, text="Отслеживание")
        notebook.add(self.reports_tab, text="Отчёты")

        self.build_registration_tab()
        self.build_list_tab()
        self.build_status_tab()
        self.build_tracking_tab()
        self.build_reports_tab()
        self.refresh_list()

    def make_labeled_entry(self, parent, label, row, column=0, width=24):
        ttk.Label(parent, text=label).grid(row=row, column=column, sticky="w", padx=4, pady=3)
        entry = ttk.Entry(parent, width=width)
        entry.grid(row=row, column=column + 1, sticky="ew", padx=4, pady=3)
        return entry

    def build_registration_tab(self):
        canvas = tk.Canvas(self.registration_tab)
        scrollbar = ttk.Scrollbar(self.registration_tab, orient="vertical", command=canvas.yview)
        frame = ttk.Frame(canvas)
        frame.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        sender = ttk.LabelFrame(frame, text="Отправитель")
        sender.grid(row=0, column=0, sticky="nsew", padx=8, pady=6)
        recipient = ttk.LabelFrame(frame, text="Получатель")
        recipient.grid(row=0, column=1, sticky="nsew", padx=8, pady=6)
        parcel = ttk.LabelFrame(frame, text="Сведения о посылке")
        parcel.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=8, pady=6)

        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

        self.sender_name = self.make_labeled_entry(sender, "Ф.И.О. *", 0)
        self.sender_phone = self.make_labeled_entry(sender, "Телефон *", 1)
        self.sender_city = self.make_labeled_entry(sender, "Город *", 2)
        self.sender_address = self.make_labeled_entry(sender, "Адрес *", 3)
        self.sender_email = self.make_labeled_entry(sender, "Электронная почта *", 4)

        self.recipient_name = self.make_labeled_entry(recipient, "Ф.И.О. *", 0)
        self.recipient_phone = self.make_labeled_entry(recipient, "Телефон *", 1)
        self.recipient_city = self.make_labeled_entry(recipient, "Город *", 2)
        self.recipient_address = self.make_labeled_entry(recipient, "Адрес *", 3)
        self.recipient_email = self.make_labeled_entry(recipient, "Электронная почта *", 4)

        ttk.Label(parcel, text="Наименование *").grid(row=0, column=0, sticky="w", padx=4, pady=3)
        self.parcel_name = ttk.Entry(parcel, width=28)
        self.parcel_name.grid(row=0, column=1, sticky="ew", padx=4, pady=3)
        ttk.Label(parcel, text="Категория").grid(row=0, column=2, sticky="w", padx=4, pady=3)
        self.category = ttk.Combobox(parcel, values=CATEGORIES, state="readonly", width=25)
        self.category.set(CATEGORIES[0])
        self.category.grid(row=0, column=3, sticky="ew", padx=4, pady=3)

        self.weight = self.make_labeled_entry(parcel, "Вес, кг *", 1, 0, 24)
        self.length = self.make_labeled_entry(parcel, "Длина, см", 1, 2, 24)
        self.width = self.make_labeled_entry(parcel, "Ширина, см", 2, 0, 24)
        self.height = self.make_labeled_entry(parcel, "Высота, см", 2, 2, 24)
        self.declared_cost = self.make_labeled_entry(parcel, "Объявленная стоимость *", 3, 0, 24)

        ttk.Label(parcel, text="Способ доставки *").grid(row=3, column=2, sticky="w", padx=4, pady=3)
        self.delivery_method = ttk.Combobox(parcel, values=DELIVERY_METHODS, state="readonly", width=25)
        self.delivery_method.set(DELIVERY_METHODS[0])
        self.delivery_method.grid(row=3, column=3, sticky="ew", padx=4, pady=3)

        ttk.Label(parcel, text="Способ получения *").grid(row=4, column=0, sticky="w", padx=4, pady=3)
        self.receipt_method = ttk.Combobox(parcel, values=RECEIPT_METHODS, state="readonly", width=25)
        self.receipt_method.set(RECEIPT_METHODS[0])
        self.receipt_method.grid(row=4, column=1, sticky="ew", padx=4, pady=3)
        ttk.Label(parcel, text="Базовый тариф за 1 кг").grid(row=4, column=2, sticky="w", padx=4, pady=3)
        self.base_tariff = ttk.Entry(parcel, width=25)
        self.base_tariff.insert(0, str(BASE_TARIFF))
        self.base_tariff.grid(row=4, column=3, sticky="ew", padx=4, pady=3)

        ttk.Label(parcel, text="Описание содержимого").grid(row=5, column=0, sticky="nw", padx=4, pady=3)
        self.description = tk.Text(parcel, height=4, width=65)
        self.description.grid(row=5, column=1, columnspan=3, sticky="ew", padx=4, pady=3)

        actions = ttk.Frame(frame)
        actions.grid(row=2, column=0, columnspan=2, pady=8)
        ttk.Button(actions, text="Рассчитать стоимость", command=self.calculate).pack(side="left", padx=5)
        ttk.Button(actions, text="Зарегистрировать посылку", command=self.register_parcel).pack(side="left", padx=5)
        ttk.Button(actions, text="Очистить поля", command=self.clear_registration).pack(side="left", padx=5)
        self.cost_label = ttk.Label(frame, text="Стоимость: —  Предполагаемый срок: —")
        self.cost_label.grid(row=3, column=0, columnspan=2, pady=4)

    def collect_registration_data(self):
        required = {
            "Ф.И.О. отправителя": self.sender_name,
            "Телефон отправителя": self.sender_phone,
            "Город отправителя": self.sender_city,
            "Адрес отправителя": self.sender_address,
            "Электронная почта отправителя": self.sender_email,
            "Ф.И.О. получателя": self.recipient_name,
            "Телефон получателя": self.recipient_phone,
            "Город получателя": self.recipient_city,
            "Адрес получателя": self.recipient_address,
            "Электронная почта получателя": self.recipient_email,
            "Наименование посылки": self.parcel_name,
        }
        for label, entry in required.items():
            if not entry.get().strip():
                raise ValueError(f"Не заполнено обязательное поле: {label}")
        if not validate_phone(self.sender_phone.get()):
            raise ValueError("Неверный формат телефона отправителя")
        if not validate_email(self.sender_email.get()):
            raise ValueError("Неверный формат электронной почты отправителя")
        if not validate_phone(self.recipient_phone.get()):
            raise ValueError("Неверный формат телефона получателя")
        if not validate_email(self.recipient_email.get()):
            raise ValueError("Неверный формат электронной почты получателя")

        weight = parse_non_negative(self.weight.get(), "Вес")
        length = parse_non_negative(self.length.get(), "Длина")
        width = parse_non_negative(self.width.get(), "Ширина")
        height = parse_non_negative(self.height.get(), "Высота")
        declared = parse_non_negative(self.declared_cost.get(), "Объявленная стоимость")
        tariff = parse_non_negative(self.base_tariff.get(), "Базовый тариф")
        if weight <= 0:
            raise ValueError("Вес посылки должен быть больше нуля")

        return {
            "sender_name": self.sender_name.get().strip(),
            "sender_phone": self.sender_phone.get().strip(),
            "sender_city": self.sender_city.get().strip(),
            "sender_address": self.sender_address.get().strip(),
            "sender_email": self.sender_email.get().strip(),
            "recipient_name": self.recipient_name.get().strip(),
            "recipient_phone": self.recipient_phone.get().strip(),
            "recipient_city": self.recipient_city.get().strip(),
            "recipient_address": self.recipient_address.get().strip(),
            "recipient_email": self.recipient_email.get().strip(),
            "parcel_name": self.parcel_name.get().strip(),
            "category": self.category.get(),
            "weight": weight,
            "length": length,
            "width": width,
            "height": height,
            "declared_cost": declared,
            "delivery_method": self.delivery_method.get(),
            "receipt_method": self.receipt_method.get(),
            "base_tariff": tariff,
            "description": self.description.get("1.0", "end").strip(),
        }

    def calculate(self):
        try:
            data = self.collect_registration_data()
            self.calculated_cost = calculate_cost(
                data["weight"], data["delivery_method"], data["receipt_method"],
                data["category"], data["declared_cost"], data["base_tariff"],
            )
            self.calculated_delivery_date = calculate_delivery_date(data["delivery_method"])
            self.cost_label.configure(
                text=f"Стоимость: {self.calculated_cost:.2f} руб.  "
                     f"Предполагаемый срок: до {self.calculated_delivery_date}"
            )
        except (ValueError, TypeError) as exc:
            messagebox.showerror("Ошибка расчёта", str(exc))

    def register_parcel(self):
        try:
            data = self.collect_registration_data()
            now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cost = calculate_cost(
                data["weight"], data["delivery_method"], data["receipt_method"],
                data["category"], data["declared_cost"], data["base_tariff"],
            )
            track_number = self.store.create_track_number()
            parcel = dict(data)
            parcel.update({
                "track_number": track_number,
                "cost": cost,
                "registered_at": now,
                "status": "Зарегистрирована",
                "last_status_change": now,
                "estimated_delivery": calculate_delivery_date(data["delivery_method"], now),
                "history": [{"status": "Зарегистрирована", "date": now}],
            })
            self.store.add_parcel(parcel)
            self.refresh_list()
            self.clear_registration()
            messagebox.showinfo("Посылка зарегистрирована", f"Трек-номер: {track_number}")
        except (ValueError, OSError, TypeError) as exc:
            messagebox.showerror("Ошибка регистрации", str(exc))

    def clear_registration(self):
        entries = [
            self.sender_name, self.sender_phone, self.sender_city, self.sender_address, self.sender_email,
            self.recipient_name, self.recipient_phone, self.recipient_city, self.recipient_address,
            self.recipient_email, self.parcel_name, self.weight, self.length, self.width, self.height,
            self.declared_cost,
        ]
        for entry in entries:
            entry.delete(0, "end")
        self.description.delete("1.0", "end")
        self.category.set(CATEGORIES[0])
        self.delivery_method.set(DELIVERY_METHODS[0])
        self.receipt_method.set(RECEIPT_METHODS[0])
        self.base_tariff.delete(0, "end")
        self.base_tariff.insert(0, str(BASE_TARIFF))
        self.calculated_cost = None
        self.calculated_delivery_date = None
        self.cost_label.configure(text="Стоимость: —  Предполагаемый срок: —")

    def build_list_tab(self):
        toolbar = ttk.Frame(self.list_tab)
        toolbar.pack(fill="x", padx=5, pady=5)

        ttk.Label(toolbar, text="Поиск").pack(side="left")
        self.search_entry = ttk.Entry(toolbar, width=22)
        self.search_entry.pack(side="left", padx=3)

        ttk.Label(toolbar, text="Статус").pack(side="left", padx=(8, 2))
        self.status_filter = ttk.Combobox(toolbar, values=["Все"] + STATUSES, state="readonly", width=20)
        self.status_filter.set("Все")
        self.status_filter.pack(side="left")

        ttk.Label(toolbar, text="Город").pack(side="left", padx=(8, 2))
        self.city_filter = ttk.Entry(toolbar, width=15)
        self.city_filter.pack(side="left")

        ttk.Label(toolbar, text="Доставка").pack(side="left", padx=(8, 2))
        self.delivery_filter = ttk.Combobox(toolbar, values=["Все"] + DELIVERY_METHODS, state="readonly", width=13)
        self.delivery_filter.set("Все")
        self.delivery_filter.pack(side="left")

        ttk.Label(toolbar, text="Сортировка").pack(side="left", padx=(8, 2))
        self.sort_choice = ttk.Combobox(
            toolbar,
            values=["Дата регистрации", "Стоимость", "Вес"],
            state="readonly",
            width=17,
        )
        self.sort_choice.set("Дата регистрации")
        self.sort_choice.pack(side="left")

        ttk.Button(toolbar, text="Применить", command=self.refresh_list).pack(side="left", padx=5)

        columns = (
            "track_number", "sender_name", "recipient_name", "recipient_city",
            "weight", "delivery_method", "cost", "registered_at", "status",
        )
        headings = (
            "Трек-номер", "Отправитель", "Получатель", "Город назначения",
            "Вес", "Способ доставки", "Стоимость", "Дата", "Статус",
        )
        table_frame = ttk.Frame(self.list_tab)
        table_frame.pack(fill="both", expand=True, padx=5, pady=5)
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        for column, heading in zip(columns, headings):
            self.tree.heading(column, text=heading)
            width = 130
            if column in ("track_number", "weight", "cost", "status"):
                width = 100
            if column == "registered_at":
                width = 145
            self.tree.column(column, width=width, anchor="w")

        vertical = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        buttons = ttk.Frame(self.list_tab)
        buttons.pack(fill="x", padx=5, pady=5)
        ttk.Button(buttons, text="Редактировать", command=self.edit_selected).pack(side="left", padx=3)
        ttk.Button(buttons, text="Отменить", command=self.cancel_selected).pack(side="left", padx=3)
        ttk.Button(buttons, text="Удалить", command=self.delete_selected).pack(side="left", padx=3)
        ttk.Button(buttons, text="История", command=self.show_history_selected).pack(side="left", padx=3)
        ttk.Button(buttons, text="Экспорт в CSV", command=self.export_csv).pack(side="right", padx=3)
        ttk.Button(buttons, text="Резервная копия", command=self.create_backup).pack(side="right", padx=3)

    def refresh_list(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        search = getattr(self, "search_entry", None)
        search_text = search.get().strip().lower() if search else ""
        status = getattr(self, "status_filter", None)
        status_filter = status.get() if status else "Все"
        city = getattr(self, "city_filter", None)
        city_filter = city.get().strip().lower() if city else ""
        delivery = getattr(self, "delivery_filter", None)
        delivery_filter = delivery.get() if delivery else "Все"

        parcels = []
        for parcel in self.store.data["parcels"]:
            searchable = " ".join([
                parcel["track_number"], parcel["sender_name"], parcel["sender_phone"],
                parcel["recipient_name"], parcel["recipient_phone"],
            ]).lower()
            if search_text and search_text not in searchable:
                continue
            if status_filter != "Все" and parcel["status"] != status_filter:
                continue
            if city_filter and city_filter not in parcel["recipient_city"].lower():
                continue
            if delivery_filter != "Все" and parcel["delivery_method"] != delivery_filter:
                continue
            parcels.append(parcel)

        sort_choice = self.sort_choice.get()
        if sort_choice == "Стоимость":
            parcels.sort(key=lambda item: item["cost"], reverse=True)
        elif sort_choice == "Вес":
            parcels.sort(key=lambda item: item["weight"], reverse=True)
        else:
            parcels.sort(key=lambda item: item["registered_at"], reverse=True)

        for parcel in parcels:
            self.tree.insert("", "end", iid=parcel["track_number"], values=(
                parcel["track_number"],
                parcel["sender_name"],
                parcel["recipient_name"],
                parcel["recipient_city"],
                f'{parcel["weight"]:g}',
                parcel["delivery_method"],
                f'{parcel["cost"]:.2f}',
                parcel["registered_at"],
                parcel["status"],
            ))

    def selected_track_number(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Нет выбора", "Выберите посылку в таблице")
            return None
        return selection[0]

    def delete_selected(self):
        track_number = self.selected_track_number()
        if not track_number:
            return
        if not messagebox.askyesno("Подтверждение удаления", f"Удалить посылку {track_number}?"):
            return
        try:
            self.store.delete_parcel(track_number)
            self.refresh_list()
            messagebox.showinfo("Удаление", "Посылка удалена")
        except (ValueError, OSError) as exc:
            messagebox.showerror("Ошибка удаления", str(exc))

    def cancel_selected(self):
        track_number = self.selected_track_number()
        if not track_number:
            return
        parcel = self.store.find_by_track(track_number)
        if parcel and parcel["status"] in {"Отправлена", "В пути", "Прибыла",
                                           "Передана курьеру", "Готова к выдаче", "Доставлена"}:
            messagebox.showerror("Отмена запрещена", "Отменить отправленную посылку нельзя")
            return
        reason = simpledialog.askstring("Причина отмены", "Укажите обязательную причину отмены:",
                                        parent=self)
        if reason is None:
            return
        if not reason.strip():
            messagebox.showerror("Ошибка отмены", "Причина отмены обязательна")
            return
        try:
            self.store.set_status(track_number, "Отменена", reason.strip())
            self.refresh_list()
            messagebox.showinfo("Отменена", f"Посылка {track_number} отменена")
        except (ValueError, OSError) as exc:
            messagebox.showerror("Ошибка отмены", str(exc))

    def show_history_selected(self):
        track_number = self.selected_track_number()
        if not track_number:
            return
        parcel = self.store.find_by_track(track_number)
        if not parcel:
            return
        window = tk.Toplevel(self)
        window.title(f"История статусов — {track_number}")
        window.geometry("700x400")
        columns = ("date", "status", "reason")
        tree = ttk.Treeview(window, columns=columns, show="headings")
        tree.heading("date", text="Дата и время")
        tree.heading("status", text="Статус")
        tree.heading("reason", text="Причина")
        tree.column("date", width=160)
        tree.column("status", width=180)
        tree.column("reason", width=300)
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        for entry in parcel.get("history", []):
            tree.insert("", "end", values=(entry["date"], entry["status"], entry.get("reason", "")))

    def edit_selected(self):
        track_number = self.selected_track_number()
        if not track_number:
            return
        parcel = self.store.find_by_track(track_number)
        if parcel["status"] not in {"Зарегистрирована", "Принята на складе"}:
            messagebox.showerror("Редактирование запрещено",
                                 "Изменение данных возможно только до статуса «Отправлена»")
            return
        self.open_edit_window(track_number, parcel)

    def open_edit_window(self, track_number, parcel):
        window = tk.Toplevel(self)
        window.title(f"Редактирование {track_number}")
        window.geometry("700x560")
        frame = ttk.Frame(window)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        fields = {}
        labels = [
            ("sender_name", "Ф.И.О. отправителя"),
            ("sender_phone", "Телефон отправителя"),
            ("sender_city", "Город отправителя"),
            ("recipient_name", "Ф.И.О. получателя"),
            ("recipient_phone", "Телефон получателя"),
            ("recipient_city", "Город получателя"),
            ("parcel_name", "Наименование"),
            ("weight", "Вес"),
            ("declared_cost", "Объявленная стоимость"),
        ]
        for row, (key, label) in enumerate(labels):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=4, pady=4)
            entry = ttk.Entry(frame, width=45)
            entry.insert(0, str(parcel[key]))
            entry.grid(row=row, column=1, sticky="ew", padx=4, pady=4)
            fields[key] = entry

        ttk.Label(frame, text="Категория").grid(row=len(labels), column=0, sticky="w", padx=4, pady=4)
        category = ttk.Combobox(frame, values=CATEGORIES, state="readonly", width=42)
        category.set(parcel["category"])
        category.grid(row=len(labels), column=1, sticky="ew", padx=4, pady=4)

        ttk.Label(frame, text="Способ доставки").grid(row=len(labels) + 1, column=0, sticky="w", padx=4, pady=4)
        delivery = ttk.Combobox(frame, values=DELIVERY_METHODS, state="readonly", width=42)
        delivery.set(parcel["delivery_method"])
        delivery.grid(row=len(labels) + 1, column=1, sticky="ew", padx=4, pady=4)

        def save_changes():
            try:
                weight = parse_non_negative(fields["weight"].get(), "Вес")
                declared = parse_non_negative(fields["declared_cost"].get(), "Объявленная стоимость")
                if weight <= 0:
                    raise ValueError("Вес посылки должен быть больше нуля")
                if not validate_phone(fields["sender_phone"].get()):
                    raise ValueError("Неверный формат телефона отправителя")
                if not validate_phone(fields["recipient_phone"].get()):
                    raise ValueError("Неверный формат телефона получателя")
                updates = {key: fields[key].get().strip() for key in (
                    "sender_name", "sender_phone", "sender_city",
                    "recipient_name", "recipient_phone", "recipient_city", "parcel_name",
                )}
                updates.update({
                    "weight": weight,
                    "declared_cost": declared,
                    "category": category.get(),
                    "delivery_method": delivery.get(),
                })
                updates["cost"] = calculate_cost(
                    weight, delivery.get(), parcel["receipt_method"],
                    category.get(), declared, parcel["base_tariff"],
                )
                updates["estimated_delivery"] = calculate_delivery_date(delivery.get(), parcel["registered_at"])
                self.store.update_parcel(track_number, updates)
                self.refresh_list()
                window.destroy()
                messagebox.showinfo("Сохранено", "Данные посылки обновлены")
            except (ValueError, OSError) as exc:
                messagebox.showerror("Ошибка редактирования", str(exc))

        ttk.Button(frame, text="Сохранить", command=save_changes).grid(
            row=len(labels) + 2, column=0, columnspan=2, pady=10
        )

    def export_csv(self):
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv",
            filetypes=[("CSV-файлы", "*.csv")],
        )
        if path:
            try:
                self.store.export_csv(path)
                messagebox.showinfo("Экспорт", "Данные экспортированы в CSV")
            except (OSError, csv.Error) as exc:
                messagebox.showerror("Ошибка экспорта", str(exc))

    def create_backup(self):
        try:
            path = self.store.backup("backups")
            messagebox.showinfo("Резервная копия", f"Создана копия:\n{path}")
        except (OSError, IOError) as exc:
            messagebox.showerror("Ошибка резервной копии", str(exc))

    def build_status_tab(self):
        frame = ttk.Frame(self.status_tab)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ttk.Label(frame, text="Трек-номер").grid(row=0, column=0, sticky="w", pady=5)
        self.status_track_entry = ttk.Entry(frame, width=30)
        self.status_track_entry.grid(row=0, column=1, sticky="w", pady=5)
        ttk.Button(frame, text="Найти", command=self.find_status_parcel).grid(row=0, column=2, padx=5)

        ttk.Label(frame, text="Новый статус").grid(row=1, column=0, sticky="w", pady=5)
        self.status_combo = ttk.Combobox(frame, values=STATUSES, state="readonly", width=27)
        self.status_combo.set(STATUSES[0])
        self.status_combo.grid(row=1, column=1, sticky="w", pady=5)

        ttk.Label(frame, text="Причина отмены").grid(row=2, column=0, sticky="w", pady=5)
        self.status_reason = ttk.Entry(frame, width=30)
        self.status_reason.grid(row=2, column=1, sticky="w", pady=5)
        ttk.Button(frame, text="Изменить статус", command=self.change_status).grid(row=3, column=1, sticky="w", pady=10)

    def find_status_parcel(self):
        track_number = self.status_track_entry.get().strip()
        parcel = self.store.find_by_track(track_number)
        if parcel:
            self.status_combo.set(parcel["status"])
            messagebox.showinfo("Посылка найдена",
                                f"Текущий статус: {parcel['status']}\n"
                                f"Получатель: {parcel['recipient_name']}")
        else:
            messagebox.showerror("Не найдено", "Посылка с таким трек-номером не найдена")

    def change_status(self):
        track_number = self.status_track_entry.get().strip()
        if not track_number:
            messagebox.showerror("Ошибка", "Введите трек-номер")
            return
        status = self.status_combo.get()
        reason = self.status_reason.get().strip()
        try:
            self.store.set_status(track_number, status, reason if status == "Отменена" else None)
            self.status_reason.delete(0, "end")
            self.refresh_list()
            messagebox.showinfo("Статус изменён", f"Новый статус: {status}")
        except (ValueError, OSError) as exc:
            messagebox.showerror("Ошибка изменения статуса", str(exc))

    def build_tracking_tab(self):
        frame = ttk.Frame(self.tracking_tab)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ttk.Label(frame, text="Номер, Ф.И.О. или телефон").grid(row=0, column=0, sticky="w")
        self.tracking_search = ttk.Entry(frame, width=35)
        self.tracking_search.grid(row=0, column=1, padx=5)
        ttk.Button(frame, text="Найти", command=self.track_parcel).grid(row=0, column=2)

        self.tracking_output = tk.Text(frame, height=15, width=105)
        self.tracking_output.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=10)

        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(1, weight=1)

    def track_parcel(self):
        query = self.tracking_search.get().strip().lower()
        self.tracking_output.delete("1.0", "end")
        if not query:
            messagebox.showerror("Ошибка поиска", "Введите данные для поиска")
            return
        matches = []
        for parcel in self.store.data["parcels"]:
            values = [
                parcel["track_number"].lower(),
                parcel["sender_name"].lower(),
                parcel["recipient_name"].lower(),
                parcel["sender_phone"].lower(),
                parcel["recipient_phone"].lower(),
            ]
            if any(query in value for value in values):
                matches.append(parcel)
        if not matches:
            self.tracking_output.insert("end", "Отправления не найдены.")
            return

        for parcel in matches:
            self.tracking_output.insert("end", f"Трек-номер: {parcel['track_number']}\n")
            self.tracking_output.insert("end", f"Отправитель: {parcel['sender_name']}\n")
            self.tracking_output.insert("end", f"Получатель: {parcel['recipient_name']}\n")
            self.tracking_output.insert("end", f"Город назначения: {parcel['recipient_city']}\n")
            self.tracking_output.insert("end", f"Вес: {parcel['weight']:g} кг\n")
            self.tracking_output.insert("end", f"Текущий статус: {parcel['status']}\n")
            self.tracking_output.insert("end", f"Последнее изменение: {parcel['last_status_change']}\n")
            self.tracking_output.insert("end", f"Предполагаемая дата доставки: {parcel['estimated_delivery']}\n")
            self.tracking_output.insert("end", "История:\n")
            for entry in parcel.get("history", []):
                reason = f" ({entry['reason']})" if entry.get("reason") else ""
                self.tracking_output.insert("end", f"  {entry['date']} — {entry['status']}{reason}\n")
            self.tracking_output.insert("end", "\n" + "=" * 70 + "\n\n")

    def build_reports_tab(self):
        frame = ttk.Frame(self.reports_tab)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ttk.Label(frame, text="Период с").grid(row=0, column=0, sticky="w")
        self.report_start = ttk.Entry(frame, width=15)
        self.report_start.grid(row=0, column=1, padx=5)
        ttk.Label(frame, text="по").grid(row=0, column=2)
        self.report_end = ttk.Entry(frame, width=15)
        self.report_end.grid(row=0, column=3, padx=5)
        ttk.Label(frame, text="ГГГГ-ММ-ДД").grid(row=0, column=4, sticky="w")
        ttk.Button(frame, text="Сформировать отчёт", command=self.generate_report).grid(
            row=0, column=5, padx=10
        )

        self.report_output = tk.Text(frame, height=25, width=100)
        self.report_output.grid(row=1, column=0, columnspan=6, sticky="nsew", pady=10)
        frame.rowconfigure(1, weight=1)

    def generate_report(self):
        try:
            from datetime import datetime

            start_text = self.report_start.get().strip()
            end_text = self.report_end.get().strip()
            start = datetime.strptime(start_text, "%Y-%m-%d")
            end = datetime.strptime(end_text, "%Y-%m-%d").replace(hour=23, minute=59, second=59)
            if start > end:
                raise ValueError("Начальная дата периода больше конечной")

            period = []
            for parcel in self.store.data["parcels"]:
                registered = datetime.strptime(parcel["registered_at"], "%Y-%m-%d %H:%M:%S")
                if start <= registered <= end:
                    period.append(parcel)

            status_counts = {status: 0 for status in STATUSES}
            for parcel in period:
                status_counts[parcel["status"]] += 1
            total_cost = sum(parcel["cost"] for parcel in period)
            average_weight = (
                sum(parcel["weight"] for parcel in period) / len(period)
                if period else 0
            )

            self.report_output.delete("1.0", "end")
            self.report_output.insert("end", f"Отчёт за период: {start_text} — {end_text}\n")
            self.report_output.insert("end", "=" * 70 + "\n")
            self.report_output.insert("end", f"Количество отправлений: {len(period)}\n")
            self.report_output.insert("end", f"Доставлено: {status_counts['Доставлена']}\n")
            self.report_output.insert("end", f"Отменено: {status_counts['Отменена']}\n")
            self.report_output.insert("end", f"Возвращено: {status_counts['Возвращена']}\n")
            self.report_output.insert("end", f"Общая стоимость: {total_cost:.2f} руб.\n")
            self.report_output.insert("end", f"Средний вес: {average_weight:.2f} кг\n\n")
            self.report_output.insert("end", "Статистика по статусам:\n")
            for status in STATUSES:
                self.report_output.insert("end", f"{status}: {status_counts[status]}\n")
        except ValueError as exc:
            messagebox.showerror("Ошибка отчёта", str(exc))


if __name__ == "__main__":
    app = DeliveryApp()
    app.mainloop()
