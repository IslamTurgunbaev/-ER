import os
import tempfile
import unittest

from expense_calculator import ExpenseStore, ExpenseCalculatorApp


class ExpenseStoreTests(unittest.TestCase):
    def test_save_load_expenses_and_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "data.csv")
            store = ExpenseStore(path)
            store.budget = 12500.0
            store.expenses = [{
                "number": 1,
                "name": "Продукты",
                "category": "продукты",
                "amount": 250.5,
                "date": "13.12.2026",
                "payment": "наличные",
                "note": "",
            }]
            self.assertTrue(store.save())

            loaded = ExpenseStore(path)
            loaded.load()
            self.assertEqual(loaded.budget, 12500.0)
            self.assertEqual(len(loaded.expenses), 1)
            self.assertEqual(loaded.expenses[0]["amount"], 250.5)

    def test_missing_file_is_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ExpenseStore(os.path.join(directory, "missing.csv"))
            store.load()
            self.assertEqual(store.expenses, [])
            self.assertEqual(store.budget, 0.0)

    def test_invalid_amount_and_date_are_rejected(self):
        self.assertFalse(ExpenseCalculatorApp.validate_date("2026-12-13"))
        self.assertFalse(ExpenseCalculatorApp.validate_date("31.02.2026"))
        self.assertTrue(ExpenseCalculatorApp.validate_date("13.12.2026"))


if __name__ == "__main__":
    unittest.main()
