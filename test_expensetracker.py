import importlib.util
import tempfile
import unittest
from pathlib import Path


def load_module():
    module_path = Path(__file__).with_name("expensetracker.py")
    spec = importlib.util.spec_from_file_location("expensetracker", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ExpenseTrackerTests(unittest.TestCase):
    def setUp(self):
        self.module = load_module()
        self.db_path = Path(tempfile.mkdtemp()) / "test_expenses.db"
        self.module.init_db(self.db_path)

    def test_default_categories_created(self):
        categories = self.module.list_categories(self.db_path)
        self.assertGreaterEqual(len(categories), 2)

    def test_add_transaction_and_summary(self):
        self.module.add_category("Groceries", "expense", self.db_path)
        self.module.add_transaction(
            100.0,
            "expense",
            "Groceries",
            "Groceries",
            "2026-06-10",
            db_path=self.db_path,
        )
        self.module.add_transaction(
            500.0,
            "income",
            "Salary",
            "Salary",
            "2026-06-15",
            db_path=self.db_path,
        )

        summary = self.module.get_monthly_summary(2026, 6, self.db_path)
        self.assertEqual(summary["income"], 500.0)
        self.assertEqual(summary["expenses"], 100.0)
        self.assertEqual(summary["net"], 400.0)


if __name__ == "__main__":
    unittest.main()
