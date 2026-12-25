"""Ready-Future Difference Change (Basis Change), v1.3.166.

Muhammad (18 Dec 2026): in both accounts (91404, 91269) a table of
Symbol, Quantity, one answer column = today's Ready-Future difference
minus yesterday's, and that answer x Quantity. Difference decreased
-> green, increased -> red.

Difference per share = futures close - ready close (basis) for the
contract actually held (DEC/DECB/DECC variant from the latest Sherman
statement), on the latest two imported market dates. In futures'
last week the statement also carries the next-month leg (January,
v1.3.174); the basis stays on the CURRENT-month contract (statement
month), picked deterministically, never last-row-wins. After expiry
the next month is the only contract and is used. Quantity is the
CDC quantity from the latest statement. Everything is read live at
render from the dashboard's imported ready/futures data and the latest
broker statement; nothing is baked. A missing ready or futures close
on either date leaves the row N/A, never zero.
"""
import math
import re

from psx_app.database.schema import get_connection
from psx_app.services.broker_statement_service import BrokerStatementService
from psx_app.services.result_cache import persisted_result


def _good(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


class BasisChange13166:
    def __init__(self, db_path):
        self.db_path = db_path

    @persisted_result
    def report(self, account_id):
        statements = BrokerStatementService(self.db_path).list_statements()
        account = statements.get(account_id) or {}
        dates = account.get("dates") or []
        if not dates:
            return {"status": "NO_STATEMENT", "account_id": account_id,
                    "statement_date": None, "today": None,
                    "yesterday": None, "rows": [], "total_amount": None}
        latest = dates[-1]
        holdings = latest.get("holdings") or []
        # Current-month contract wins deterministically (statement
        # month; plain month before a variant letter, then contract
        # name) so the January leg printed in the last week cannot
        # silently replace the December basis. After expiry only the
        # next month remains and it is used.
        _months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
                   "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
        stmt_date = latest.get("date") or ""
        stmt_month = (_months[int(stmt_date[5:7]) - 1]
                      if len(stmt_date) >= 7 and stmt_date[5:7].isdigit()
                      else None)

        def _contract_rank(contract):
            m = re.search(
                r"-(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)"
                r"([A-Z]?)$", contract or "")
            return (0 if m and m.group(1) == stmt_month else 1,
                    1 if m and m.group(2) else 0,
                    contract or "")

        contract_by_symbol = {}
        for fut in latest.get("futures") or []:
            if fut.get("s") and fut.get("ct"):
                current = contract_by_symbol.get(fut["s"])
                if (current is None or _contract_rank(fut["ct"])
                        < _contract_rank(current)):
                    contract_by_symbol[fut["s"]] = fut["ct"]

        with get_connection(self.db_path) as c:
            market_dates = [r[0] for r in c.execute(
                "SELECT DISTINCT trade_date FROM equity_ohlcv "
                "WHERE volume>0 ORDER BY trade_date DESC LIMIT 2")]
            if len(market_dates) < 2:
                return {"status": "NO_DATA", "account_id": account_id,
                        "statement_date": latest.get("date"),
                        "today": market_dates[0] if market_dates else None,
                        "yesterday": None, "rows": [],
                        "total_amount": None}
            today, yesterday = market_dates

            # v1.3.178: batch closes (was 4 queries per holding).
            symbols = [h.get("s") for h in holdings if h.get("s")]
            contracts = [contract_by_symbol[s] for s in symbols
                         if contract_by_symbol.get(s)]
            ready_map, futures_map = {}, {}
            if symbols:
                ph = ",".join("?" for _ in symbols)
                for r in c.execute(
                        "SELECT symbol, trade_date, close FROM equity_ohlcv "
                        f"WHERE symbol IN ({ph}) AND trade_date IN (?,?)",
                        (*symbols, today, yesterday)):
                    d = dict(r)
                    if _good(d["close"]):
                        ready_map[(d["symbol"], d["trade_date"])] = d["close"]
            if contracts:
                ph = ",".join("?" for _ in contracts)
                for r in c.execute(
                        "SELECT contract_symbol, trade_date, close "
                        "FROM futures_ohlcv "
                        f"WHERE contract_symbol IN ({ph}) "
                        "AND trade_date IN (?,?)",
                        (*contracts, today, yesterday)):
                    d = dict(r)
                    if _good(d["close"]):
                        futures_map[(d["contract_symbol"],
                                     d["trade_date"])] = d["close"]

            def ready_close(symbol, day):
                return ready_map.get((symbol, day))

            def futures_close(contract, day):
                return futures_map.get((contract, day)) if contract else None

            rows = []
            total = 0.0
            any_amount = False
            for holding in holdings:
                symbol = holding.get("s")
                quantity = holding.get("q")
                contract = contract_by_symbol.get(symbol)
                diff_today = diff_yesterday = None
                rt, ft = ready_close(symbol, today), futures_close(contract, today)
                ry, fy = ready_close(symbol, yesterday), futures_close(contract, yesterday)
                if rt is not None and ft is not None:
                    diff_today = round(ft - rt, 2)
                if ry is not None and fy is not None:
                    diff_yesterday = round(fy - ry, 2)
                change = amount = None
                if diff_today is not None and diff_yesterday is not None:
                    change = round(diff_today - diff_yesterday, 2)
                    if _good(quantity):
                        amount = round(change * quantity, 2)
                        total += amount
                        any_amount = True
                rows.append({
                    "symbol": symbol,
                    "contract": contract,
                    "quantity": quantity,
                    "difference_today": diff_today,
                    "difference_yesterday": diff_yesterday,
                    "difference_change": change,
                    "amount": amount,
                })
        return {
            "status": "OK",
            "account_id": account_id,
            "statement_date": latest.get("date"),
            "today": today,
            "yesterday": yesterday,
            "rows": rows,
            "total_amount": round(total, 2) if any_amount else None,
        }
