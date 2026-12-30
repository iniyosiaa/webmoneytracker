import json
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
    def __init__(self, spreadsheet):
        self.spreadsheet = spreadsheet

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
                if not ws.get_all_values():
                    ws.append_row(headers, value_input_option="RAW")
        if len(self.worksheet("Wallets").get_all_values()) == 1:
            self.worksheet("Wallets").append_rows(DEFAULT_WALLETS, value_input_option="USER_ENTERED")
        if len(self.worksheet("Categories").get_all_values()) == 1:
            self.worksheet("Categories").append_rows(DEFAULT_CATEGORIES, value_input_option="USER_ENTERED")

    def records(self, name):
        values = self.worksheet(name).get_all_records()
        return values

    def append(self, name, row):
        self.worksheet(name).append_row(row, value_input_option="USER_ENTERED")

    def update_record(self, name, row_number, row):
        self.worksheet(name).update(f"A{row_number}:{chr(64 + len(row))}{row_number}", [row], value_input_option="USER_ENTERED")

    def find_row(self, name, key_column, key_value):
        ws = self.worksheet(name)
        values = ws.get_all_values()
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
