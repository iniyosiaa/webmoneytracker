import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.finance import FinanceService


class FakeWorksheet:
    def __init__(self, headers): self.headers = headers
    def row_values(self, _row): return self.headers


class FakeRepository:
    def __init__(self):
        self.headers = {
            "Transactions": ["id", "timestamp", "type", "wallet", "to_wallet", "amount", "category", "description", "status", "reference_id", "created_by"],
            "RecurringTransactions": ["recurring_id", "type", "wallet", "to_wallet", "amount", "category", "description", "frequency", "next_run", "status", "created_at"],
            "Assets": ["asset_id", "name", "category", "current_value", "acquired_date", "notes", "is_active"],
            "Liabilities": ["liability_id", "name", "category", "outstanding_amount", "due_date", "notes", "is_active"],
            "FinancialSnapshots": ["snapshot_id", "snapshot_date", "total_balance", "total_assets", "total_liabilities", "net_worth", "income", "expense"],
        }
        self.data = {"Wallets": [
            {"name": "Cash", "opening_balance": "100000", "is_active": "TRUE"},
            {"name": "Bank", "opening_balance": "0", "is_active": "TRUE"},
        ]}
        for key in ("Transactions", "RecurringTransactions", "Assets", "Liabilities", "FinancialSnapshots", "Goals", "Budgets", "Categories", "AuditLogs", "GoalContributions", "Reconciliation"):
            self.data.setdefault(key, [])
        self.worksheets = {key: FakeWorksheet(value) for key, value in self.headers.items()}

    def records(self, name, force_refresh=False): return [dict(row) for row in self.data[name]]
    def append(self, name, row): self.data[name].append(dict(zip(self.headers.get(name, []), row)))
    def append_audit(self, row): self.data["AuditLogs"].append(row)
    def worksheet(self, name): return self.worksheets[name]
    def find_row(self, name, key, value):
        for number, row in enumerate(self.data[name], start=2):
            if str(row.get(key, "")) == str(value):
                return number, [str(row.get(h, "")) for h in self.headers[name]]
        return None
    def update_record(self, name, number, row): self.data[name][number - 2] = dict(zip(self.headers[name], row))


class FinanceServiceTests(unittest.TestCase):
    def setUp(self):
        self.repo = FakeRepository()
        self.service = FinanceService(self.repo)

    def test_ledger_balance_and_insufficient_funds(self):
        self.service.add_transaction("expense", "Cash", 25000, "Food", "Lunch")
        self.assertEqual(self.service.balances()["Cash"], 75000)
        with self.assertRaises(ValueError):
            self.service.add_transaction("expense", "Cash", 100000, "Shopping")

    def test_recurring_processing_is_idempotent(self):
        self.service.add_recurring("income", "Bank", 50000, "Allowance", "Weekly", "weekly", "2027-01-01")
        first = self.service.process_due_recurring(today=date(2027, 1, 1))
        second = self.service.process_due_recurring(today=date(2027, 1, 1))
        self.assertEqual(len(first), 1)
        self.assertEqual(second, [])
        self.assertEqual(self.service.balances()["Bank"], 50000)

    def test_net_worth_includes_cash_assets_and_liabilities(self):
        self.service.add_asset("Laptop", "Electronics", 5000000)
        self.service.add_liability("Debt", "Personal debt", 100000)
        self.assertEqual(self.service.net_worth()["net_worth"], 5000000)


if __name__ == "__main__":
    unittest.main()
