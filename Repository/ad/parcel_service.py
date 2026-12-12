import json
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path


CATEGORIES = ["Документы", "Одежда", "Техника", "Продукты", "Хрупкий груз", "Другое"]
DELIVERY_METHODS = ["Стандартная", "Ускоренная", "Курьерская", "Экспресс"]
RECEIPT_METHODS = ["Получение курьером", "В пункте выдачи", "На почтовом отделении"]
STATUSES = [
    "Зарегистрирована",
    "Принята на складе",
    "Отправлена",
    "В пути",
    "Прибыла",
    "Передана курьеру",
    "Готова к выдаче",
    "Доставлена",
    "Возвращена",
    "Отменена",
]

DELIVERY_MULTIPLIERS = {
    "Стандартная": 1.0,
    "Ускоренная": 1.30,
    "Курьерская": 1.50,
    "Экспресс": 2.00,
}
COURIER_SURCHARGE = 300.0
FRAGILE_SURCHARGE = 500.0
DECLARED_COST_RATE = 0.01
BASE_TARIFF = 150.0

PHONE_RE = re.compile(r"^\+?[0-9 ()-]{7,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ParcelStore:
    def __init__(self, data_file):
        self.data_file = Path(data_file)
        self.data = {"next_number": 1, "parcels": []}
        self.load_error = None
        self.load()

    def load(self):
        if not self.data_file.exists():
            return
        try:
            with self.data_file.open("r", encoding="utf-8") as file:
                loaded = json.load(file)
            if isinstance(loaded, dict) and isinstance(loaded.get("parcels"), list):
                self.data = loaded
            else:
                raise ValueError("Неверная структура файла данных")
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            self.load_error = f"Не удалось загрузить данные: {exc}"

    def save(self):
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.data_file.with_suffix(".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(self.data, file, ensure_ascii=False, indent=2)
        temporary.replace(self.data_file)

    def create_track_number(self):
        number = self.data.get("next_number", 1)
        while any(parcel["track_number"] == f"PKG-{number:06d}" for parcel in self.data["parcels"]):
            number += 1
        self.data["next_number"] = number + 1
        return f"PKG-{number:06d}"

    def add_parcel(self, parcel):
        self.data["parcels"].append(parcel)
        self.save()

    def update_parcel(self, track_number, updated_data):
        parcel = self.find_by_track(track_number)
        if not parcel:
            raise ValueError("Посылка не найдена")
        parcel.update(updated_data)
        self.save()

    def find_by_track(self, track_number):
        track_number = track_number.strip().upper()
        return next(
            (parcel for parcel in self.data["parcels"] if parcel["track_number"].upper() == track_number),
            None,
        )

    def set_status(self, track_number, status, reason=None):
        parcel = self.find_by_track(track_number)
        if not parcel:
            raise ValueError("Посылка не найдена")
        if status not in STATUSES:
            raise ValueError("Неизвестный статус")
        if status == "Отменена" and not reason:
            raise ValueError("Для отмены требуется указать причину")

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        parcel["status"] = status
        parcel["last_status_change"] = now
        history_entry = {"status": status, "date": now}
        if reason:
            history_entry["reason"] = reason
        parcel.setdefault("history", []).append(history_entry)
        if status == "Отменена":
            parcel["cancellation_reason"] = reason
        self.save()

    def delete_parcel(self, track_number):
        parcel = self.find_by_track(track_number)
        if not parcel:
            raise ValueError("Посылка не найдена")
        blocked = {"Отправлена", "В пути", "Прибыла", "Передана курьеру",
                   "Готова к выдаче", "Доставлена", "Возвращена"}
        if parcel["status"] in blocked:
            raise ValueError("Нельзя удалить отправленную или доставленную посылку")
        self.data["parcels"].remove(parcel)
        self.save()

    def backup(self, backup_directory):
        backup_directory = Path(backup_directory)
        backup_directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = backup_directory / f"parcels_backup_{stamp}.json"
        shutil.copy2(self.data_file, target)
        return target

    def export_csv(self, csv_file):
        import csv

        fields = [
            "track_number", "sender_name", "sender_phone", "sender_city",
            "recipient_name", "recipient_phone", "recipient_city", "weight",
            "delivery_method", "cost", "registered_at", "status",
        ]
        with open(csv_file, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            for parcel in self.data["parcels"]:
                writer.writerow({field: parcel.get(field, "") for field in fields})


def validate_phone(phone):
    phone = phone.strip()
    digits = re.sub(r"\D", "", phone)
    return bool(PHONE_RE.fullmatch(phone)) and 7 <= len(digits) <= 15


def validate_email(email):
    return bool(EMAIL_RE.fullmatch(email.strip()))


def parse_non_negative(value, label):
    if value is None or str(value).strip() == "":
        raise ValueError(f"Поле «{label}» не заполнено")
    number = float(str(value).replace(",", "."))
    if number < 0:
        raise ValueError(f"Поле «{label}» не может быть отрицательным")
    return number


def calculate_cost(weight, delivery_method, receipt_method, category, declared_cost,
                   base_tariff=BASE_TARIFF):
    weight = parse_non_negative(weight, "Вес")
    declared_cost = parse_non_negative(declared_cost, "Объявленная стоимость")
    base_tariff = parse_non_negative(base_tariff, "Базовый тариф")
    if delivery_method not in DELIVERY_MULTIPLIERS:
        raise ValueError("Неизвестный способ доставки")

    cost = base_tariff * weight * DELIVERY_MULTIPLIERS[delivery_method]
    if delivery_method == "Курьерская" or receipt_method == "Получение курьером":
        cost += COURIER_SURCHARGE
    if category == "Хрупкий груз":
        cost += FRAGILE_SURCHARGE
    cost += declared_cost * DECLARED_COST_RATE
    return round(cost, 2)


def calculate_delivery_date(delivery_method, registered_at=None):
    registered_at = registered_at or datetime.now()
    if isinstance(registered_at, str):
        registered_at = datetime.strptime(registered_at, "%Y-%m-%d %H:%M:%S")
    days = {
        "Стандартная": 5,
        "Ускоренная": 3,
        "Курьерская": 2,
        "Экспресс": 1,
    }.get(delivery_method, 5)
    return (registered_at + timedelta(days=days)).strftime("%Y-%m-%d")

