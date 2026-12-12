import unittest

from main import calculate_rental


class RentalCalculationTests(unittest.TestCase):
    def test_standard_rental(self):
        base, services, discount, total = calculate_rental(10000, 5, [])
        self.assertEqual(base, 50000)
        self.assertEqual(services, 0)
        self.assertEqual(discount, 0)
        self.assertEqual(total, 50000)

    def test_discounts_and_services(self):
        base, services, discount, total = calculate_rental(
            10000, 14, ["Навигатор", "Детское кресло"]
        )
        self.assertEqual(base, 140000)
        self.assertEqual(services, 4000)
        self.assertEqual(discount, 14000)
        self.assertEqual(total, 130000)

    def test_maximum_discount(self):
        base, services, discount, total = calculate_rental(10000, 30, [])
        self.assertEqual(discount, 45000)
        self.assertEqual(total, 255000)


if __name__ == "__main__":
    unittest.main()
