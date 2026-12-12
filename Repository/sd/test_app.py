import csv
import os
import tempfile
import unittest

from main import calculate_grade, TestingApp


class GradeTests(unittest.TestCase):
    def test_grade_boundaries(self):
        self.assertEqual(calculate_grade(100), 5)
        self.assertEqual(calculate_grade(90), 5)
        self.assertEqual(calculate_grade(89), 4)
        self.assertEqual(calculate_grade(75), 4)
        self.assertEqual(calculate_grade(74), 3)
        self.assertEqual(calculate_grade(50), 3)
        self.assertEqual(calculate_grade(49.99), 2)

    def test_invalid_percent(self):
        with self.assertRaises(ValueError):
            calculate_grade("не число")


class CsvTests(unittest.TestCase):
    def test_csv_questions_shape(self):
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "questions.csv")
            with open(path, "w", encoding="utf-8-sig", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["id", "text", "option1", "option2", "option3", "option4", "correct", "points"])
                writer.writerow([1, "Вопрос", "Да", "Нет", "Может", "Не знаю", 1, 2])
            with open(path, "r", encoding="utf-8-sig", newline="") as file:
                row = next(csv.DictReader(file))
            self.assertEqual(row["correct"], "1")
            self.assertEqual(row["points"], "2")


if __name__ == "__main__":
    unittest.main()
