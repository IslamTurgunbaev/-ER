import tempfile
import unittest
from pathlib import Path

from parcel_service import (
    ParcelStore,
    calculate_cost,
    calculate_delivery_date,
    validate_email,
    validate_phone,
)


class ParcelServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = Path(self.temp_dir.name) / "data.json"
        self.store = ParcelStore(self.data_file)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_contacts(self):
        self.assertTrue(validate_phone("+7 (999) 123-45-67"))
        self.assertFalse(validate_phone("abc"))
        self.assertTrue(validate_email("test@example.com"))
        self.assertFalse(validate_email("test@"))

    def test_cost_calculation(self):
        cost = calculate_cost(2, "Стандартная", "В пункте выдачи", "Одежда", 1000, 150)
        self.assertEqual(cost, 310.0)

    def test_courier_and_fragile_surcharges(self):
        cost = calculate_cost(1, "Экспресс", "Получение курьером", "Хрупкий груз", 1000, 150)
        self.assertEqual(cost, 1110.0)

    def test_track_number_and_status_history(self):
        track = self.store.create_track_number()
        self.assertEqual(track, "PKG-000001")
        parcel = {
            "track_number": track,
            "status": "Зарегистрирована",
            "history": [],
        }
        self.store.data["parcels"].append(parcel)
        self.store.save()
        self.store.set_status(track, "Отменена", "Нет товара")
        updated = self.store.find_by_track(track)
        self.assertEqual(updated["status"], "Отменена")
        self.assertEqual(updated["cancellation_reason"], "Нет товара")
        self.assertEqual(len(updated["history"]), 1)

    def test_delivery_date(self):
        date = calculate_delivery_date("Экспресс", "2026-12-13 10:00:00")
        self.assertEqual(date, "2026-12-14")

    def test_invalid_json_is_reported(self):
        self.data_file.write_text("{invalid", encoding="utf-8")
        store = ParcelStore(self.data_file)
        self.assertIsNotNone(store.load_error)


if __name__ == "__main__":
    unittest.main()
