from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from domains.financial.exceptions import (
    AccountsPayableTransitionError,
    AccountsPayableValidationError,
)
from domains.financial.models import AccountsPayable, AccountsPayablePayment
from domains.financial.services import AccountsPayableService


def _payment_files(name="comprovante.pdf"):
    return [SimpleUploadedFile(name, b"conteudo", content_type="application/pdf")]


def _new_payable(condo, entity, chart_account, transaction, **overrides):
    data = {
        "condominium": condo,
        "paymaster": entity,
        "financialOperations": transaction,
        "title": "Energia elétrica",
        "scope": date(2026, 5, 1),
        "dueDate": date(2099, 5, 10),
        "documentNumber": "NF-001",
        "originalValue": Decimal("1000.00"),
        "discountPercent": Decimal("10.00"),
        "penaltyPercent": Decimal("2.00"),
        "feesPercent": Decimal("1.00"),
        "chargesPercent": Decimal("0.50"),
        "chartOfAccounts": chart_account,
    }
    data.update(overrides)
    return AccountsPayable(**data)


@pytest.mark.django_db
class TestAccountsPayableCreation:

    def test_create_sets_server_fields_and_calculated_values(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo, _entity, _chart_account, _financial_transaction
        )

        result = AccountsPayableService.save_instance(
            payable, user=_user, is_new=True
        )

        assert result.recordDate == timezone.localdate()
        assert result.status == AccountsPayable.Status.TO_BE_WON
        assert result.discountAmount == Decimal("100.00")
        assert result.fineAmount == Decimal("20.00")
        assert result.interestAmount == Decimal("10.00")
        assert result.chargesAmount == Decimal("5.00")
        assert result.totalAmount == Decimal("935.00")
        assert result.balance == Decimal("935.00")
        assert result.created_by == _user
        assert result.updated_by == _user

    def test_create_marks_expired_when_due_date_is_in_the_past(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            dueDate=timezone.localdate() - timedelta(days=1),
        )

        result = AccountsPayableService.save_instance(
            payable, user=_user, is_new=True
        )

        assert result.status == AccountsPayable.Status.EXPIRED

    def test_due_date_today_is_to_be_won(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            dueDate=timezone.localdate(),
        )

        result = AccountsPayableService.save_instance(
            payable, user=_user, is_new=True
        )

        assert result.status == AccountsPayable.Status.TO_BE_WON

    def test_discount_is_subtracted_from_total(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            originalValue=Decimal("100.00"),
            discountPercent=Decimal("10.00"),
            penaltyPercent=None,
            feesPercent=None,
            chargesPercent=None,
        )

        result = AccountsPayableService.save_instance(
            payable, user=_user, is_new=True
        )

        assert result.discountAmount == Decimal("10.00")
        assert result.totalAmount == Decimal("90.00")

    def test_original_value_is_optional(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            originalValue=None,
            discountPercent=None,
            penaltyPercent=None,
            feesPercent=None,
            chargesPercent=None,
        )

        result = AccountsPayableService.save_instance(
            payable, user=_user, is_new=True
        )

        assert result.totalAmount is None
        assert result.discountAmount is None
        assert result.balance == Decimal("0.00")
        assert result.status == AccountsPayable.Status.TO_BE_WON

    def test_percent_above_limit_is_rejected(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            discountPercent=Decimal("100.01"),
        )

        with pytest.raises(AccountsPayableValidationError):
            AccountsPayableService.save_instance(
                payable, user=_user, is_new=True
            )

    def test_client_supplied_amounts_are_ignored(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo, _entity, _chart_account, _financial_transaction
        )
        payable.discountAmount = Decimal("1.00")
        payable.totalAmount = Decimal("1.00")
        payable.balance = Decimal("1.00")
        payable.status = AccountsPayable.Status.PAID

        result = AccountsPayableService.save_instance(
            payable, user=_user, is_new=True
        )

        assert result.discountAmount == Decimal("100.00")
        assert result.totalAmount == Decimal("935.00")
        assert result.balance == Decimal("935.00")
        assert result.status == AccountsPayable.Status.TO_BE_WON

    def test_chart_account_must_belong_to_condominium(
        self,
        _condo,
        _entity,
        _chart_account_other,
        _financial_transaction,
        _user,
    ):
        payable = _new_payable(
            _condo,
            _entity,
            _chart_account_other,
            _financial_transaction,
        )

        with pytest.raises(AccountsPayableValidationError):
            AccountsPayableService.save_instance(
                payable, user=_user, is_new=True
            )

    def test_inactive_entity_is_rejected(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        _entity.is_active = False
        _entity.save(update_fields=["is_active"])
        payable = _new_payable(
            _condo, _entity, _chart_account, _financial_transaction
        )

        with pytest.raises(AccountsPayableValidationError):
            AccountsPayableService.save_instance(
                payable, user=_user, is_new=True
            )


@pytest.mark.django_db
class TestAccountsPayableEditing:

    def test_edit_only_to_be_won(
        self, _expired_accounts_payable, _user
    ):
        _expired_accounts_payable.originalValue = Decimal("200.00")

        with pytest.raises(AccountsPayableTransitionError):
            AccountsPayableService.save_instance(
                _expired_accounts_payable, user=_user, is_new=False
            )

    def test_edit_blocked_for_paid(self, _paid_accounts_payable, _user):
        _paid_accounts_payable.originalValue = Decimal("200.00")

        with pytest.raises(AccountsPayableTransitionError):
            AccountsPayableService.save_instance(
                _paid_accounts_payable, user=_user, is_new=False
            )

    def test_edit_blocked_for_inactive(self, _accounts_payable, _user):
        _accounts_payable.is_active = False
        _accounts_payable.save(update_fields=["is_active"])
        _accounts_payable.originalValue = Decimal("200.00")

        with pytest.raises(AccountsPayableTransitionError):
            AccountsPayableService.save_instance(
                _accounts_payable, user=_user, is_new=False
            )

    def test_edit_recalculates_and_preserves_audit(
        self, _accounts_payable, _user
    ):
        created_by = _accounts_payable.created_by_id
        record_date = _accounts_payable.recordDate
        _accounts_payable.originalValue = Decimal("200.00")
        _accounts_payable.discountPercent = None
        _accounts_payable.penaltyPercent = None
        _accounts_payable.feesPercent = None
        _accounts_payable.chargesPercent = None

        result = AccountsPayableService.save_instance(
            _accounts_payable, user=_user, is_new=False
        )

        assert result.recordDate == record_date
        assert result.created_by_id == created_by
        assert result.updated_by == _user
        assert result.totalAmount == Decimal("200.00")
        assert result.balance == Decimal("200.00")

    def test_edit_cannot_reduce_total_below_paid(
        self, _accounts_payable, _financial_transaction, _user
    ):
        AccountsPayableService.register_payment(
            _accounts_payable,
            _financial_transaction,
            date(2026, 1, 20),
            Decimal("400.00"),
            files=_payment_files(),
            user=_user,
        )
        _accounts_payable.refresh_from_db()
        # Volta manualmente para "A vencer" para testar a regra de total.
        _accounts_payable.status = AccountsPayable.Status.TO_BE_WON
        _accounts_payable.save(update_fields=["status"])
        _accounts_payable.originalValue = Decimal("100.00")
        _accounts_payable.discountPercent = None
        _accounts_payable.penaltyPercent = None
        _accounts_payable.feesPercent = None
        _accounts_payable.chargesPercent = None

        with pytest.raises(AccountsPayableValidationError):
            AccountsPayableService.save_instance(
                _accounts_payable, user=_user, is_new=False
            )


@pytest.mark.django_db
class TestAccountsPayableDeletion:

    def test_delete_only_to_be_won(
        self, _expired_accounts_payable, _user
    ):
        with pytest.raises(AccountsPayableTransitionError):
            AccountsPayableService.delete_instance(
                _expired_accounts_payable, user=_user
            )

    def test_delete_to_be_won(self, _accounts_payable, _user):
        pk = _accounts_payable.pk

        AccountsPayableService.delete_instance(
            _accounts_payable, user=_user
        )

        assert not AccountsPayable.objects.filter(pk=pk).exists()

    def test_delete_blocked_by_payment(
        self, _accounts_payable_payment, _user
    ):
        with pytest.raises(AccountsPayableTransitionError):
            AccountsPayableService.delete_instance(
                _accounts_payable_payment.accountsPayable,
                user=_user,
            )


@pytest.mark.django_db
class TestAccountsPayableUpdateAction:

    def test_update_reports_partial_success(
        self, _accounts_payable, _paid_accounts_payable, _user
    ):
        results = AccountsPayableService.update_accounts_payable(
            [_accounts_payable.pk, _paid_accounts_payable.pk],
            user=_user,
        )

        assert results[0]["success"] is True
        assert results[1]["success"] is False
        assert "paga" in results[1]["reason"]
        _paid_accounts_payable.refresh_from_db()
        assert "paga" in _paid_accounts_payable.errorStatus

    def test_update_marks_expired(self, _accounts_payable, _user):
        _accounts_payable.dueDate = (
            timezone.localdate() - timedelta(days=1)
        )
        _accounts_payable.save(update_fields=["dueDate"])

        results = AccountsPayableService.update_accounts_payable(
            [_accounts_payable.pk], user=_user
        )

        assert results[0]["success"] is True
        _accounts_payable.refresh_from_db()
        assert _accounts_payable.status == AccountsPayable.Status.EXPIRED

    def test_update_rejects_inactive(self, _accounts_payable, _user):
        _accounts_payable.is_active = False
        _accounts_payable.save(update_fields=["is_active"])

        results = AccountsPayableService.update_accounts_payable(
            [_accounts_payable.pk], user=_user
        )

        assert results[0]["success"] is False
        assert "inativa" in results[0]["reason"]

    def test_update_clears_previous_error(
        self, _accounts_payable, _user
    ):
        _accounts_payable.errorStatus = "erro anterior"
        _accounts_payable.save(update_fields=["errorStatus"])

        AccountsPayableService.update_accounts_payable(
            [_accounts_payable.pk], user=_user
        )

        _accounts_payable.refresh_from_db()
        assert _accounts_payable.errorStatus == ""

    def test_missing_record_is_reported(self, _user):
        results = AccountsPayableService.update_accounts_payable(
            [999999], user=_user
        )

        assert results[0]["success"] is False
        assert "não encontrada" in results[0]["reason"]


@pytest.mark.django_db
class TestAccountsPayablePayments:

    def test_partial_then_full_payment(
        self, _accounts_payable, _financial_transaction, _user
    ):
        AccountsPayableService.register_payment(
            _accounts_payable,
            _financial_transaction,
            date(2026, 1, 20),
            Decimal("400.00"),
            files=_payment_files(),
            user=_user,
        )

        _accounts_payable.refresh_from_db()
        assert _accounts_payable.balance == Decimal("535.00")
        assert _accounts_payable.status == AccountsPayable.Status.PARTIAL

        AccountsPayableService.register_payment(
            _accounts_payable,
            _financial_transaction,
            date(2026, 1, 21),
            Decimal("535.00"),
            files=_payment_files(),
            user=_user,
        )

        _accounts_payable.refresh_from_db()
        assert _accounts_payable.balance == Decimal("0.00")
        assert _accounts_payable.status == AccountsPayable.Status.PAID
        assert AccountsPayablePayment.objects.filter(
            accountsPayable=_accounts_payable
        ).count() == 2

    def test_payment_above_balance_is_rejected(
        self, _accounts_payable, _financial_transaction, _user
    ):
        with pytest.raises(AccountsPayableValidationError):
            AccountsPayableService.register_payment(
                _accounts_payable,
                _financial_transaction,
                date(2026, 1, 20),
                Decimal("935.01"),
                files=_payment_files(),
                user=_user,
            )

        assert not AccountsPayablePayment.objects.filter(
            accountsPayable=_accounts_payable
        ).exists()

    def test_payment_on_paid_payable_is_rejected(
        self, _paid_accounts_payable, _financial_transaction, _user
    ):
        with pytest.raises(AccountsPayableTransitionError):
            AccountsPayableService.register_payment(
                _paid_accounts_payable,
                _financial_transaction,
                date(2026, 4, 20),
                Decimal("10.00"),
                files=_payment_files(),
                user=_user,
            )

    def test_payment_on_inactive_payable_is_rejected(
        self, _accounts_payable, _financial_transaction, _user
    ):
        _accounts_payable.is_active = False
        _accounts_payable.save(update_fields=["is_active"])

        with pytest.raises(AccountsPayableTransitionError):
            AccountsPayableService.register_payment(
                _accounts_payable,
                _financial_transaction,
                date(2026, 1, 20),
                Decimal("10.00"),
                files=_payment_files(),
                user=_user,
            )

    def test_payment_requires_active_financial_transaction(
        self, _accounts_payable, _financial_transaction, _user
    ):
        _financial_transaction.is_active = False
        _financial_transaction.save(update_fields=["is_active"])

        with pytest.raises(AccountsPayableValidationError):
            AccountsPayableService.register_payment(
                _accounts_payable,
                _financial_transaction,
                date(2026, 1, 20),
                Decimal("10.00"),
                files=_payment_files(),
                user=_user,
            )

    def test_expired_payable_accepts_payment(
        self, _expired_accounts_payable, _financial_transaction, _user
    ):
        AccountsPayableService.register_payment(
            _expired_accounts_payable,
            _financial_transaction,
            date(2026, 2, 20),
            Decimal("40.00"),
            files=_payment_files(),
            user=_user,
        )

        _expired_accounts_payable.refresh_from_db()
        assert (
            _expired_accounts_payable.status
            == AccountsPayable.Status.PARTIAL
        )
        assert _expired_accounts_payable.balance == Decimal("60.00")

    def test_recalculate_uses_payments(
        self, _accounts_payable_payment, _user
    ):
        payable = _accounts_payable_payment.accountsPayable

        result = AccountsPayableService.recalculate(
            payable, user=_user
        )

        assert result.balance == Decimal("835.00")
        assert result.status == AccountsPayable.Status.PARTIAL
        assert result.errorStatus == ""

    def test_update_clears_error_after_payment(
        self, _accounts_payable, _financial_transaction, _user
    ):
        _accounts_payable.errorStatus = "erro antigo"
        _accounts_payable.save(update_fields=["errorStatus"])

        AccountsPayableService.register_payment(
            _accounts_payable,
            _financial_transaction,
            date(2026, 1, 20),
            Decimal("100.00"),
            files=_payment_files(),
            user=_user,
        )

        _accounts_payable.refresh_from_db()
        assert _accounts_payable.errorStatus == ""
