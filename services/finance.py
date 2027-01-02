from datetime import datetime, date, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo
from uuid import uuid4
from threading import RLock
import math
import re
import pandas as pd

_WRITE_LOCK = RLock()
_LOCAL_TZ = ZoneInfo("Asia/Jakarta")


def local_now():
    return datetime.now(_LOCAL_TZ)

class FinanceService:
    def __init__(self, repo):
        self.repo = repo

    def initialize(self):
        self.repo.setup_workbook()

    def wallets(self):
        rows = self.repo.records("Wallets")
        return [r for r in rows if str(r.get("is_active", "TRUE")).upper() not in ("FALSE", "0")]

    def transactions(self):
        rows = self.repo.records("Transactions")
        return [r for r in rows if str(r.get("status", "active")).lower() != "void"]

    def balances(self):
        """Rebuild wallet balances from the ledger using Decimal arithmetic."""
        balances = {}
        for wallet in self.wallets():
            try:
                opening = Decimal(str(wallet.get("opening_balance") or 0))
                if not opening.is_finite():
                    raise InvalidOperation
                balances[str(wallet["name"])] = opening
            except (InvalidOperation, ValueError):
                raise ValueError(f"Invalid opening balance for wallet {wallet.get('name', '')}.")
        for transaction in self.transactions():
            try:
                amount = Decimal(str(transaction.get("amount") or 0))
            except InvalidOperation:
                raise ValueError(f"Invalid amount in transaction {transaction.get('id', 'unknown')}.")
            if not amount.is_finite():
                raise ValueError(f"Non-finite amount in transaction {transaction.get('id', 'unknown')}.")
            typ = str(transaction.get("type", "")).lower()
            wallet = str(transaction.get("wallet", ""))
            destination = str(transaction.get("to_wallet", ""))
            if typ == "income":
                balances[wallet] = balances.get(wallet, Decimal("0")) + amount
            elif typ == "expense":
                balances[wallet] = balances.get(wallet, Decimal("0")) - amount
            elif typ == "transfer":
                balances[wallet] = balances.get(wallet, Decimal("0")) - amount
                balances[destination] = balances.get(destination, Decimal("0")) + amount
        return {name: float(value) for name, value in balances.items()}

    def add_transaction(self, typ, wallet, amount, category="", description="", to_wallet="", actor="owner", reference_id=""):
        amount = float(amount)
        if not math.isfinite(amount):
            raise ValueError("Amount must be a valid finite number.")
        typ = str(typ).lower().strip()
        if typ not in ("income", "expense", "transfer"):
            raise ValueError("Unsupported transaction type.")
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        names = {w["name"] for w in self.wallets()}
        if wallet not in names or (typ == "transfer" and to_wallet not in names):
            raise ValueError("Selected wallet does not exist.")
        if typ == "transfer" and wallet == to_wallet:
            raise ValueError("Source and destination wallets must be different.")
        with _WRITE_LOCK:
            current = self.balances()
            if typ in ("expense", "transfer") and current.get(wallet, 0) < amount:
                raise ValueError("Insufficient balance in the selected wallet.")
            txid = str(uuid4())
            now = local_now().isoformat(timespec="seconds")
            self.repo.append("Transactions", [txid, now, typ, wallet, to_wallet, amount, category, description, "active", reference_id, actor])
            self._audit(actor, "CREATE", "transaction", txid, f"{typ} {amount} {wallet}")
        return txid

    def void_transaction(self, txid, actor="owner"):
        """Soft-void a ledger entry; never physically delete financial history."""
        with _WRITE_LOCK:
            found = self.repo.find_row("Transactions", "id", txid)
            if not found:
                raise ValueError("Transaction not found.")
            row_number, row = found
            headers = self.repo.worksheet("Transactions").row_values(1)
            data = dict(zip(headers, row))
            if str(data.get("status", "")).lower() == "void":
                raise ValueError("Transaction is already void.")
            data["status"] = "void"
            self.repo.update_record("Transactions", row_number, [data.get(h, "") for h in headers])
            self._audit(actor, "VOID", "transaction", txid, "Transaction voided; original row retained")

    def edit_transaction(self, txid, typ, wallet, amount, category="", description="", to_wallet="", actor="owner"):
        amount = float(amount)
        if not math.isfinite(amount):
            raise ValueError("Amount must be a valid finite number.")
        typ = str(typ).lower().strip()
        if typ not in ("income", "expense", "transfer"):
            raise ValueError("Unsupported transaction type.")
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        with _WRITE_LOCK:
            found = self.repo.find_row("Transactions", "id", txid)
            if not found:
                raise ValueError("Transaction not found.")
            row_number, row = found
            headers = self.repo.worksheet("Transactions").row_values(1)
            old = dict(zip(headers, row))
            if str(old.get("status", "active")).lower() == "void":
                raise ValueError("Voided transactions cannot be edited.")
            names = {w["name"] for w in self.wallets()}
            if wallet not in names:
                raise ValueError("Selected wallet does not exist.")
            if typ == "transfer" and (to_wallet not in names or wallet == to_wallet):
                raise ValueError("Transfer destination must be a different existing wallet.")

            balances = self.balances()
            old_amount = float(old.get("amount") or 0)
            old_type = str(old.get("type", "")).lower()
            old_wallet = str(old.get("wallet", ""))
            old_to = str(old.get("to_wallet", ""))
            if old_type == "income":
                balances[old_wallet] = balances.get(old_wallet, 0) - old_amount
            elif old_type == "expense":
                balances[old_wallet] = balances.get(old_wallet, 0) + old_amount
            elif old_type == "transfer":
                balances[old_wallet] = balances.get(old_wallet, 0) + old_amount
                balances[old_to] = balances.get(old_to, 0) - old_amount
            if typ in ("expense", "transfer") and balances.get(wallet, 0) < amount:
                raise ValueError("Insufficient balance for the edited transaction.")

            old.update({"type": typ, "wallet": wallet, "to_wallet": to_wallet if typ == "transfer" else "",
                        "amount": amount, "category": category, "description": description})
            self.repo.update_record("Transactions", row_number, [old.get(h, "") for h in headers])
            self._audit(actor, "EDIT", "transaction", txid, f"Updated to {typ} {amount} {wallet}")

    def contribute_to_goal(self, goal_id, amount, actor="owner"):
        amount = float(amount)
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Contribution must be a positive finite amount.")
        with _WRITE_LOCK:
            found = self.repo.find_row("Goals", "goal_id", goal_id)
            if not found:
                raise ValueError("Goal not found.")
            row_number, row = found
            headers = self.repo.worksheet("Goals").row_values(1)
            goal = dict(zip(headers, row))
            if str(goal.get("status", "active")).lower() in ("deleted", "archived"):
                raise ValueError("Archived goals cannot receive contributions.")
            goal["saved_amount"] = float(goal.get("saved_amount") or 0) + amount
            if goal["saved_amount"] >= float(goal.get("target_amount") or 0):
                goal["status"] = "completed"
            else:
                goal["status"] = "active"
            self.repo.update_record("Goals", row_number, [goal.get(h, "") for h in headers])
            self.repo.append("GoalContributions", [str(uuid4()), goal_id, amount, local_now().isoformat(timespec="seconds"), "", actor])
            self._audit(actor, "CONTRIBUTE", "goal", goal_id, f"Added {amount}")

    def edit_goal(self, goal_id, name, target, deadline, actor="owner"):
        name = str(name).strip()
        target = float(target)
        if not name or not math.isfinite(target) or target <= 0:
            raise ValueError("Goal name and positive target are required.")
        with _WRITE_LOCK:
            found = self.repo.find_row("Goals", "goal_id", goal_id)
            if not found:
                raise ValueError("Goal not found.")
            row_number, row = found
            headers = self.repo.worksheet("Goals").row_values(1)
            goal = dict(zip(headers, row))
            if str(goal.get("status", "active")).lower() in ("deleted", "archived"):
                raise ValueError("Archived goals cannot be edited.")
            saved = float(goal.get("saved_amount") or 0)
            if target < saved:
                raise ValueError("Target cannot be lower than the amount already saved.")
            goal.update({
                "name": name,
                "target_amount": target,
                "deadline": str(deadline),
                "status": "completed" if saved >= target else "active",
            })
            self.repo.update_record("Goals", row_number, [goal.get(h, "") for h in headers])
            self._audit(actor, "EDIT", "goal", goal_id, f"Updated goal: {name}; target {target}")

    def delete_goal(self, goal_id, actor="owner"):
        """Archive a goal instead of deleting its financial history."""
        with _WRITE_LOCK:
            found = self.repo.find_row("Goals", "goal_id", goal_id)
            if not found:
                raise ValueError("Goal not found.")
            row_number, row = found
            headers = self.repo.worksheet("Goals").row_values(1)
            goal = dict(zip(headers, row))
            if str(goal.get("status", "")).lower() in ("deleted", "archived"):
                raise ValueError("Goal is already archived.")
            goal["status"] = "archived"
            self.repo.update_record("Goals", row_number, [goal.get(h, "") for h in headers])
            self._audit(actor, "ARCHIVE", "goal", goal_id, f"Archived goal: {goal.get('name', '')}")

    def add_wallet(self, name, opening_balance=0, actor="owner"):
        name = str(name).strip()
        opening_balance = float(opening_balance)
        if not name:
            raise ValueError("Wallet name is required.")
        if not math.isfinite(opening_balance) or opening_balance < 0:
            raise ValueError("Opening balance must be a non-negative finite amount.")
        if any(w["name"].lower() == name.lower() for w in self.wallets()):
            raise ValueError("Wallet already exists.")
        wid = str(uuid4())
        self.repo.append("Wallets", [wid, name, float(opening_balance), "IDR", True])
        self._audit(actor, "CREATE", "wallet", wid, name)

    def add_budget(self, month, category, limit_amount, actor="owner"):
        month = str(month).strip()
        category = str(category).strip()
        amount = float(limit_amount)
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
            raise ValueError("Month must use YYYY-MM format.")
        if not category or not math.isfinite(amount) or amount <= 0:
            raise ValueError("A category and positive budget amount are required.")
        with _WRITE_LOCK:
            for row in self.repo.records("Budgets"):
                if str(row.get("month")) == month and str(row.get("category", "")).casefold() == category.casefold() and str(row.get("is_active", "TRUE")).upper() not in ("FALSE", "0"):
                    raise ValueError("An active budget already exists for this category and month.")
            bid = str(uuid4())
            self.repo.append("Budgets", [bid, month, category, amount, True])
            self._audit(actor, "CREATE", "budget", bid, f"{month} / {category}")

    def edit_budget(self, budget_id, limit_amount, actor="owner"):
        amount = float(limit_amount)
        if not math.isfinite(amount) or amount <= 0:
            raise ValueError("Budget must be a positive finite amount.")
        with _WRITE_LOCK:
            found = self.repo.find_row("Budgets", "budget_id", budget_id)
            if not found:
                raise ValueError("Budget not found.")
            row_number, row = found
            headers = self.repo.worksheet("Budgets").row_values(1)
            data = dict(zip(headers, row))
            if str(data.get("is_active", "TRUE")).upper() in ("FALSE", "0"):
                raise ValueError("Archived budgets cannot be edited.")
            data["limit_amount"] = amount
            self.repo.update_record("Budgets", row_number, [data.get(h, "") for h in headers])
            self._audit(actor, "EDIT", "budget", budget_id, f"Updated limit to {amount}")

    def archive_budget(self, budget_id, actor="owner"):
        with _WRITE_LOCK:
            found = self.repo.find_row("Budgets", "budget_id", budget_id)
            if not found:
                raise ValueError("Budget not found.")
            row_number, row = found
            headers = self.repo.worksheet("Budgets").row_values(1)
            data = dict(zip(headers, row))
            if str(data.get("is_active", "TRUE")).upper() in ("FALSE", "0"):
                raise ValueError("Budget is already archived.")
            data["is_active"] = False
            self.repo.update_record("Budgets", row_number, [data.get(h, "") for h in headers])
            self._audit(actor, "ARCHIVE", "budget", budget_id, f"Archived budget {data.get('category', '')} / {data.get('month', '')}")

    def add_goal(self, name, target, deadline, actor="owner"):
        name = str(name).strip()
        amount = self._amount(target, "Goal target")
        if not name:
            raise ValueError("Goal name is required.")
        gid = str(uuid4())
        self.repo.append("Goals", [gid, name, float(amount), 0, str(deadline), "active"])
        self._audit(actor, "CREATE", "goal", gid, name)

    def _audit(self, actor, action, entity, entity_id, details):
        now = local_now().isoformat(timespec="seconds")
        self.repo.append_audit([str(uuid4()), now, actor, action, entity, entity_id, details])

    @staticmethod
    def _amount(value, label="Amount", allow_zero=False):
        try:
            amount = Decimal(str(value).replace(",", "").strip())
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError(f"{label} must be a valid number.")
        if not amount.is_finite() or (amount < 0 if allow_zero else amount <= 0):
            raise ValueError(f"{label} must be {'non-negative' if allow_zero else 'greater than zero'}.")
        return amount

    def add_recurring(self, typ, wallet, amount, category, description, frequency, next_run, to_wallet="", actor="owner"):
        typ = str(typ).lower().strip()
        if typ not in ("income", "expense", "transfer"):
            raise ValueError("Unsupported recurring transaction type.")
        if frequency not in ("weekly", "monthly"):
            raise ValueError("Frequency must be weekly or monthly.")
        amount = self._amount(amount, "Amount")
        names = {w["name"] for w in self.wallets()}
        if wallet not in names or (typ == "transfer" and (to_wallet not in names or to_wallet == wallet)):
            raise ValueError("Select valid source and destination wallets.")
        due = date.fromisoformat(str(next_run)).isoformat()
        rid = str(uuid4())
        now = local_now().isoformat(timespec="seconds")
        self.repo.append("RecurringTransactions", [rid, typ, wallet, to_wallet if typ == "transfer" else "", float(amount), category, description, frequency, due, "active", now])
        self._audit(actor, "CREATE", "recurring", rid, f"{frequency} {typ} {amount}")
        return rid

    def process_due_recurring(self, actor="owner", today=None):
        """Process each due schedule once. Reference checks and writes are process-locked."""
        today = today or local_now().date()
        created = []
        with _WRITE_LOCK:
            existing_transactions = self.repo.records("Transactions", force_refresh=True)
            schedules = self.repo.records("RecurringTransactions", force_refresh=True)
            for item in schedules:
                if str(item.get("status", "active")).lower() != "active":
                    continue
                try:
                    due = date.fromisoformat(str(item.get("next_run", "")))
                except ValueError:
                    continue
                if due > today:
                    continue
                rid = str(item.get("recurring_id", ""))
                period_key = due.isoformat()
                reference = f"recurring:{rid}:{period_key}"
                already = any(str(t.get("reference_id", "")) == reference for t in existing_transactions)
                if not already:
                    self.add_transaction(item.get("type"), item.get("wallet"), item.get("amount"), item.get("category", ""), item.get("description", ""), item.get("to_wallet", ""), actor, reference)
                    created.append(reference)
                    existing_transactions.append({"reference_id": reference})
                next_due = due + timedelta(days=7) if item.get("frequency") == "weekly" else self._add_month(due)
                found = self.repo.find_row("RecurringTransactions", "recurring_id", rid)
                if found:
                    row_number, row = found
                    headers = self.repo.worksheet("RecurringTransactions").row_values(1)
                    data = dict(zip(headers, row))
                    data["next_run"] = next_due.isoformat()
                    self.repo.update_record("RecurringTransactions", row_number, [data.get(h, "") for h in headers])
                self._audit(actor, "PROCESS", "recurring", rid, f"Processed {period_key}; next {next_due.isoformat()}")
        return created

    @staticmethod
    def _add_month(day):
        year = day.year + (day.month // 12)
        month = day.month % 12 + 1
        import calendar
        return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))

    def archive_recurring(self, recurring_id, actor="owner"):
        found = self.repo.find_row("RecurringTransactions", "recurring_id", recurring_id)
        if not found:
            raise ValueError("Recurring schedule not found.")
        row_number, row = found
        headers = self.repo.worksheet("RecurringTransactions").row_values(1)
        data = dict(zip(headers, row))
        data["status"] = "archived"
        self.repo.update_record("RecurringTransactions", row_number, [data.get(h, "") for h in headers])
        self._audit(actor, "ARCHIVE", "recurring", recurring_id, "Recurring schedule archived")

    def add_asset(self, name, category, value, acquired_date="", notes="", actor="owner"):
        name = str(name).strip()
        amount = self._amount(value, "Asset value", allow_zero=True)
        if not name:
            raise ValueError("Asset name is required.")
        aid = str(uuid4())
        self.repo.append("Assets", [aid, name, category, float(amount), str(acquired_date), str(notes), True])
        self._audit(actor, "CREATE", "asset", aid, f"{name}: {amount}")
        return aid

    def add_liability(self, name, category, amount, due_date="", notes="", actor="owner"):
        name = str(name).strip()
        value = self._amount(amount, "Outstanding amount", allow_zero=True)
        if not name:
            raise ValueError("Liability name is required.")
        lid = str(uuid4())
        self.repo.append("Liabilities", [lid, name, category, float(value), str(due_date), str(notes), True])
        self._audit(actor, "CREATE", "liability", lid, f"{name}: {value}")
        return lid

    def archive_record(self, sheet, id_column, record_id, actor="owner"):
        if sheet not in ("Assets", "Liabilities"):
            raise ValueError("Unsupported archive target.")
        found = self.repo.find_row(sheet, id_column, record_id)
        if not found:
            raise ValueError("Record not found.")
        row_number, row = found
        headers = self.repo.worksheet(sheet).row_values(1)
        data = dict(zip(headers, row))
        if str(data.get("is_active", "TRUE")).upper() in ("FALSE", "0"):
            raise ValueError("Record is already archived.")
        data["is_active"] = False
        self.repo.update_record(sheet, row_number, [data.get(h, "") for h in headers])
        self._audit(actor, "ARCHIVE", sheet.lower(), record_id, str(data.get("name", "")))

    def reconcile_wallet(self, wallet, statement_balance, note="", actor="owner"):
        if wallet not in self.balances():
            raise ValueError("Wallet not found or inactive.")
        statement = self._amount(statement_balance, "Statement balance", allow_zero=True)
        ledger = self._amount(self.balances()[wallet], "Ledger balance", allow_zero=True) if self.balances()[wallet] >= 0 else Decimal(str(self.balances()[wallet]))
        diff = statement - ledger
        rid = str(uuid4())
        checked = local_now().isoformat(timespec="seconds")
        self.repo.append("Reconciliation", [rid, wallet, float(statement), float(ledger), float(diff), checked, str(note)])
        self._audit(actor, "RECONCILE", "wallet", wallet, f"Statement {statement}; ledger {ledger}; difference {diff}")
        return float(diff)

    def net_worth(self):
        cash = sum(Decimal(str(v)) for v in self.balances().values())
        assets = sum(Decimal(str(r.get("current_value") or 0)) for r in self.repo.records("Assets") if str(r.get("is_active", "TRUE")).upper() not in ("FALSE", "0"))
        liabilities = sum(Decimal(str(r.get("outstanding_amount") or 0)) for r in self.repo.records("Liabilities") if str(r.get("is_active", "TRUE")).upper() not in ("FALSE", "0"))
        return {"cash": float(cash), "assets": float(assets), "liabilities": float(liabilities), "net_worth": float(cash + assets - liabilities)}

    def financial_insights(self):
        df = self.dataframe()
        if df.empty or "timestamp" not in df:
            return ["Add transactions to unlock financial insights."], {"forecast_30d": 0.0}
        df = df[df.timestamp.notna()].copy()
        if df.empty:
            return ["No valid transaction dates are available yet."], {"forecast_30d": 0.0}
        today = pd.Timestamp(local_now().date())
        current_month = today.to_period("M")
        prev_month = current_month - 1
        current = df[df.timestamp.dt.to_period("M") == current_month]
        previous = df[(df.timestamp.dt.to_period("M") == prev_month) & (df.timestamp.dt.day <= today.day)]
        current_exp = float(current.loc[current.type == "expense", "amount"].sum())
        previous_exp = float(previous.loc[previous.type == "expense", "amount"].sum())
        insights = []
        if previous_exp > 0:
            change = (current_exp - previous_exp) / previous_exp * 100
            insights.append(f"Expense this month is {abs(change):.1f}% {'higher' if change >= 0 else 'lower'} than last month so far (same-day-count month-to-date comparison).")
        if not current.empty:
            expenses = current[current.type == "expense"].groupby("category").amount.sum().sort_values(ascending=False)
            if not expenses.empty:
                insights.append(f"Largest expense category this month: {expenses.index[0]} ({expenses.iloc[0]:,.0f} IDR).")
        days = max(1, (local_now().date() - df.timestamp.min().date()).days + 1)
        income = float(df.loc[df.type == "income", "amount"].sum())
        expense = float(df.loc[df.type == "expense", "amount"].sum())
        daily_net = (income - expense) / days
        forecast = float(sum(self.balances().values()) + daily_net * 30)
        insights.append("30-day projection is a simple historical-average scenario, not a guaranteed prediction.")
        return insights or ["Not enough transaction history for meaningful comparisons yet."], {"forecast_30d": forecast, "daily_net_average": daily_net}

    def save_snapshot(self, actor="owner", snapshot_date=None):
        snapshot_date = str(snapshot_date or local_now().date().isoformat())
        existing = [r for r in self.repo.records("FinancialSnapshots", force_refresh=True) if str(r.get("snapshot_date")) == snapshot_date]
        if existing:
            raise ValueError("A snapshot for this date already exists.")
        nw = self.net_worth()
        df = self.dataframe()
        month = pd.Timestamp(snapshot_date).to_period("M")
        month_rows = df[df.timestamp.dt.to_period("M") == month] if not df.empty else df
        income = float(month_rows.loc[month_rows.type == "income", "amount"].sum()) if not month_rows.empty else 0
        expense = float(month_rows.loc[month_rows.type == "expense", "amount"].sum()) if not month_rows.empty else 0
        sid = str(uuid4())
        self.repo.append("FinancialSnapshots", [sid, snapshot_date, nw["cash"], nw["assets"], nw["liabilities"], nw["net_worth"], income, expense])
        self._audit(actor, "SNAPSHOT", "financial_snapshot", sid, snapshot_date)
        return sid

    def edit_asset(self, asset_id, name, category, value, acquired_date="", notes="", actor="owner"):
        name = str(name).strip()
        amount = self._amount(value, "Asset value", allow_zero=True)
        if not name:
            raise ValueError("Asset name is required.")
        found = self.repo.find_row("Assets", "asset_id", asset_id)
        if not found:
            raise ValueError("Asset not found.")
        row_number, row = found
        headers = self.repo.worksheet("Assets").row_values(1)
        data = dict(zip(headers, row))
        if str(data.get("is_active", "TRUE")).upper() in ("FALSE", "0"):
            raise ValueError("Archived assets cannot be edited.")
        data.update({"name": name, "category": category, "current_value": float(amount), "acquired_date": str(acquired_date), "notes": str(notes)})
        self.repo.update_record("Assets", row_number, [data.get(h, "") for h in headers])
        self._audit(actor, "EDIT", "asset", asset_id, f"Updated {name}: {amount}")

    def edit_liability(self, liability_id, name, category, amount, due_date="", notes="", actor="owner"):
        name = str(name).strip()
        value = self._amount(amount, "Outstanding amount", allow_zero=True)
        if not name:
            raise ValueError("Liability name is required.")
        found = self.repo.find_row("Liabilities", "liability_id", liability_id)
        if not found:
            raise ValueError("Liability not found.")
        row_number, row = found
        headers = self.repo.worksheet("Liabilities").row_values(1)
        data = dict(zip(headers, row))
        if str(data.get("is_active", "TRUE")).upper() in ("FALSE", "0"):
            raise ValueError("Archived liabilities cannot be edited.")
        data.update({"name": name, "category": category, "outstanding_amount": float(value), "due_date": str(due_date), "notes": str(notes)})
        self.repo.update_record("Liabilities", row_number, [data.get(h, "") for h in headers])
        self._audit(actor, "EDIT", "liability", liability_id, f"Updated {name}: {value}")

    def integrity_report(self):
        issues = []
        txs = self.repo.records("Transactions", force_refresh=True)
        ids, references = set(), set()
        active_wallets = {w["name"] for w in self.wallets()}
        for row in txs:
            txid = str(row.get("id", ""))
            if not txid:
                issues.append("A transaction row is missing its ID.")
            elif txid in ids:
                issues.append(f"Duplicate transaction ID: {txid}")
            ids.add(txid)
            ref = str(row.get("reference_id", ""))
            if ref:
                if ref in references:
                    issues.append(f"Duplicate idempotency reference: {ref}")
                references.add(ref)
            if str(row.get("status", "active")).lower() == "void":
                continue
            try:
                amount = Decimal(str(row.get("amount", "")))
                if not amount.is_finite() or amount <= 0:
                    issues.append(f"Transaction {txid[:8]} has a non-positive or invalid amount.")
            except (InvalidOperation, ValueError):
                issues.append(f"Transaction {txid[:8]} has an invalid amount.")
            if row.get("wallet") not in active_wallets:
                issues.append(f"Transaction {txid[:8]} references an inactive or missing wallet.")
            if str(row.get("type", "")).lower() == "transfer" and row.get("to_wallet") not in active_wallets:
                issues.append(f"Transfer {txid[:8]} references an inactive or missing destination wallet.")
        for name, balance in self.balances().items():
            if balance < 0:
                issues.append(f"Wallet {name} has a negative ledger balance ({balance:,.0f} IDR).")
        return issues

    def dataframe(self):
        rows = self.transactions()
        df = pd.DataFrame(rows)
        if df.empty:
            return df
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        # Parse each value independently because Sheets may contain a mixture of
        # ISO timestamps with offsets and older timestamps without timezone data.
        # Naive values are treated as Asia/Jakarta; aware values are converted to it.
        def normalize_timestamp(value):
            if value is None or (isinstance(value, float) and math.isnan(value)):
                return pd.NaT
            try:
                stamp = pd.Timestamp(value)
                if pd.isna(stamp):
                    return pd.NaT
                if stamp.tzinfo is None:
                    stamp = stamp.tz_localize(_LOCAL_TZ)
                else:
                    stamp = stamp.tz_convert(_LOCAL_TZ)
                return stamp.tz_localize(None)
            except (TypeError, ValueError, OverflowError):
                return pd.NaT

        df["timestamp"] = pd.to_datetime(
            df["timestamp"].map(normalize_timestamp), errors="coerce"
        )
        return df
