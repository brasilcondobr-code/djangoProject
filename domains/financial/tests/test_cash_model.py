from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from domains.financial.models import Cash


@pytest.mark.django_db
class TestCashModel:

    def test_defaults(self, _cash):
        assert _cash.is_active is True
        assert _cash.releaseType == Cash.ReleaseType.INFLOW
        assert _cash.value == Decimal("150.00")

    def test_str_uses_account_and_date(self, _cash):
        assert str(_cash).startswith(f"Caixa #{_cash.pk} - ")
        assert "10/01/2026" in str(_cash)

    def test_str_falls_back_without_pk(self):
        assert str(Cash()) == "03. Caixa"

    def test_save_normalizes_scope_to_first_day(self, _cash_account):
        entry = Cash.objects.create(
            cashAccount=_cash_account,
            releaseType=Cash.ReleaseType.OUTFLOW,
            transactionDate=date(2026, 3, 20),
            scope=date(2026, 3, 18),
            value=Decimal("-10.00"),
        )
        entry.refresh_from_db()
        assert entry.scope == date(2026, 3, 1)

    def test_release_type_choices(self):
        assert Cash.ReleaseType.choices == [
            ("inflow", "Entrada"),
            ("outflow", "Saída"),
        ]

    def test_check_constraint_rejects_positive_outflow(self, _cash_account):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Cash.objects.create(
                    cashAccount=_cash_account,
                    releaseType=Cash.ReleaseType.OUTFLOW,
                    transactionDate=date(2026, 4, 1),
                    scope=date(2026, 4, 1),
                    value=Decimal("10.00"),
                )

    def test_check_constraint_rejects_negative_inflow(self, _cash_account):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                Cash.objects.create(
                    cashAccount=_cash_account,
                    releaseType=Cash.ReleaseType.INFLOW,
                    transactionDate=date(2026, 4, 1),
                    scope=date(2026, 4, 1),
                    value=Decimal("-10.00"),
                )

    def test_cash_account_is_protected(self, _cash):
        with pytest.raises(ProtectedError):
            with transaction.atomic():
                _cash.cashAccount.delete()

    def test_audit_fields_are_not_editable(self):
        assert Cash._meta.get_field("created_by").editable is False
        assert Cash._meta.get_field("updated_by").editable is False
