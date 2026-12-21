from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from domains.financial.exceptions import (
    AccountsReceivableTransitionError,
    AccountsReceivableValidationError,
)
from domains.financial.models import (
    AccountsReceivable,
    AccountsReceivableReceipt,
)
from domains.financial.services import AccountsReceivableService


def _new_receivable(condo, entity, chart_account, transaction, **overrides):
    data = {
        "condominium": condo,
        "paymaster": entity,
        "financialOperations": transaction,
        "title": "Aluguel de salão",
        "scope": date(2026, 5, 1),
        "dueDate": date(2099, 5, 10),
        "documentNumber": "REC-001",
        "originalValue": Decimal("1000.00"),
        "discountPercent": Decimal("10.00"),
        "penaltyPercent": Decimal("2.00"),
        "feesPercent": Decimal("1.00"),
        "chargesPercent": Decimal("0.50"),
        "chartOfAccounts": chart_account,
    }
    data.update(overrides)
    return AccountsReceivable(**data)


@pytest.mark.django_db
class TestAccountsReceivableCreation:

    def test_create_sets_server_fields_and_calculated_values(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
            _condo, _entity, _chart_account, _financial_transaction
        )

        result = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
        )

        assert result.pk is not None
        assert result.receivedDate == timezone.localdate()
        assert result.created_by == _user
        assert result.updated_by == _user
        assert result.status == AccountsReceivable.Status.TO_BE_WON
        assert result.discountAmount == Decimal("100.00")
        assert result.fineAmount == Decimal("20.00")
        assert result.interestAmount == Decimal("10.00")
        assert result.chargesAmount == Decimal("5.00")
        assert result.totalAmount == Decimal("935.00")
        assert result.balance == Decimal("935.00")
        assert result.errorStatus == ""

    def test_create_marks_expired_when_due_date_is_in_the_past(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            dueDate=timezone.localdate() - timedelta(days=1),
        )

        result = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
        )

        assert result.status == AccountsReceivable.Status.EXPIRED

    def test_due_date_today_is_to_be_won(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            dueDate=timezone.localdate(),
        )

        result = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
        )

        assert result.status == AccountsReceivable.Status.TO_BE_WON

    def test_discount_is_subtracted_from_total(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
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

        result = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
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
        receivable = _new_receivable(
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

        result = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
        )

        assert result.totalAmount is None
        assert result.discountAmount is None
        assert result.balance == Decimal("0.00")
        assert result.status == AccountsReceivable.Status.TO_BE_WON

    def test_client_supplied_amounts_are_ignored(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
            _condo, _entity, _chart_account, _financial_transaction
        )
        receivable.discountAmount = Decimal("1.00")
        receivable.totalAmount = Decimal("1.00")
        receivable.balance = Decimal("1.00")
        receivable.status = AccountsReceivable.Status.RECEIVED

        result = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
        )

        assert result.discountAmount == Decimal("100.00")
        assert result.totalAmount == Decimal("935.00")
        assert result.balance == Decimal("935.00")
        assert result.status == AccountsReceivable.Status.TO_BE_WON

    def test_chart_account_must_belong_to_condominium(
        self,
        _condo,
        _entity,
        _chart_account_other,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
            _condo,
            _entity,
            _chart_account_other,
            _financial_transaction,
        )

        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.save_instance(
                receivable, user=_user, is_new=True
            )

    def test_cash_account_must_belong_to_condominium(
        self,
        _condo_two,
        _entity,
        _chart_account_other,
        _cash_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
            _condo_two,
            _entity,
            _chart_account_other,
            _financial_transaction,
            cashAccount=_cash_account,
        )

        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.save_instance(
                receivable, user=_user, is_new=True
            )

    def test_inactive_cash_account_is_rejected(
        self,
        _condo,
        _entity,
        _chart_account,
        _cash_account,
        _financial_transaction,
        _user,
    ):
        _cash_account.is_active = False
        _cash_account.save(update_fields=["is_active"])
        receivable = _new_receivable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            cashAccount=_cash_account,
        )

        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.save_instance(
                receivable, user=_user, is_new=True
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
        receivable = _new_receivable(
            _condo, _entity, _chart_account, _financial_transaction
        )

        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.save_instance(
                receivable, user=_user, is_new=True
            )


@pytest.mark.django_db
class TestAccountsReceivableEditing:

    def test_edit_only_to_be_won(
        self, _expired_accounts_receivable, _user
    ):
        _expired_accounts_receivable.originalValue = Decimal("200.00")

        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.save_instance(
                _expired_accounts_receivable, user=_user, is_new=False
            )

    def test_edit_blocked_for_received(
        self, _received_accounts_receivable, _user
    ):
        _received_accounts_receivable.originalValue = Decimal("200.00")

        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.save_instance(
                _received_accounts_receivable, user=_user, is_new=False
            )

    def test_edit_blocked_for_inactive(self, _accounts_receivable, _user):
        _accounts_receivable.is_active = False
        _accounts_receivable.save(update_fields=["is_active"])
        _accounts_receivable.originalValue = Decimal("200.00")

        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.save_instance(
                _accounts_receivable, user=_user, is_new=False
            )

    def test_edit_recalculates_and_preserves_received_date(
        self, _accounts_receivable, _user
    ):
        created_by = _accounts_receivable.created_by_id
        received_date = _accounts_receivable.receivedDate
        _accounts_receivable.originalValue = Decimal("200.00")
        _accounts_receivable.discountPercent = None
        _accounts_receivable.penaltyPercent = None
        _accounts_receivable.feesPercent = None
        _accounts_receivable.chargesPercent = None

        result = AccountsReceivableService.save_instance(
            _accounts_receivable, user=_user, is_new=False
        )

        assert result.receivedDate == received_date
        assert result.created_by_id == created_by
        assert result.updated_by == _user
        assert result.totalAmount == Decimal("200.00")
        assert result.balance == Decimal("200.00")

    def test_edit_cannot_reduce_total_below_received(
        self, _accounts_receivable, _financial_transaction, _user
    ):
        AccountsReceivableService.register_receipt(
            _accounts_receivable,
            _financial_transaction,
            date(2026, 1, 20),
            Decimal("400.00"),
            files=[],
            user=_user,
        )
        _accounts_receivable.refresh_from_db()
        # Volta manualmente para "A vencer" para testar a regra de total.
        _accounts_receivable.status = AccountsReceivable.Status.TO_BE_WON
        _accounts_receivable.save(update_fields=["status"])
        _accounts_receivable.originalValue = Decimal("100.00")
        _accounts_receivable.discountPercent = None
        _accounts_receivable.penaltyPercent = None
        _accounts_receivable.feesPercent = None
        _accounts_receivable.chargesPercent = None

        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.save_instance(
                _accounts_receivable, user=_user, is_new=False
            )


@pytest.mark.django_db
class TestAccountsReceivableDeletion:

    def test_delete_only_to_be_won(
        self, _expired_accounts_receivable, _user
    ):
        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.delete_instance(
                _expired_accounts_receivable, user=_user
            )

    def test_delete_blocked_for_partial(
        self, _partial_accounts_receivable, _user
    ):
        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.delete_instance(
                _partial_accounts_receivable, user=_user
            )

    def test_delete_to_be_won(self, _accounts_receivable, _user):
        pk = _accounts_receivable.pk

        AccountsReceivableService.delete_instance(
            _accounts_receivable, user=_user
        )

        assert not AccountsReceivable.objects.filter(pk=pk).exists()

    def test_delete_blocked_by_receipt(
        self, _accounts_receivable_receipt, _user
    ):
        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.delete_instance(
                _accounts_receivable_receipt.accountsReceivable,
                user=_user,
            )

    def test_delete_removes_attachment_file(
        self, _accounts_receivable, _user
    ):
        from django.core.files.uploadedfile import SimpleUploadedFile

        from domains.financial.models import AccountsReceivableAttachment

        attachment = AccountsReceivableAttachment.objects.create(
            accountsReceivable=_accounts_receivable,
            file=SimpleUploadedFile("anexo.pdf", b"conteudo"),
            created_by=_user,
        )
        file_name = attachment.file.name

        AccountsReceivableService.delete_instance(
            _accounts_receivable, user=_user
        )

        assert not AccountsReceivableAttachment.objects.filter(
            pk=attachment.pk
        ).exists()
        storage = attachment.file.storage
        assert not storage.exists(file_name)

    def test_delete_blocked_by_linked_collection(
        self, _accounts_receivable, _collection, _user
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])

        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.delete_instance(
                _accounts_receivable, user=_user
            )

    def test_delete_many_reports_collection_link(
        self, _accounts_receivable, _collection, _user
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])

        results = AccountsReceivableService.delete_many(
            [_accounts_receivable.pk], user=_user
        )

        assert results[0]["success"] is False
        assert "cobranças vinculadas" in results[0]["reason"]
        assert AccountsReceivable.objects.filter(
            pk=_accounts_receivable.pk
        ).exists()


@pytest.mark.django_db
class TestAccountsReceivableComposition:

    def test_sync_collections_links_compatible_collection(
        self, _accounts_receivable, _collection, _user
    ):
        selected = AccountsReceivableService.sync_collections(
            _accounts_receivable,
            [_collection.pk, _collection.pk],
            user=_user,
        )

        assert [collection.pk for collection in selected] == [
            _collection.pk
        ]
        _collection.refresh_from_db()
        assert _collection.accountsReceivable_id == (
            _accounts_receivable.pk
        )
        assert _collection.updated_by == _user

    def test_sync_collections_unlinks_without_deleting(
        self, _accounts_receivable, _collection, _collection_two, _user
    ):
        AccountsReceivableService.sync_collections(
            _accounts_receivable,
            [_collection.pk, _collection_two.pk],
            user=_user,
        )

        AccountsReceivableService.sync_collections(
            _accounts_receivable,
            [_collection_two.pk],
            user=_user,
        )

        _collection.refresh_from_db()
        _collection_two.refresh_from_db()
        assert _collection.accountsReceivable_id is None
        assert _collection_two.accountsReceivable_id == (
            _accounts_receivable.pk
        )

    def test_sync_collections_rejects_other_condominium(
        self, _accounts_receivable, _collection_other_condo, _user
    ):
        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.sync_collections(
                _accounts_receivable,
                [_collection_other_condo.pk],
                user=_user,
            )

        _collection_other_condo.refresh_from_db()
        assert _collection_other_condo.accountsReceivable_id is None

    def test_sync_collections_rejects_collection_linked_to_other(
        self,
        _accounts_receivable,
        _partial_accounts_receivable,
        _collection,
        _user,
    ):
        _collection.accountsReceivable = _partial_accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])

        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.sync_collections(
                _accounts_receivable,
                [_collection.pk],
                user=_user,
            )

        _collection.refresh_from_db()
        assert _collection.accountsReceivable_id == (
            _partial_accounts_receivable.pk
        )

    @pytest.mark.parametrize("invalid_ids", [[999999], ["abc"]])
    def test_sync_collections_rejects_invalid_ids(
        self, _accounts_receivable, _user, invalid_ids
    ):
        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.sync_collections(
                _accounts_receivable,
                invalid_ids,
                user=_user,
            )

    def test_sync_collections_rejects_non_editable_receivable(
        self,
        _expired_accounts_receivable,
        _collection,
        _user,
    ):
        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.sync_collections(
                _expired_accounts_receivable,
                [_collection.pk],
                user=_user,
            )

        _collection.refresh_from_db()
        assert _collection.accountsReceivable_id is None

    def test_sync_collections_allows_new_receivable(
        self,
        _accounts_receivable,
        _collection,
        _user,
    ):
        selected = AccountsReceivableService.sync_collections(
            _accounts_receivable,
            [_collection.pk],
            user=_user,
            is_new=True,
        )

        assert len(selected) == 1


@pytest.mark.django_db
class TestAccountsReceivableUpdateAction:

    def test_update_reports_partial_success(
        self,
        _accounts_receivable,
        _received_accounts_receivable,
        _user,
    ):
        results = AccountsReceivableService.update_accounts_receivable(
            [_accounts_receivable.pk, _received_accounts_receivable.pk],
            user=_user,
        )

        assert results[0]["success"] is True
        assert results[1]["success"] is False
        assert "Recebido" in results[1]["reason"]
        _received_accounts_receivable.refresh_from_db()
        assert "Recebido" in _received_accounts_receivable.errorStatus

    def test_update_rejects_partial(
        self, _partial_accounts_receivable, _user
    ):
        results = AccountsReceivableService.update_accounts_receivable(
            [_partial_accounts_receivable.pk], user=_user
        )

        assert results[0]["success"] is False
        assert "Parcial" in results[0]["reason"]

    def test_update_marks_expired(self, _accounts_receivable, _user):
        _accounts_receivable.dueDate = (
            timezone.localdate() - timedelta(days=1)
        )
        _accounts_receivable.save(update_fields=["dueDate"])

        results = AccountsReceivableService.update_accounts_receivable(
            [_accounts_receivable.pk], user=_user
        )

        assert results[0]["success"] is True
        _accounts_receivable.refresh_from_db()
        assert _accounts_receivable.status == AccountsReceivable.Status.EXPIRED

    def test_update_rejects_inactive(self, _accounts_receivable, _user):
        _accounts_receivable.is_active = False
        _accounts_receivable.save(update_fields=["is_active"])

        results = AccountsReceivableService.update_accounts_receivable(
            [_accounts_receivable.pk], user=_user
        )

        assert results[0]["success"] is False
        assert "inativa" in results[0]["reason"]

    def test_update_clears_previous_error(
        self, _accounts_receivable, _user
    ):
        _accounts_receivable.errorStatus = "erro anterior"
        _accounts_receivable.save(update_fields=["errorStatus"])

        AccountsReceivableService.update_accounts_receivable(
            [_accounts_receivable.pk], user=_user
        )

        _accounts_receivable.refresh_from_db()
        assert _accounts_receivable.errorStatus == ""

    def test_missing_record_is_reported(self, _user):
        results = AccountsReceivableService.update_accounts_receivable(
            [999999], user=_user
        )

        assert results[0]["success"] is False
        assert "não encontrada" in results[0]["reason"]


@pytest.mark.django_db
class TestAccountsReceivableReceipts:

    def test_partial_then_full_receipt(
        self, _accounts_receivable, _financial_transaction, _user
    ):
        AccountsReceivableService.register_receipt(
            _accounts_receivable,
            _financial_transaction,
            date(2026, 1, 20),
            Decimal("400.00"),
            files=[],
            user=_user,
        )

        _accounts_receivable.refresh_from_db()
        assert _accounts_receivable.balance == Decimal("535.00")
        assert _accounts_receivable.status == AccountsReceivable.Status.PARTIAL

        AccountsReceivableService.register_receipt(
            _accounts_receivable,
            _financial_transaction,
            date(2026, 1, 21),
            Decimal("535.00"),
            files=[],
            user=_user,
        )

        _accounts_receivable.refresh_from_db()
        assert _accounts_receivable.balance == Decimal("0.00")
        assert _accounts_receivable.status == AccountsReceivable.Status.RECEIVED
        assert AccountsReceivableReceipt.objects.filter(
            accountsReceivable=_accounts_receivable
        ).count() == 2

    def test_receipt_above_balance_is_rejected(
        self, _accounts_receivable, _financial_transaction, _user
    ):
        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.register_receipt(
                _accounts_receivable,
                _financial_transaction,
                date(2026, 1, 20),
                Decimal("935.01"),
                files=[],
                user=_user,
            )

        assert not AccountsReceivableReceipt.objects.filter(
            accountsReceivable=_accounts_receivable
        ).exists()

    def test_receipt_on_received_is_rejected(
        self, _received_accounts_receivable, _financial_transaction, _user
    ):
        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.register_receipt(
                _received_accounts_receivable,
                _financial_transaction,
                date(2026, 4, 20),
                Decimal("10.00"),
                files=[],
                user=_user,
            )

    def test_receipt_on_inactive_is_rejected(
        self, _accounts_receivable, _financial_transaction, _user
    ):
        _accounts_receivable.is_active = False
        _accounts_receivable.save(update_fields=["is_active"])

        with pytest.raises(AccountsReceivableTransitionError):
            AccountsReceivableService.register_receipt(
                _accounts_receivable,
                _financial_transaction,
                date(2026, 1, 20),
                Decimal("10.00"),
                files=[],
                user=_user,
            )

    def test_receipt_requires_active_financial_transaction(
        self, _accounts_receivable, _financial_transaction, _user
    ):
        _financial_transaction.is_active = False
        _financial_transaction.save(update_fields=["is_active"])

        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.register_receipt(
                _accounts_receivable,
                _financial_transaction,
                date(2026, 1, 20),
                Decimal("10.00"),
                files=[],
                user=_user,
            )

    def test_expired_receivable_accepts_receipt(
        self, _expired_accounts_receivable, _financial_transaction, _user
    ):
        AccountsReceivableService.register_receipt(
            _expired_accounts_receivable,
            _financial_transaction,
            date(2026, 2, 20),
            Decimal("40.00"),
            files=[],
            user=_user,
        )

        _expired_accounts_receivable.refresh_from_db()
        assert (
            _expired_accounts_receivable.status
            == AccountsReceivable.Status.PARTIAL
        )
        assert _expired_accounts_receivable.balance == Decimal("60.00")

    def test_partial_receivable_accepts_receipt(
        self, _partial_accounts_receivable, _financial_transaction, _user
    ):
        AccountsReceivableService.register_receipt(
            _partial_accounts_receivable,
            _financial_transaction,
            date(2026, 3, 20),
            Decimal("600.00"),
            files=[],
            user=_user,
        )

        _partial_accounts_receivable.refresh_from_db()
        assert (
            _partial_accounts_receivable.status
            == AccountsReceivable.Status.RECEIVED
        )
        assert _partial_accounts_receivable.balance == Decimal("0.00")

    def test_receipt_requires_total_amount(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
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
        receivable = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
        )

        with pytest.raises(AccountsReceivableValidationError):
            AccountsReceivableService.register_receipt(
                receivable,
                _financial_transaction,
                date(2026, 1, 20),
                Decimal("10.00"),
                files=[],
                user=_user,
            )

    def test_recalculate_uses_receipts(
        self, _accounts_receivable_receipt, _user
    ):
        receivable = _accounts_receivable_receipt.accountsReceivable

        result = AccountsReceivableService.recalculate(
            receivable, user=_user
        )

        assert result.balance == Decimal("835.00")
        assert result.status == AccountsReceivable.Status.PARTIAL
        assert result.errorStatus == ""

    def test_register_clears_error(
        self, _accounts_receivable, _financial_transaction, _user
    ):
        _accounts_receivable.errorStatus = "erro antigo"
        _accounts_receivable.save(update_fields=["errorStatus"])

        AccountsReceivableService.register_receipt(
            _accounts_receivable,
            _financial_transaction,
            date(2026, 1, 20),
            Decimal("100.00"),
            files=[],
            user=_user,
        )

        _accounts_receivable.refresh_from_db()
        assert _accounts_receivable.errorStatus == ""

    def test_receipt_with_attachment(self, _accounts_receivable, _user):
        from django.core.files.uploadedfile import SimpleUploadedFile

        AccountsReceivableService.register_receipt(
            _accounts_receivable,
            _accounts_receivable.financialOperations,
            date(2026, 1, 20),
            Decimal("100.00"),
            files=[
                SimpleUploadedFile("comprovante.pdf", b"conteudo")
            ],
            user=_user,
        )

        receipt = AccountsReceivableReceipt.objects.get(
            accountsReceivable=_accounts_receivable
        )
        assert receipt.attachments.count() == 1
        assert receipt.created_by == _user

    def test_delete_many_reports_each_item(
        self,
        _accounts_receivable,
        _received_accounts_receivable,
        _user,
    ):
        results = AccountsReceivableService.delete_many(
            [_accounts_receivable.pk, _received_accounts_receivable.pk],
            user=_user,
        )

        assert results[0]["success"] is True
        assert results[1]["success"] is False
        assert not AccountsReceivable.objects.filter(
            pk=_accounts_receivable.pk
        ).exists()
        assert AccountsReceivable.objects.filter(
            pk=_received_accounts_receivable.pk
        ).exists()

    def test_delete_many_missing_record(self, _user):
        results = AccountsReceivableService.delete_many(
            [999999], user=_user
        )

        assert results[0]["success"] is False
        assert "não encontrada" in results[0]["reason"]

    def test_scope_is_normalized_when_saving(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _user,
    ):
        receivable = _new_receivable(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            scope=date(2026, 8, 23),
        )

        result = AccountsReceivableService.save_instance(
            receivable, user=_user, is_new=True
        )

        assert result.scope == date(2026, 8, 1)
