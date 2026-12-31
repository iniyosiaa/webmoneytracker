from datetime import datetime
from uuid import uuid4
from threading import RLock
import math
import re
import pandas as pd

_WRITE_LOCK = RLock()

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
        balances = {}
        for w in self.wallets():
            balances[str(w["name"])] = float(w.get("opening_balance") or 0)
        for t in self.transactions():
            amount = float(t.get("amount") or 0)
            typ = str(t.get("type", "")).lower()
            wallet = str(t.get("wallet", ""))
            to_wallet = str(t.get("to_wallet", ""))
            if typ == "income":
                balances[wallet] = balances.get(wallet, 0) + amount
            elif typ == "expense":
                balances[wallet] = balances.get(wallet, 0) - amount
            elif typ == "transfer":
                balances[wallet] = balances.get(wallet, 0) - amount
                balances[to_wallet] = balances.get(to_wallet, 0) + amount
        return balances

    def add_transaction(self, typ, wallet, amount, category="", description="", to_wallet="", actor="owner"):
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
            now = datetime.now().astimezone().isoformat(timespec="seconds")
            self.repo.append("Transactions", [txid, now, typ, wallet, to_wallet, amount, category, description, "active", "", actor])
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
        if not name.strip() or float(target) <= 0:
            raise ValueError("Goal name and positive target are required.")
        gid = str(uuid4())
        self.repo.append("Goals", [gid, name.strip(), float(target), 0, str(deadline), "active"])
        self._audit(actor, "CREATE", "goal", gid, name)

    def _audit(self, actor, action, entity, entity_id, details):
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        self.repo.append_audit([str(uuid4()), now, actor, action, entity, entity_id, details])

    def dataframe(self):
        rows = self.transactions()
        df = pd.DataFrame(rows)
        if df.empty:
            return df
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        return df
