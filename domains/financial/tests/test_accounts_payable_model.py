from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from domains.financial.models import AccountsPayable, AccountsPayablePayment


@pytest.mark.django_db
class TestAccountsPayableModel:

    def test_defaults(self):
        payable = AccountsPayable()

        assert payable.status == AccountsPayable.Status.TO_BE_WON
        assert payable.is_active is True
        assert payable.balance == Decimal("0.00")
        assert payable.errorStatus == ""

    def test_status_labels(self):
        assert AccountsPayable.Status.TO_BE_WON.label == "A vencer"
        assert AccountsPayable.Status.EXPIRED.label == "Vencido"
        assert AccountsPayable.Status.PAID.label == "Pago"
        assert AccountsPayable.Status.PARTIAL.label == "Parcial"

    def test_str(self, _accounts_payable):
        text = str(_accounts_payable)

        assert f"#{_accounts_payable.pk}" in text
        assert "Energia elétrica" in text
        assert "01/2026" in text

    def test_scope_is_normalized_to_first_day(self, _accounts_payable):
        _accounts_payable.scope = date(2026, 5, 18)

        _accounts_payable.save()
        _accounts_payable.refresh_from_db()

        assert _accounts_payable.scope == date(2026, 5, 1)

    def test_unique_constraint(self, _accounts_payable):
        with pytest.raises(IntegrityError), transaction.atomic():
            AccountsPayable.objects.create(
                condominium=_accounts_payable.condominium,
                paymaster=_accounts_payable.paymaster,
                financialOperations=_accounts_payable.financialOperations,
                title=_accounts_payable.title,
                recordDate=_accounts_payable.recordDate,
                dueDate=_accounts_payable.dueDate,
                scope=_accounts_payable.scope,
                chartOfAccounts=_accounts_payable.chartOfAccounts,
                created_by=_accounts_payable.created_by,
                updated_by=_accounts_payable.updated_by,
            )

    def test_percent_validators_reject_out_of_range(self, _accounts_payable):
        _accounts_payable.discountPercent = Decimal("101.00")

        with pytest.raises(ValidationError):
            _accounts_payable.full_clean()

    def test_payment_str(self, _accounts_payable_payment):
        text = str(_accounts_payable_payment)

        assert f"#{_accounts_payable_payment.pk}" in text
        assert (
            f"#{_accounts_payable_payment.accountsPayable_id}" in text
        )

    def test_payments_relation(self, _accounts_payable_payment):
        payable = _accounts_payable_payment.accountsPayable

        assert list(payable.payments.all()) == [_accounts_payable_payment]

    def test_condominium_is_protected(self, _accounts_payable):
        with pytest.raises(ProtectedError):
            _accounts_payable.condominium.delete()

    def test_paymaster_is_protected(self, _accounts_payable):
        with pytest.raises(ProtectedError):
            _accounts_payable.paymaster.delete()

    def test_payable_with_payment_is_protected(self, _accounts_payable_payment):
        with pytest.raises(ProtectedError):
            _accounts_payable_payment.accountsPayable.delete()
