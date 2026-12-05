"""AS03 typed Decimal oracle — financial field comparison with strict
dimension separation (Amount / Currency / Unit / Sign / Field / identity).

Forbidden by the mission order and therefore impossible here: stripping
currency symbols from both sides and judging different currencies equal.

Comparison semantics:
  Money dimensions are compared INDEPENDENTLY and recorded:
    amount   Decimal, scale-normalized (trailing zeros beyond 2 dp only when
             both sides carry them; 5,875,665.93 == 5875665.93)
    currency CNY/USD/EUR/... asserted by symbol or word; UNASSERTED on one
             side never equals a DIFFERENT asserted currency - a mismatch is
             only raised when BOTH sides assert and they differ
    unit     万元/亿元/%/件/个... asserted; mismatch when both assert and differ
    sign     explicit -, 负, （...）, 红冲 - folded into the signed amount and
             reported
  Verdicts: EXACT / FORMAT_EQ (typed-equal, textual form differs) /
    VALUE_MISMATCH / CURRENCY_MISMATCH / UNIT_MISMATCH / SIGN_MISMATCH /
    PARSE_FAIL / NOT_MONEY (plain text path: EXACT / TEXT_MISMATCH).
Non-money fields (inv_no, date, names, terms) go through a text comparator
(NFKC + whitespace collapse; case-sensitive - identifiers are case-sensitive).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional

_CURRENCY_SYMBOLS = {"¥": "CNY", "￥": "CNY", "＄": "USD", "$": "USD",
                     "€": "EUR", "£": "GBP"}
_CURRENCY_WORDS = {"人民币": "CNY", "元": "CNY", "美元": "USD",
                   "美金": "USD", "欧元": "EUR", "港币": "HKD",
                   "US$": "USD", "RMB": "CNY", "CNY": "CNY", "USD": "USD",
                   "EUR": "EUR"}
_UNITS = ("万元", "亿元", "亿", "万", "％", "%", "件", "个", "吨", "张", "笔")
_THOUSANDS = ",，、'"
_NUM_RE = re.compile(r"-?\d+(?:\.\d+)?")


@dataclass(frozen=True)
class Money:
    amount: Optional[Decimal]
    currency: Optional[str]
    unit: Optional[str]
    sign: int
    raw: str

    def as_dict(self) -> dict:
        return {"amount": str(self.amount) if self.amount is not None else None,
                "currency": self.currency, "unit": self.unit,
                "sign": self.sign, "raw": self.raw}


def _norm(s) -> str:
    return unicodedata.normalize("NFKC", str(s or "")).strip()


def parse_money(raw) -> Optional[Money]:
    """Parse a financial value string into typed dimensions; None when the
    string is not money-shaped (no digits or not a scalar amount)."""
    s = _norm(raw)
    if not s or not re.search(r"\d", s):
        return None
    sign = 1
    # parenthesized negative: （1,234.56） / (1,234.56)
    m = re.fullmatch(r"[（(]([^（）()]*)[)）]", s)
    if m:
        sign, s = -1, m.group(1).strip()
    if s.startswith(("负", "－", "-")):
        sign = -1
        s = s.lstrip("负-－").strip()
    if s.endswith(("红冲", "负数")):
        sign = -1
        s = s[: -2].strip()
    currency = None
    for sym, code in _CURRENCY_SYMBOLS.items():
        if sym in s:
            currency = code
            s = s.replace(sym, " ")
            break
    # units BEFORE currency words: 万元/亿元 must not be eaten by the 元 word
    unit = None
    for u in _UNITS:
        if u in s:
            unit = u
            s = s.replace(u, " ")
            break
    for word, code in _CURRENCY_WORDS.items():
        if currency is None and word in s:
            currency = code
            s = s.replace(word, " ")
            break
    s = s.translate({ord(c): None for c in _THOUSANDS + " \u00a0"})
    if s.endswith("."):
        s = s[:-1]
    if not re.fullmatch(r"\d+(?:\.\d+)?", s):
        return None
    try:
        amt = Decimal(s)
    except InvalidOperation:
        return None
    return Money(amount=amt if sign > 0 else -amt, currency=currency,
                 unit=unit, sign=sign, raw=str(raw))


def _amt_eq(a: Decimal, b: Decimal) -> bool:
    """Scale-tolerated equality: 5875665.93 == 5,875,665.93 == 5875665.930;
    1.5 != 1.50? - equal numerically (Decimal('1.5') == Decimal('1.50') is
    False under ==? No: Decimal equality is numeric, trailing zeros ignored
    except in comparisons with different exponents of 0. Use explicit
    normalize to be safe."""
    return a.normalize() == b.normalize()


def compare_money(exp: Money, got: Money) -> tuple[str, dict]:
    dims = {"expected": exp.as_dict(), "extracted": got.as_dict()}
    if exp.amount is None or got.amount is None:
        return "PARSE_FAIL", dims
    if not _amt_eq(exp.amount, got.amount):
        detail = dict(dims)
        if exp.sign != got.sign and _amt_eq(abs(exp.amount), abs(got.amount)):
            return "SIGN_MISMATCH", detail
        return "VALUE_MISMATCH", detail
    if exp.currency is not None and got.currency is not None \
            and exp.currency != got.currency:
        return "CURRENCY_MISMATCH", dims
    if exp.unit is not None and got.unit is not None and exp.unit != got.unit:
        return "UNIT_MISMATCH", dims
    if _norm(exp.raw) == _norm(got.raw):
        return "EXACT", dims
    return "FORMAT_EQ", dims


def compare_text(exp: str, got: str) -> str:
    a, b = re.sub(r"\s+", "", _norm(exp)), re.sub(r"\s+", "", _norm(got))
    return "EXACT" if a == b else "TEXT_MISMATCH"


def typed_compare(expected, extracted, field: str = "") -> dict:
    """The AS03 comparator: money fields go through the typed path, everything
    else through the strict text path. Cross-currency equivalence is
    unreachable by construction."""
    e, g = parse_money(expected), parse_money(extracted)
    if e is not None and g is not None:
        verdict, dims = compare_money(e, g)
        return {"field": field, "kind": "money", "verdict": verdict, **dims}
    if e is not None or g is not None:
        # one side money-shaped, the other not -> try text path but flag it
        v = compare_text(str(expected), str(extracted))
        return {"field": field, "kind": "money_text_mixed",
                "verdict": v if v == "EXACT" else "TEXT_MISMATCH",
                "expected": str(expected), "extracted": str(extracted)}
    return {"field": field, "kind": "text",
            "verdict": compare_text(str(expected), str(extracted)),
            "expected": str(expected), "extracted": str(extracted)}


CORRECT_VERDICTS = {"EXACT", "FORMAT_EQ"}
MONEY_FIELDS_HINT = re.compile(
    r"total|amount|amt|tax|sum|balance|net|gross|fee|price|paid|due|limit|"
    r"金额|税额|合计|价税|余额|上限|额度", re.I)


def is_money_field(field: str) -> bool:
    return bool(MONEY_FIELDS_HINT.search(str(field or "")))
