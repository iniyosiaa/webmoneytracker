import json
import time
from threading import RLock
import gspread
from google.oauth2.service_account import Credentials
from gspread.exceptions import WorksheetNotFound

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]
HEADERS = {
    "Transactions": ["id", "timestamp", "type", "wallet", "to_wallet", "amount", "category", "description", "status", "reference_id", "created_by"],
    "Wallets": ["wallet_id", "name", "opening_balance", "currency", "is_active"],
    "Categories": ["category_id", "name", "kind", "is_active"],
    "Budgets": ["budget_id", "month", "category", "limit_amount", "is_active"],
    "Goals": ["goal_id", "name", "target_amount", "saved_amount", "deadline", "status"],
    "Settings": ["key", "value"],
    "AuditLogs": ["id", "timestamp", "actor", "action", "entity", "entity_id", "details"],
    "RecurringTransactions": ["recurring_id", "type", "wallet", "to_wallet", "amount", "category", "description", "frequency", "next_run", "status", "created_at"],
    "GoalContributions": ["contribution_id", "goal_id", "amount", "timestamp", "note", "created_by"],
    "Assets": ["asset_id", "name", "category", "current_value", "acquired_date", "notes", "is_active"],
    "Liabilities": ["liability_id", "name", "category", "outstanding_amount", "due_date", "notes", "is_active"],
    "Reconciliation": ["reconciliation_id", "wallet", "statement_balance", "ledger_balance", "difference", "checked_at", "note"],
    "FinancialSnapshots": ["snapshot_id", "snapshot_date", "total_balance", "total_assets", "total_liabilities", "net_worth", "income", "expense"],
}
DEFAULT_WALLETS = [
    ["cash", "Cash", 0, "IDR", True],
    ["ovo", "OVO", 0, "IDR", True],
    ["gopay", "GoPay", 0, "IDR", True],
    ["dana", "DANA", 0, "IDR", True],
    ["shopeepay", "ShopeePay", 0, "IDR", True],
    ["bank", "Bank", 0, "IDR", True],
]
DEFAULT_CATEGORIES = [
    ["inc_salary", "Salary", "income", True],
    ["inc_gift", "Gift", "income", True],
    ["exp_food", "Food", "expense", True],
    ["exp_transport", "Transport", "expense", True],
    ["exp_shopping", "Shopping", "expense", True],
    ["exp_bills", "Bills", "expense", True],
    ["exp_other", "Other", "expense", True],
]

class SheetsRepository:
    def __init__(self, spreadsheet, cache_ttl=20):
        self.spreadsheet = spreadsheet
        self.cache_ttl = cache_ttl
        self._read_cache = {}
        self._cache_lock = RLock()

    def _invalidate(self, name=None):
        with self._cache_lock:
            if name is None:
                self._read_cache.clear()
            else:
                self._read_cache.pop(name, None)

    def _values(self, name, force_refresh=False):
        # Hold the lock through the fetch so concurrent reruns do not duplicate reads.
        with self._cache_lock:
            now = time.monotonic()
            cached = self._read_cache.get(name)
            if (not force_refresh and cached is not None
                    and now - cached["created_at"] < self.cache_ttl):
                return cached["values"]
            values = self.worksheet(name).get_all_values()
            self._read_cache[name] = {"created_at": now, "values": values}
            return values

    @classmethod
    def from_streamlit_secrets(cls):
        import streamlit as st
        cfg = st.secrets["google"]
        raw = dict(cfg["service_account"])
        credentials = Credentials.from_service_account_info(raw, scopes=SCOPES)
        client = gspread.authorize(credentials)
        spreadsheet = client.open_by_key(str(cfg["spreadsheet_id"]))
        return cls(spreadsheet)

    def worksheet(self, name):
        return self.spreadsheet.worksheet(name)

    def setup_workbook(self):
        existing = {ws.title for ws in self.spreadsheet.worksheets()}
        for name, headers in HEADERS.items():
            if name not in existing:
                ws = self.spreadsheet.add_worksheet(title=name, rows=1000, cols=max(12, len(headers) + 2))
                ws.append_row(headers, value_input_option="RAW")
            else:
                ws = self.worksheet(name)
                values = ws.get_all_values()
                if not values:
                    ws.append_row(headers, value_input_option="RAW")
                elif values[0][:len(headers)] != headers:
                    raise ValueError(
                        f"Worksheet '{name}' has an unexpected header layout. "
                        f"Expected the columns: {', '.join(headers)}. "
                        "Back up the workbook before changing its schema."
                    )
        self._invalidate()
        if len(self.worksheet("Wallets").get_all_values()) == 1:
            self.worksheet("Wallets").append_rows(DEFAULT_WALLETS, value_input_option="USER_ENTERED")
        if len(self.worksheet("Categories").get_all_values()) == 1:
            self.worksheet("Categories").append_rows(DEFAULT_CATEGORIES, value_input_option="USER_ENTERED")

    def records(self, name, force_refresh=False):
        values = self._values(name, force_refresh=force_refresh)
        if not values:
            return []
        headers = values[0]
        return [
            dict(zip(headers, row + [""] * max(0, len(headers) - len(row))))
            for row in values[1:]
            if any(str(cell).strip() for cell in row)
        ]

    def append(self, name, row):
        self.worksheet(name).append_row(row, value_input_option="USER_ENTERED")
        self._invalidate(name)

    def update_record(self, name, row_number, row):
        self.worksheet(name).update(
            f"A{row_number}:{chr(64 + len(row))}{row_number}",
            [row],
            value_input_option="USER_ENTERED",
        )
        self._invalidate(name)

    def find_row(self, name, key_column, key_value):
        values = self._values(name)
        if not values:
            return None
        try:
            col = values[0].index(key_column)
        except ValueError:
            return None
        for idx, row in enumerate(values[1:], start=2):
            if col < len(row) and row[col] == str(key_value):
                return idx, row
        return None

    def append_audit(self, row):
        self.append("AuditLogs", row)
