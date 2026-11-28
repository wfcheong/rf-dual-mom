"""Broker abstraction.

PaperBroker is a self-contained simulator (stdlib only) so the package runs
out-of-the-box. MoomooAdapter wraps the real moomoo-api SDK when it is installed
and an OpenD gateway is reachable; it is the path used for the contest paper account.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field


def multiplier_for(symbol: str) -> int:
    # US option symbols look like SPY261127P722000 / US.SPY261127C730000
    return 100 if re.search(r"\d{6}[CP]\d+$", symbol.replace("US.", "")) else 1


@dataclass
class Fill:
    order_id: str
    time_et: str
    symbol: str
    side: str          # BUY / SELL
    qty: int
    price: float
    amount: float
    note: str = ""


@dataclass
class Position:
    qty: int = 0
    avg_cost: float = 0.0
    realized: float = 0.0


class Broker:
    def cash(self) -> float: raise NotImplementedError
    def equity(self) -> float: raise NotImplementedError
    def positions(self) -> dict: raise NotImplementedError
    def quote(self, symbol: str) -> float: raise NotImplementedError
    def order(self, symbol: str, side: str, qty: int, price: float, note: str = "") -> Fill:
        raise NotImplementedError


class PaperBroker(Broker):
    """Deterministic simulator. Prices are driven externally via set_price()."""

    def __init__(self, starting_cash: float):
        self._cash = starting_cash
        self._pos: dict[str, Position] = {}
        self._price: dict[str, float] = {}
        self._fills: list[Fill] = []
        self._seq = 0

    def set_price(self, symbol: str, price: float):
        self._price[symbol] = price

    def quote(self, symbol: str) -> float:
        return self._price.get(symbol, 0.0)

    def cash(self) -> float:
        return self._cash

    def positions(self) -> dict:
        return self._pos

    def equity(self) -> float:
        mv = sum(p.qty * self._price.get(s, p.avg_cost) * multiplier_for(s)
                 for s, p in self._pos.items())
        return self._cash + mv

    def order(self, symbol: str, side: str, qty: int, price: float, note: str = "") -> Fill:
        mult = multiplier_for(symbol)
        amount = qty * price * mult
        p = self._pos.setdefault(symbol, Position())
        if side == "BUY":
            if amount > self._cash + 1e-6:
                raise ValueError(f"insufficient cash: need {amount:.2f}, have {self._cash:.2f}")
            new_qty = p.qty + qty
            p.avg_cost = (p.avg_cost * p.qty + price * qty) / new_qty if new_qty else 0.0
            p.qty = new_qty
            self._cash -= amount
        else:
            if qty > p.qty:
                raise ValueError(f"cannot sell {qty}, hold {p.qty}")
            p.realized += (price - p.avg_cost) * qty * mult
            p.qty -= qty
            self._cash += amount
        self._seq += 1
        f = Fill(f"SIM{self._seq:05d}", "", symbol, side, qty, price, amount, note)
        self._fills.append(f)
        return f

    @property
    def fills(self) -> list[Fill]:
        return self._fills


class MoomooAdapter(Broker):
    """Real broker via moomoo-api (requires OpenD). Used for paper account 5829945.

    Only sim_trade_* endpoints are used for the contest; live trading_* is never called.
    """

    def __init__(self, acc_id: str, market: int = 100, host: str = "127.0.0.1", port: int = 11111):
        try:
            from moomoo import OpenSecTradeContext, TrdMarket, TrdSide, OrderType, TrdEnv
        except ImportError as e:
            raise RuntimeError(
                "moomoo-api not installed. `pip install moomoo-api` and run an OpenD gateway, "
                "or use --demo / PaperBroker."
            ) from e
        self._TrdSide, self._OrderType, self._TrdEnv = TrdSide, OrderType, TrdEnv
        self._ctx = OpenSecTradeContext(host=host, port=port)
        self._acc_id = acc_id
        self._market = market

    def _unlock(self):
        return self._ctx.unlock_trade(self._acc_id)

    def cash(self) -> float:
        ret, data = self._ctx.accinfo_query(trd_env=self._TrdEnv.SIMULATE, acc_id=self._acc_id)
        if ret != 0:
            raise RuntimeError(data)
        return float(data["total_asset"].iloc[0])

    def equity(self) -> float:
        return self.cash()

    def positions(self) -> dict:
        ret, data = self._ctx.position_list_query(trd_env=self._TrdEnv.SIMULATE, acc_id=self._acc_id)
        if ret != 0:
            raise RuntimeError(data)
        out = {}
        for _, r in data.iterrows():
            out[r["code"]] = Position(qty=int(r["qty"]), avg_cost=float(r["cost_price"]))
        return out

    def quote(self, symbol: str) -> float:
        from moomoo import OpenQuoteContext, RET_OK, SubType
        q = OpenQuoteContext(host="127.0.0.1", port=11111)
        ret, data = q.get_market_snapshot([symbol])
        q.close()
        if ret != RET_OK:
            raise RuntimeError(data)
        return float(data["last_price"].iloc[0])

    def order(self, symbol: str, side: str, qty: int, price: float, note: str = "") -> Fill:
        self._unlock()
        trd_side = self._TrdSide.BUY if side == "BUY" else self._TrdSide.SELL
        ret, data = self._ctx.place_order(
            price=price, qty=qty, code=symbol, trd_side=trd_side,
            order_type=self._OrderType.NORMAL, trd_env=self._TrdEnv.SIMULATE,
            acc_id=self._acc_id, remark=note[:64],
        )
        if ret != 0:
            raise RuntimeError(data)
        oid = str(data["order_id"].iloc[0])
        return Fill(oid, "", symbol, side, qty, price, qty * price * multiplier_for(symbol), note)