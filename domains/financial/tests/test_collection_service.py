from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from domains.financial.exceptions import (
    CollectionTransitionError,
    CollectionValidationError,
)
from domains.financial.models import Collection, NewRelease
from domains.financial.services import CollectionService
from domains.administrative.models import ChartOfAccount
from domains.parameters.models import FinancialTransaction


@pytest.fixture(autouse=True)
def _collection_relations(_chart_account, _financial_transaction):
    pass


def _new_collection(unit, **overrides):
    data = {
        "condominium": unit,
        "title": "Taxa condominial",
        "scope": date(2026, 5, 1),
        "originalValue": Decimal("1000.00"),
        "discountPercent": Decimal("10.00"),
        "penaltyPercent": Decimal("2.00"),
        "feesPercent": Decimal("1.00"),
        "chargesPercent": Decimal("0.50"),
        "discountDeadline": date(2026, 5, 10),
        "dueDate": date(2099, 5, 10),
        "financialOperations": (
            FinancialTransaction.objects.order_by("id").first()
        ),
        "chartOfAccounts": (
            ChartOfAccount.objects.order_by("id").first()
        ),
        "cashAccount": None,
    }
    data.update(overrides)
    return Collection(**data)


@pytest.mark.django_db
class TestCollectionCreation:

    def test_create_sets_server_fields_and_calculated_values(
        self, _unit, _user
    ):
        collection = _new_collection(_unit)

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.billingDate == timezone.localdate()
        assert result.title == "Taxa condominial"
        assert result.status == Collection.Status.TO_BE_WON
        assert result.discountAmount == Decimal("100.00")
        assert result.fineAmount == Decimal("0.00")
        assert result.interestAmount == Decimal("0.00")
        assert result.chargesAmount == Decimal("5.00")
        assert result.totalAmount == Decimal("905.00")
        assert result.balance == Decimal("905.00")
        assert result.created_by == _user
        assert result.updated_by == _user

    def test_create_overdue_applies_fine_and_proportional_interest(
        self, _unit, _user
    ):
        collection = _new_collection(
            _unit,
            dueDate=timezone.localdate() - timedelta(days=60),
        )

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        # 1000 * 2% = 20,00 de multa; 1000 * 1% * (60 / 30) = 20,00.
        assert result.fineAmount == Decimal("20.00")
        assert result.interestAmount == Decimal("20.00")
        assert result.totalAmount == Decimal("945.00")
        assert result.balance == Decimal("945.00")
        assert result.status == Collection.Status.EXPIRED

    def test_create_not_due_ignores_fine_and_interest(
        self, _unit, _user
    ):
        collection = _new_collection(_unit, dueDate=timezone.localdate())

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.fineAmount == Decimal("0.00")
        assert result.interestAmount == Decimal("0.00")
        assert result.totalAmount == Decimal("905.00")
        assert result.balance == Decimal("905.00")
        assert result.status == Collection.Status.TO_BE_WON

    def test_create_requires_title(self, _unit, _user):
        collection = _new_collection(_unit, title="")

        with pytest.raises(CollectionValidationError):
            CollectionService.save_instance(
                collection, user=_user, is_new=True
            )

    def test_create_requires_financial_operations(self, _unit, _user):
        collection = _new_collection(_unit, financialOperations=None)

        with pytest.raises(CollectionValidationError):
            CollectionService.save_instance(
                collection, user=_user, is_new=True
            )

    def test_create_requires_chart_of_accounts(self, _unit, _user):
        collection = _new_collection(_unit, chartOfAccounts=None)

        with pytest.raises(CollectionValidationError):
            CollectionService.save_instance(
                collection, user=_user, is_new=True
            )

    def test_create_rejects_chart_of_account_from_other_condominium(
        self, _unit, _chart_account_other, _user
    ):
        collection = _new_collection(
            _unit, chartOfAccounts=_chart_account_other
        )

        with pytest.raises(CollectionValidationError):
            CollectionService.save_instance(
                collection, user=_user, is_new=True
            )

    def test_create_persists_financial_relations_and_cash_account(
        self,
        _unit,
        _chart_account,
        _financial_transaction,
        _cash_account,
        _user,
    ):
        collection = _new_collection(
            _unit,
            chartOfAccounts=_chart_account,
            financialOperations=_financial_transaction,
            cashAccount=_cash_account,
        )

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.chartOfAccounts == _chart_account
        assert result.financialOperations == _financial_transaction
        assert result.cashAccount == _cash_account

    def test_create_rejects_cash_account_from_other_condominium(
        self,
        _unit_other_condo,
        _chart_account_other,
        _financial_transaction,
        _cash_account,
        _user,
    ):
        collection = _new_collection(
            _unit_other_condo,
            chartOfAccounts=_chart_account_other,
            financialOperations=_financial_transaction,
            cashAccount=_cash_account,
        )

        with pytest.raises(CollectionValidationError):
            CollectionService.save_instance(
                collection, user=_user, is_new=True
            )

    def test_create_rejects_inactive_cash_account(
        self,
        _unit,
        _chart_account,
        _financial_transaction,
        _cash_account,
        _user,
    ):
        _cash_account.is_active = False
        _cash_account.save(update_fields=["is_active"])
        collection = _new_collection(
            _unit,
            chartOfAccounts=_chart_account,
            financialOperations=_financial_transaction,
            cashAccount=_cash_account,
        )

        with pytest.raises(CollectionValidationError):
            CollectionService.save_instance(
                collection, user=_user, is_new=True
            )

    def test_create_marks_expired_when_due_date_is_in_the_past(
        self, _unit, _user
    ):
        collection = _new_collection(
            _unit,
            dueDate=timezone.localdate() - timedelta(days=1),
        )

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.status == Collection.Status.EXPIRED

    def test_due_date_today_is_to_be_won(self, _unit, _user):
        collection = _new_collection(
            _unit,
            dueDate=timezone.localdate(),
        )

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.status == Collection.Status.TO_BE_WON

    def test_discount_is_subtracted_from_total(self, _unit, _user):
        collection = _new_collection(
            _unit,
            originalValue=Decimal("100.00"),
            discountPercent=Decimal("10.00"),
            penaltyPercent=None,
            feesPercent=None,
            chargesPercent=None,
        )

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.discountAmount == Decimal("10.00")
        assert result.totalAmount == Decimal("90.00")

    def test_explicit_discount_amount_overrides_percent(
        self, _unit, _user
    ):
        collection = _new_collection(
            _unit,
            originalValue=Decimal("100.00"),
            discountPercent=Decimal("10.00"),
            penaltyPercent=None,
            feesPercent=None,
            chargesPercent=None,
        )
        collection.discountPercent = Decimal("10.00")

        result = CollectionService.save_instance(
            collection,
            user=_user,
            is_new=True,
            discount_amount="20,00",
        )

        assert result.discountPercent is None
        assert result.discountAmount == Decimal("20.00")
        assert result.totalAmount == Decimal("80.00")

    def test_original_value_is_optional(self, _unit, _user):
        collection = _new_collection(
            _unit,
            originalValue=None,
            discountPercent=None,
            penaltyPercent=None,
            feesPercent=None,
            chargesPercent=None,
        )

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.totalAmount is None
        assert result.discountAmount is None
        assert result.balance == Decimal("0.00")
        assert result.status == Collection.Status.TO_BE_WON

    def test_percent_above_limit_is_rejected(self, _unit, _user):
        collection = _new_collection(
            _unit,
            discountPercent=Decimal("100.01"),
        )

        with pytest.raises(CollectionValidationError):
            CollectionService.save_instance(
                collection, user=_user, is_new=True
            )

    def test_client_supplied_amounts_are_ignored(self, _unit, _user):
        collection = _new_collection(_unit)
        collection.discountAmount = Decimal("1.00")
        collection.totalAmount = Decimal("1.00")
        collection.balance = Decimal("1.00")
        collection.status = Collection.Status.PAID

        result = CollectionService.save_instance(
            collection, user=_user, is_new=True
        )

        assert result.discountAmount == Decimal("100.00")
        assert result.totalAmount == Decimal("905.00")
        assert result.balance == Decimal("905.00")
        assert result.status == Collection.Status.TO_BE_WON


@pytest.mark.django_db
class TestCollectionEditing:

    def test_edit_only_to_be_won(self, _expired_collection, _user):
        _expired_collection.originalValue = Decimal("200.00")

        with pytest.raises(CollectionTransitionError):
            CollectionService.save_instance(
                _expired_collection, user=_user, is_new=False
            )

    def test_edit_blocked_for_paid(self, _paid_collection, _user):
        _paid_collection.originalValue = Decimal("200.00")

        with pytest.raises(CollectionTransitionError):
            CollectionService.save_instance(
                _paid_collection, user=_user, is_new=False
            )

    def test_edit_blocked_for_inactive(self, _collection, _user):
        _collection.is_active = False
        _collection.save(update_fields=["is_active"])
        _collection.originalValue = Decimal("200.00")

        with pytest.raises(CollectionTransitionError):
            CollectionService.save_instance(
                _collection, user=_user, is_new=False
            )

    def test_edit_recalculates_and_preserves_audit(self, _collection, _user):
        created_by = _collection.created_by_id
        billing_date = _collection.billingDate
        _collection.originalValue = Decimal("200.00")
        _collection.discountPercent = None
        _collection.penaltyPercent = None
        _collection.feesPercent = None
        _collection.chargesPercent = None

        result = CollectionService.save_instance(
            _collection, user=_user, is_new=False
        )

        assert result.billingDate == billing_date
        assert result.created_by_id == created_by
        assert result.updated_by == _user
        assert result.totalAmount == Decimal("200.00")
        assert result.balance == Decimal("200.00")

    def test_edit_cannot_change_unit_with_linked_releases(
        self, _collection, _unit_two, _billing_release, _user
    ):
        _billing_release.collection = _collection
        _billing_release.save(update_fields=["collection"])
        _collection.condominium = _unit_two

        with pytest.raises(CollectionTransitionError):
            CollectionService.save_instance(
                _collection, user=_user, is_new=False
            )

    def test_edit_cannot_change_unit_with_linked_receivable(
        self,
        _collection,
        _unit_two,
        _accounts_receivable,
        _user,
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])
        _collection.condominium = _unit_two

        with pytest.raises(CollectionTransitionError):
            CollectionService.save_instance(
                _collection, user=_user, is_new=False
            )


@pytest.mark.django_db
class TestCollectionDeletion:

    def test_delete_only_to_be_won(self, _expired_collection, _user):
        with pytest.raises(CollectionTransitionError):
            CollectionService.delete_instance(
                _expired_collection, user=_user
            )

    def test_delete_to_be_won(self, _collection, _user):
        pk = _collection.pk

        CollectionService.delete_instance(_collection, user=_user)

        assert not Collection.objects.filter(pk=pk).exists()

    def test_delete_blocked_by_linked_release(
        self, _collection, _billing_release, _user
    ):
        _billing_release.collection = _collection
        _billing_release.save(update_fields=["collection"])

        with pytest.raises(CollectionTransitionError):
            CollectionService.delete_instance(_collection, user=_user)

    def test_delete_blocked_by_linked_receivable(
        self, _collection, _accounts_receivable, _user
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])

        with pytest.raises(CollectionTransitionError):
            CollectionService.delete_instance(_collection, user=_user)

@pytest.mark.django_db
class TestCollectionUpdateAction:

    def test_update_reports_partial_success(
        self, _collection, _paid_collection, _user
    ):
        results = CollectionService.update_collections(
            [_collection.pk, _paid_collection.pk],
            user=_user,
        )

        assert results[0]["success"] is True
        assert results[1]["success"] is False
        assert "paga" in results[1]["reason"]
        _paid_collection.refresh_from_db()
        assert "paga" in _paid_collection.errorStatus

    def test_update_marks_expired(self, _collection, _user):
        _collection.dueDate = timezone.localdate() - timedelta(days=1)
        _collection.save(update_fields=["dueDate"])

        results = CollectionService.update_collections(
            [_collection.pk], user=_user
        )

        assert results[0]["success"] is True
        _collection.refresh_from_db()
        assert _collection.status == Collection.Status.EXPIRED

    def test_update_applies_monthly_late_interest(
        self, _collection, _user
    ):
        _collection.dueDate = timezone.localdate() - timedelta(days=60)
        _collection.save(update_fields=["dueDate"])

        CollectionService.update_collections([_collection.pk], user=_user)

        _collection.refresh_from_db()
        # 1000 * 2% = 20,00 de multa; 1000 * 1% * (60 / 30) = 20,00.
        assert _collection.fineAmount == Decimal("20.00")
        assert _collection.interestAmount == Decimal("20.00")
        assert _collection.totalAmount == Decimal("945.00")
        assert _collection.balance == Decimal("945.00")
        assert _collection.status == Collection.Status.EXPIRED

    def test_update_interest_is_not_accumulated(self, _collection, _user):
        _collection.dueDate = timezone.localdate() - timedelta(days=60)
        _collection.save(update_fields=["dueDate"])

        CollectionService.update_collections([_collection.pk], user=_user)
        CollectionService.update_collections([_collection.pk], user=_user)

        _collection.refresh_from_db()
        assert _collection.fineAmount == Decimal("20.00")
        assert _collection.interestAmount == Decimal("20.00")
        assert _collection.totalAmount == Decimal("945.00")

    def test_update_without_late_days_has_no_fine_or_interest(
        self, _collection, _user
    ):
        CollectionService.update_collections([_collection.pk], user=_user)

        _collection.refresh_from_db()
        assert _collection.fineAmount == Decimal("0.00")
        assert _collection.interestAmount == Decimal("0.00")
        assert _collection.totalAmount == Decimal("905.00")
        assert _collection.balance == Decimal("905.00")

    def test_update_before_due_date_zeroes_stored_fine_and_interest(
        self, _collection, _user
    ):
        _collection.fineAmount = Decimal("20.00")
        _collection.interestAmount = Decimal("10.00")
        _collection.totalAmount = Decimal("935.00")
        _collection.balance = Decimal("935.00")
        _collection.save(
            update_fields=[
                "fineAmount",
                "interestAmount",
                "totalAmount",
                "balance",
            ]
        )

        CollectionService.update_collections([_collection.pk], user=_user)

        _collection.refresh_from_db()
        assert _collection.fineAmount == Decimal("0.00")
        assert _collection.interestAmount == Decimal("0.00")
        assert _collection.totalAmount == Decimal("905.00")
        assert _collection.balance == Decimal("905.00")
        assert _collection.status == Collection.Status.TO_BE_WON

    def test_update_without_fees_percent_has_no_interest(
        self, _collection, _user
    ):
        _collection.dueDate = timezone.localdate() - timedelta(days=30)
        _collection.feesPercent = None
        _collection.save(update_fields=["dueDate", "feesPercent"])

        CollectionService.update_collections([_collection.pk], user=_user)

        _collection.refresh_from_db()
        assert _collection.fineAmount == Decimal("20.00")
        assert _collection.interestAmount is None
        assert _collection.totalAmount == Decimal("925.00")

    def test_update_rejects_inactive(self, _collection, _user):
        _collection.is_active = False
        _collection.save(update_fields=["is_active"])

        results = CollectionService.update_collections(
            [_collection.pk], user=_user
        )

        assert results[0]["success"] is False
        assert "inativa" in results[0]["reason"]

    def test_update_clears_previous_error(self, _collection, _user):
        _collection.errorStatus = "erro anterior"
        _collection.save(update_fields=["errorStatus"])

        CollectionService.update_collections([_collection.pk], user=_user)

        _collection.refresh_from_db()
        assert _collection.errorStatus == ""

    def test_update_preserves_fixed_discount_amount(
        self, _unit, _user
    ):
        collection = _new_collection(
            _unit,
            originalValue=Decimal("100.00"),
            discountPercent=None,
            penaltyPercent=None,
            feesPercent=None,
            chargesPercent=None,
        )
        CollectionService.save_instance(
            collection,
            user=_user,
            is_new=True,
            discount_amount="15,00",
        )

        results = CollectionService.update_collections(
            [collection.pk], user=_user
        )

        assert results[0]["success"] is True
        collection.refresh_from_db()
        assert collection.discountPercent is None
        assert collection.discountAmount == Decimal("15.00")
        assert collection.totalAmount == Decimal("85.00")
        assert collection.balance == Decimal("85.00")

    def test_missing_record_is_reported(self, _user):
        results = CollectionService.update_collections([999999], user=_user)

        assert results[0]["success"] is False
        assert "não encontrada" in results[0]["reason"]


@pytest.mark.django_db
class TestCollectionComposition:

    def test_link_release_with_same_unit(
        self, _collection, _billing_release, _user
    ):
        linked = CollectionService.link_new_releases(
            _collection, [_billing_release.pk], user=_user
        )

        assert linked == [_billing_release]
        _billing_release.refresh_from_db()
        assert _billing_release.collection_id == _collection.pk
        assert _billing_release.updated_by == _user

    def test_link_requires_cobranca_status(
        self, _collection, _new_release, _user
    ):
        with pytest.raises(CollectionTransitionError):
            CollectionService.link_new_releases(
                _collection, [_new_release.pk], user=_user
            )

    def test_link_requires_same_unit(
        self,
        _collection,
        _unit_two,
        _resident_two,
        _chart_account,
        _fund,
        _user,
    ):
        release = NewRelease.objects.create(
            condominium=_unit_two,
            paymaster=_resident_two,
            title="Outro lançamento",
            scope=date(2026, 6, 1),
            launchDate=date(2026, 6, 10),
            chartOfAccounts=_chart_account,
            fund=_fund,
            launchType=NewRelease.LaunchType.DEBITO,
            value=Decimal("10.00"),
            status=NewRelease.Status.COBRANCA,
            created_by=_user,
            updated_by=_user,
        )

        with pytest.raises(CollectionValidationError):
            CollectionService.link_new_releases(
                _collection, [release.pk], user=_user
            )

    def test_link_rejects_release_of_another_collection(
        self,
        _collection,
        _unit,
        _resident,
        _chart_account,
        _fund,
        _user,
    ):
        other = Collection.objects.create(
            condominium=_unit,
            title="Outra cobrança",
            billingDate=date(2026, 7, 5),
            scope=date(2026, 7, 1),
            discountDeadline=date(2026, 7, 10),
            dueDate=date(2099, 7, 10),
            financialOperations=(
                FinancialTransaction.objects.order_by("id").first()
            ),
            chartOfAccounts=ChartOfAccount.objects.order_by("id").first(),
            cashAccount=None,
            created_by=_user,
            updated_by=_user,
        )
        release = NewRelease.objects.create(
            condominium=_unit,
            paymaster=_resident,
            title="Lançamento de outra cobrança",
            scope=date(2026, 7, 1),
            launchDate=date(2026, 7, 10),
            chartOfAccounts=_chart_account,
            fund=_fund,
            launchType=NewRelease.LaunchType.DEBITO,
            value=Decimal("10.00"),
            status=NewRelease.Status.COBRANCA,
            collection=other,
            created_by=_user,
            updated_by=_user,
        )

        with pytest.raises(CollectionTransitionError):
            CollectionService.link_new_releases(
                _collection, [release.pk], user=_user
            )
