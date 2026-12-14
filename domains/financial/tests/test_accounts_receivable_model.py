from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError

from domains.financial.models import (
    AccountsReceivable,
    AccountsReceivableReceipt,
)


@pytest.mark.django_db
class TestAccountsReceivableModel:

    def test_defaults(self):
        receivable = AccountsReceivable()

        assert receivable.status == AccountsReceivable.Status.TO_BE_WON
        assert receivable.is_active is True
        assert receivable.balance == Decimal("0.00")
        assert receivable.errorStatus == ""

    def test_status_labels(self):
        assert AccountsReceivable.Status.TO_BE_WON.label == "A vencer"
        assert AccountsReceivable.Status.EXPIRED.label == "Vencido"
        assert AccountsReceivable.Status.RECEIVED.label == "Recebido"
        assert AccountsReceivable.Status.PARTIAL.label == "Parcial"

    def test_str(self, _accounts_receivable):
        text = str(_accounts_receivable)

        assert f"#{_accounts_receivable.pk}" in text
        assert "Aluguel de salão" in text
        assert "01/2026" in text

    def test_scope_is_normalized_to_first_day(self, _accounts_receivable):
        _accounts_receivable.scope = date(2026, 5, 18)

        _accounts_receivable.save()
        _accounts_receivable.refresh_from_db()

        assert _accounts_receivable.scope == date(2026, 5, 1)

    def test_unique_constraint(self, _accounts_receivable):
        with pytest.raises(IntegrityError), transaction.atomic():
            AccountsReceivable.objects.create(
                condominium=_accounts_receivable.condominium,
                paymaster=_accounts_receivable.paymaster,
                financialOperations=(
                    _accounts_receivable.financialOperations
                ),
                title=_accounts_receivable.title,
                receivedDate=_accounts_receivable.receivedDate,
                dueDate=_accounts_receivable.dueDate,
                scope=_accounts_receivable.scope,
                chartOfAccounts=_accounts_receivable.chartOfAccounts,
                created_by=_accounts_receivable.created_by,
                updated_by=_accounts_receivable.updated_by,
            )

    def test_percent_validators_reject_out_of_range(
        self, _accounts_receivable
    ):
        _accounts_receivable.discountPercent = Decimal("101.00")

        with pytest.raises(ValidationError):
            _accounts_receivable.full_clean()

    def test_receipt_str(self, _accounts_receivable_receipt):
        text = str(_accounts_receivable_receipt)

        assert f"#{_accounts_receivable_receipt.pk}" in text
        assert (
            f"#{_accounts_receivable_receipt.accountsReceivable_id}" in text
        )

    def test_receipts_relation(self, _accounts_receivable_receipt):
        receivable = _accounts_receivable_receipt.accountsReceivable

        assert list(receivable.receipts.all()) == [
            _accounts_receivable_receipt
        ]

    def test_condominium_is_protected(self, _accounts_receivable):
        with pytest.raises(ProtectedError):
            _accounts_receivable.condominium.delete()

    def test_paymaster_is_protected(self, _accounts_receivable):
        with pytest.raises(ProtectedError):
            _accounts_receivable.paymaster.delete()

    def test_receivable_with_receipt_is_protected(
        self, _accounts_receivable_receipt
    ):
        with pytest.raises(ProtectedError):
            _accounts_receivable_receipt.accountsReceivable.delete()

    def test_chart_of_accounts_is_protected(self, _accounts_receivable):
        with pytest.raises(ProtectedError):
            _accounts_receivable.chartOfAccounts.delete()

    def test_attachment_str(self, _accounts_receivable):
        from domains.financial.models import AccountsReceivableAttachment

        attachment = AccountsReceivableAttachment(
            accountsReceivable=_accounts_receivable,
            file="financial/accountsReceivable/teste.pdf",
        )
        assert "Anexo" in str(attachment)
        assert "conta a receber" in str(attachment)

    def test_receipt_attachment_str(self, _accounts_receivable_receipt):
        from domains.financial.models import (
            AccountsReceivableReceiptAttachment,
        )

        attachment = AccountsReceivableReceiptAttachment(
            accountsReceivableReceipt=_accounts_receivable_receipt,
            file="financial/accountsReceivable/teste.pdf",
        )
        assert "Anexo" in str(attachment)
        assert "recebimento" in str(attachment)

    def test_receipt_relation_type(self, _accounts_receivable_receipt):
        assert isinstance(
            _accounts_receivable_receipt,
            AccountsReceivableReceipt,
        )
