from datetime import date
from decimal import Decimal

import pytest

from domains.financial.exceptions import CashValidationError
from domains.financial.models import Cash
from domains.financial.services import CashService


@pytest.mark.django_db
class TestCashService:

    def _entry(self, cash_account, **overrides):
        data = {
            "cashAccount": cash_account,
            "releaseType": Cash.ReleaseType.INFLOW,
            "transactionDate": date(2026, 1, 10),
            "scope": date(2026, 1, 18),
            "documentNumber": "  DOC-1  ",
            "value": Decimal("150.00"),
            "notes": "  obs  ",
        }
        data.update(overrides)
        return Cash(**data)

    def test_create_sets_audit_and_normalizes(self, _cash_account, _user):
        entry = CashService.save_instance(
            self._entry(_cash_account),
            user=_user,
            is_new=True,
        )
        entry.refresh_from_db()
        assert entry.pk is not None
        assert entry.scope == date(2026, 1, 1)
        assert entry.documentNumber == "DOC-1"
        assert entry.notes == "obs"
        assert entry.created_by_id == _user.pk
        assert entry.updated_by_id == _user.pk

    def test_create_outflow_is_negative(self, _cash_account, _user):
        entry = CashService.save_instance(
            self._entry(
                _cash_account,
                releaseType=Cash.ReleaseType.OUTFLOW,
                value=Decimal("10.00"),
            ),
            user=_user,
            is_new=True,
        )
        assert entry.value == Decimal("-10.00")

    def test_create_rejects_zero(self, _cash_account, _user):
        with pytest.raises(CashValidationError):
            CashService.save_instance(
                self._entry(_cash_account, value=Decimal("0")),
                user=_user,
                is_new=True,
            )

    def test_create_rejects_transfer(self, _cash_account, _user):
        with pytest.raises(CashValidationError):
            CashService.save_instance(
                self._entry(_cash_account, releaseType="transfer"),
                user=_user,
                is_new=True,
            )

    def test_create_rejects_inactive_account(
        self, _cash_account, _user
    ):
        _cash_account.is_active = False
        _cash_account.save(update_fields=["is_active"])
        with pytest.raises(CashValidationError):
            CashService.save_instance(
                self._entry(_cash_account),
                user=_user,
                is_new=True,
            )

    def test_update_is_rejected(self, _cash, _user):
        _cash.value = Decimal("200.00")
        with pytest.raises(CashValidationError):
            CashService.save_instance(_cash, user=_user, is_new=False)

    def test_delete_instance(self, _cash, _user):
        cash_id = _cash.pk
        CashService.delete_instance(_cash, user=_user)
        assert not Cash.objects.filter(pk=cash_id).exists()

    def test_delete_many_reports_missing(self, _cash, _user):
        results = CashService.delete_many(
            [_cash.pk, 999999],
            user=_user,
        )
        assert results[0]["success"] is True
        assert results[1]["success"] is False
        assert "não encontrado" in results[1]["reason"]

    def test_parse_value_accepts_local_format(self):
        assert CashService.parse_value("1.234,56") == Decimal("1234.56")

    def test_parse_value_rejects_three_decimals(self):
        with pytest.raises(CashValidationError):
            CashService.parse_value("1,234")

    def test_normalize_scope(self):
        assert CashService.normalize_scope(
            date(2026, 5, 20)
        ) == date(2026, 5, 1)
