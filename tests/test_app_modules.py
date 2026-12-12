from decimal import Decimal

import pytest
from fastapi.responses import JSONResponse

from app.config import currency_label, database_path
from app.currency_utils import (
    as_money,
    parse_amount,
    round_rupees,
    to_float,
    to_paise,
)
from app.exceptions import swallow
from app.models import expense_payload, group_payload, transfer_payload
from app.notifications import format_summary
from app.routes_expenses import _check_expense, _clean_participants
from app.routes_groups import _require_name
from app.settlement_engine import balances_for


def test_config_reads_environment_and_defaults(monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.delenv("SPLITBILL_CURRENCY", raising=False)
    assert database_path() == "splitbill.db"
    assert currency_label() == "Rs"

    monkeypatch.setenv("SPLITBILL_DB", "custom.db")
    monkeypatch.setenv("SPLITBILL_CURRENCY", "CAD")
    assert database_path() == "custom.db"
    assert currency_label() == "CAD"


def test_currency_helpers_accept_valid_amounts():
    amount = parse_amount(" 12.34 ")
    assert amount == Decimal("12.34")
    assert to_paise("12.34") == 1234
    assert to_paise(Decimal("1.20")) == 120
    assert to_float("12.34") == 12.34
    assert to_float(12) == 12.0
    assert round_rupees("12.34") == 12.34
    assert round_rupees(12.345) == 12.35
    assert as_money("12.34") == "12.34"
    assert as_money(Decimal("12.3")) == "12.30"


@pytest.mark.parametrize("value", [None, 12.34, "", "0.00", "NaN", "1", "1.234"])
def test_parse_amount_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        parse_amount(value)


@pytest.mark.parametrize(
    "payload",
    [
        None,
        {},
        {"name": " ", "participants": ["Asha"]},
        {"name": "Dinner", "participants": None},
        {"name": "Dinner", "participants": ["Asha", " "]},
        {"name": "Dinner", "participants": ["Asha", "Asha"]},
    ],
)
def test_group_validator_rejects_invalid_payloads(payload):
    with pytest.raises(ValueError):
        _require_name(payload)


@pytest.mark.parametrize(
    "payload",
    [
        None,
        {},
        {"payer": " ", "amount": "10.00"},
        {"payer": "Dev", "amount": "10.00"},
        {"payer": "Asha", "amount": "10.00", "description": 123},
        {"payer": "Asha", "amount": "10.00", "participants": []},
        {"payer": "Asha", "amount": "10.00", "participants": ["Dev"]},
        {"payer": "Asha", "amount": "10.00", "participants": ["Asha", "Asha"]},
    ],
)
def test_expense_validator_rejects_invalid_payloads(payload):
    with pytest.raises(ValueError):
        _check_expense(payload, ["Asha"])


def test_participant_cleaner_defaults_to_group_members():
    assert _clean_participants(None, ["Asha", "Dev"]) == ["Asha", "Dev"]


def test_to_paise_rejects_fractional_paise():
    with pytest.raises(ValueError):
        to_paise(Decimal("1.001"))


def test_payload_helpers_copy_participant_lists():
    participants = ["Asha"]
    group = group_payload(1, "Dinner", participants)
    expense = expense_payload(2, "Asha", "10.00", "meal", participants)
    transfer = transfer_payload("Dev", "Asha", "5.00")

    participants.append("Dev")
    assert group == {"id": 1, "name": "Dinner", "participants": ["Asha"]}
    assert expense == {
        "id": 2,
        "payer": "Asha",
        "amount": "10.00",
        "description": "meal",
        "participants": ["Asha"],
    }
    assert transfer == {"from": "Dev", "to": "Asha", "amount": "5.00"}


def test_summary_formats_empty_and_nonempty_settlement(monkeypatch):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "CAD")
    assert format_summary("Trip", []) == "Trip is settled"
    assert (
        format_summary(
            "Trip",
            [{"from": "Dev", "to": "Asha", "amount": "5.00"}],
        )
        == "Trip | Dev pays Asha CAD 5.00"
    )


def test_swallow_maps_errors_and_returns_success():
    @swallow
    def missing():
        raise LookupError("missing")

    @swallow
    def invalid():
        raise ValueError("invalid")

    @swallow
    def broken():
        raise RuntimeError("broken")

    @swallow
    def success():
        return "ok"

    assert missing().status_code == 404
    assert invalid().status_code == 422
    assert broken().status_code == 500
    assert success() == "ok"
    assert isinstance(missing(), JSONResponse)


def test_empty_expense_with_no_members_does_not_create_balances():
    assert (
        balances_for(
            [{"payer": "Asha", "amount": "10.00", "participants": []}],
            [],
        )
        == {}
    )
