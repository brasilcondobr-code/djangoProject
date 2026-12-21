from datetime import date
from decimal import Decimal

import pytest
from django import forms
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms.models import inlineformset_factory
from django.utils import timezone

from domains.financial.forms import (
    AccountsReceivableForm,
    AccountsReceivableReceiptForm,
    AccountsReceivableReceiptFormSet,
    AccountsReceivableReceiptInlineForm,
)
from domains.financial.models import (
    AccountsReceivable,
    AccountsReceivableReceipt,
)


def _receipt_management_data(**row):
    data = {
        "receipts-TOTAL_FORMS": "1",
        "receipts-INITIAL_FORMS": "0",
        "receipts-MIN_NUM_FORMS": "0",
        "receipts-MAX_NUM_FORMS": "1000",
    }
    data.update(
        {f"receipts-0-{name}": value for name, value in row.items()}
    )
    return data


def _uploaded_file(name="documento.pdf", content=b"conteudo"):
    return SimpleUploadedFile(name, content, content_type="application/pdf")


def _receipt_formset(receivable, data, files=None):
    factory = inlineformset_factory(
        AccountsReceivable,
        AccountsReceivableReceipt,
        form=AccountsReceivableReceiptInlineForm,
        formset=AccountsReceivableReceiptFormSet,
        extra=1,
        fields=("financialTransaction", "creditDate", "amountCredit"),
    )
    return factory(data=data, files=files, instance=receivable)


def _make_form(*args, **kwargs):
    return AccountsReceivableForm(*args, **kwargs)


def _form_data(condo, entity, chart_account, financial_transaction, **overrides):
    data = {
        "condominium": condo.pk,
        "paymaster": entity.pk,
        "financialOperations": financial_transaction.pk,
        "title": "Aluguel de salão",
        "scope": "01-2026",
        "dueDate": "2099-01-10",
        "documentNumber": "REC-001",
        "originalValue": "1.000,00",
        "discountPercent": "10,00",
        "penaltyPercent": "2,00",
        "feesPercent": "1,00",
        "chargesPercent": "0,50",
        "chartOfAccounts": chart_account.pk,
        "is_active": "on",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
class TestAccountsReceivableForm:

    def test_valid_form_normalizes_scope_and_values(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
            )
        )

        assert form.is_valid(), form.errors
        cleaned = form.cleaned_data
        assert cleaned["scope"] == date(2026, 1, 1)
        assert str(cleaned["originalValue"]) == "1000.00"
        assert str(cleaned["discountPercent"]) == "10.00"

    def test_new_form_defaults_scope_and_due_date(self):
        form = AccountsReceivableForm()
        today = timezone.localdate()

        assert form.initial["scope"] == today.strftime("%m-%Y")
        assert form.initial["dueDate"] == today
        assert form.instance.receivedDate == today

    def test_clean_refreshes_total_and_balance(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
            )
        )

        assert form.is_valid(), form.errors
        assert form.instance.totalAmount == Decimal("935.00")
        assert form.instance.balance == Decimal("935.00")

    @pytest.mark.parametrize("raw_scope", ["2026-01", "1-2026", "13-2026"])
    def test_invalid_scope_formats(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        raw_scope,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                scope=raw_scope,
            )
        )

        assert not form.is_valid()
        assert "scope" in form.errors

    def test_required_fields(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                condominium="",
                paymaster="",
                financialOperations="",
                title="",
                dueDate="",
                chartOfAccounts="",
            )
        )

        assert not form.is_valid()
        for field in (
            "condominium",
            "paymaster",
            "financialOperations",
            "title",
            "dueDate",
            "chartOfAccounts",
        ):
            assert field in form.errors

    def test_percent_above_one_hundred_is_rejected(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                discountPercent="100,01",
            )
        )

        assert not form.is_valid()
        assert "discountPercent" in form.errors

    def test_negative_original_value_is_rejected(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                originalValue="-1,00",
            )
        )

        assert not form.is_valid()
        assert "originalValue" in form.errors

    def test_original_value_is_optional(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                originalValue="",
            )
        )

        assert form.is_valid(), form.errors
        assert form.cleaned_data["originalValue"] is None

    def test_attachments_are_optional_on_create(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
            )
        )

        assert form.is_valid(), form.errors
        assert form.cleaned_data["file"] == []

    def test_invalid_attachment_extension_is_rejected(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
            ),
            files={
                "file": [
                    SimpleUploadedFile(
                        "documento.exe",
                        b"conteudo",
                        content_type="application/octet-stream",
                    )
                ]
            },
        )

        assert not form.is_valid()
        assert "file" in form.errors

    def test_duplicate_combination_is_rejected_on_add(
        self,
        _accounts_receivable,
    ):
        _accounts_receivable.receivedDate = timezone.localdate()
        _accounts_receivable.save(update_fields=["receivedDate"])
        form = _make_form(
            data=_form_data(
                _accounts_receivable.condominium,
                _accounts_receivable.paymaster,
                _accounts_receivable.chartOfAccounts,
                _accounts_receivable.financialOperations,
                title=_accounts_receivable.title,
                scope="01-2026",
                dueDate="2099-01-10",
            )
        )

        assert not form.is_valid()
        assert "Já existe uma conta a receber" in str(
            form.non_field_errors()
        )

    def test_chart_account_must_belong_to_condominium(
        self,
        _condo,
        _entity,
        _chart_account_other,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account_other,
                _financial_transaction,
            )
        )

        assert not form.is_valid()
        assert "chartOfAccounts" in form.errors

    def test_cash_account_must_belong_to_condominium(
        self,
        _condo_two,
        _entity,
        _chart_account_other,
        _financial_transaction,
        _cash_account,
    ):
        form = _make_form(
            data=_form_data(
                _condo_two,
                _entity,
                _chart_account_other,
                _financial_transaction,
                cashAccount=_cash_account.pk,
            )
        )

        assert not form.is_valid()
        assert "cashAccount" in form.errors

    def test_inactive_entity_is_rejected(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        _entity.is_active = False
        _entity.save(update_fields=["is_active"])
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
            )
        )

        assert not form.is_valid()
        assert "paymaster" in form.errors

    def test_initial_values_are_formatted(self, _accounts_receivable):
        form = AccountsReceivableForm(instance=_accounts_receivable)

        assert form.initial["scope"] == "01-2026"
        assert form.initial["originalValue"] == "1.000,00"
        assert form.initial["discountPercent"] == "10,00"

    def test_save_persists_attachments(
        self, _accounts_receivable, _user
    ):
        form = AccountsReceivableForm(
            data=_form_data(
                _accounts_receivable.condominium,
                _accounts_receivable.paymaster,
                _accounts_receivable.chartOfAccounts,
                _accounts_receivable.financialOperations,
                title="Nova conta",
            ),
            files={"file": [_uploaded_file()]},
        )

        assert form.is_valid(), form.errors
        receivable = form.save()

        assert receivable.attachments.count() == 1

    def test_receivable_collection_field_is_searchable_multiselect(
        self, _collection, _collection_two
    ):
        form = _make_form()
        field = form.fields["receivableCollection"]

        assert field.required is False
        assert isinstance(field.widget, forms.SelectMultiple)
        assert field.widget.attrs["data-placeholder"]
        rendered = field.widget.render(
            "receivableCollection", field.queryset.values_list("pk", flat=True)
        )
        assert "<select" in rendered
        assert 'multiple' in rendered
        assert 'data-placeholder="Selecione as cobranças cadastradas"' in rendered
        choices = list(field.queryset)
        assert _collection in choices
        assert _collection_two in choices
        label = field.label_from_instance(_collection)
        assert _collection.title in label
        assert str(_collection.condominium) in label
        assert "905,00" in label

    def test_initial_composition_lists_linked_collections(
        self, _accounts_receivable, _collection
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])

        form = AccountsReceivableForm(instance=_accounts_receivable)

        assert form.initial["receivableCollection"] == [_collection.pk]

    def test_form_accepts_compatible_collection(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _collection,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                receivableCollection=[_collection.pk],
            )
        )

        assert form.is_valid(), form.errors
        assert list(form.cleaned_data["receivableCollection"]) == [
            _collection
        ]

    def test_form_rejects_collection_from_other_condominium(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _collection_other_condo,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                receivableCollection=[_collection_other_condo.pk],
            )
        )

        assert not form.is_valid()
        assert "receivableCollection" in form.errors

    def test_form_rejects_collection_linked_to_other_receivable(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _partial_accounts_receivable,
        _collection,
    ):
        _collection.accountsReceivable = _partial_accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                receivableCollection=[_collection.pk],
            )
        )

        assert not form.is_valid()
        assert "receivableCollection" in form.errors
        assert "outra conta a receber" in str(
            form.errors["receivableCollection"]
        )

    def test_form_rejects_nonexistent_collection(
        self,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        form = _make_form(
            data=_form_data(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                receivableCollection=["999999"],
            )
        )

        assert not form.is_valid()
        assert "receivableCollection" in form.errors


@pytest.mark.django_db
class TestAccountsReceivableReceiptForm:

    def test_valid_receipt_within_balance(
        self, _accounts_receivable, _financial_transaction
    ):
        form = AccountsReceivableReceiptForm(
            data={
                "accountsReceivable": _accounts_receivable.pk,
                "financialTransaction": _financial_transaction.pk,
                "creditDate": "2026-01-20",
                "amountCredit": "400,00",
            },
            accounts_receivables=AccountsReceivable.objects.filter(
                pk=_accounts_receivable.pk
            ),
        )

        assert form.is_valid(), form.errors
        assert str(form.cleaned_data["amountCredit"]) == "400.00"

    def test_amount_above_balance_is_rejected(
        self, _accounts_receivable, _financial_transaction
    ):
        form = AccountsReceivableReceiptForm(
            data={
                "accountsReceivable": _accounts_receivable.pk,
                "financialTransaction": _financial_transaction.pk,
                "creditDate": "2026-01-20",
                "amountCredit": "1.000,00",
            },
            accounts_receivables=AccountsReceivable.objects.filter(
                pk=_accounts_receivable.pk
            ),
        )

        assert not form.is_valid()
        assert "amountCredit" in form.errors

    def test_zero_amount_is_rejected(
        self, _accounts_receivable, _financial_transaction
    ):
        form = AccountsReceivableReceiptForm(
            data={
                "accountsReceivable": _accounts_receivable.pk,
                "financialTransaction": _financial_transaction.pk,
                "creditDate": "2026-01-20",
                "amountCredit": "0,00",
            },
            accounts_receivables=AccountsReceivable.objects.filter(
                pk=_accounts_receivable.pk
            ),
        )

        assert not form.is_valid()
        assert "amountCredit" in form.errors

    def test_attachments_are_optional(
        self, _accounts_receivable, _financial_transaction
    ):
        form = AccountsReceivableReceiptForm(
            data={
                "accountsReceivable": _accounts_receivable.pk,
                "financialTransaction": _financial_transaction.pk,
                "creditDate": "2026-01-20",
                "amountCredit": "400,00",
            },
            accounts_receivables=AccountsReceivable.objects.filter(
                pk=_accounts_receivable.pk
            ),
        )

        assert form.is_valid(), form.errors

    def test_queryset_is_restricted(self):
        form = AccountsReceivableReceiptForm(
            accounts_receivables=AccountsReceivable.objects.none()
        )

        assert not form.fields["accountsReceivable"].queryset.exists()

    def test_amount_uses_same_mask_as_original_value(self):
        receipt_attrs = AccountsReceivableReceiptForm()[
            "amountCredit"
        ].field.widget.attrs
        original_attrs = AccountsReceivableForm()[
            "originalValue"
        ].field.widget.attrs

        for attr in ("class", "placeholder", "inputmode", "autocomplete"):
            assert receipt_attrs[attr] == original_attrs[attr]


@pytest.mark.django_db
class TestAccountsReceivableReceiptInlineForm:

    def test_valid_receipt_row(
        self, _accounts_receivable, _financial_transaction
    ):
        data = _receipt_management_data(
            financialTransaction=_financial_transaction.pk,
            creditDate="2026-01-20",
            amountCredit="100,00",
        )

        formset = _receipt_formset(_accounts_receivable, data)

        assert formset.is_valid(), formset.errors
        assert formset.forms[0].cleaned_data["amountCredit"] == Decimal(
            "100.00"
        )

    def test_empty_row_is_ignored(self, _accounts_receivable):
        formset = _receipt_formset(
            _accounts_receivable, _receipt_management_data()
        )

        assert formset.is_valid(), formset.errors
        assert not formset.has_changed()

    def test_row_with_only_date_is_ignored(self, _accounts_receivable):
        data = _receipt_management_data(
            creditDate=timezone.localdate().isoformat()
        )

        formset = _receipt_formset(_accounts_receivable, data)

        assert formset.is_valid(), formset.errors
        assert not formset.has_changed()

    def test_row_above_balance_is_rejected(
        self, _accounts_receivable, _financial_transaction
    ):
        data = _receipt_management_data(
            financialTransaction=_financial_transaction.pk,
            creditDate="2026-01-20",
            amountCredit="1.000,00",
        )

        formset = _receipt_formset(_accounts_receivable, data)

        assert not formset.is_valid()
        assert any(
            "excede o saldo" in str(error)
            for error in formset.non_form_errors()
        )

    def test_row_without_operation_is_rejected(
        self, _accounts_receivable
    ):
        data = _receipt_management_data(
            creditDate="2026-01-20",
            amountCredit="100,00",
        )

        formset = _receipt_formset(_accounts_receivable, data)

        assert not formset.is_valid()
        assert formset.forms[0].errors

    def test_row_with_only_attachment_is_rejected(
        self, _accounts_receivable
    ):
        data = _receipt_management_data(
            creditDate="2026-01-20",
        )

        formset = _receipt_formset(
            _accounts_receivable,
            data,
            files={"receipts-0-fileCredit": _uploaded_file()},
        )

        assert not formset.is_valid()
        assert formset.forms[0].errors

    def test_existing_rows_are_disabled(
        self, _accounts_receivable_receipt
    ):
        receivable = _accounts_receivable_receipt.accountsReceivable
        formset = _receipt_formset(
            receivable,
            {
                "receipts-TOTAL_FORMS": "1",
                "receipts-INITIAL_FORMS": "1",
                "receipts-MIN_NUM_FORMS": "0",
                "receipts-MAX_NUM_FORMS": "1000",
                "receipts-0-id": str(_accounts_receivable_receipt.pk),
            },
        )
        form = formset.forms[0]

        assert form.instance.pk == _accounts_receivable_receipt.pk
        for field_name in (
            "financialTransaction",
            "creditDate",
            "amountCredit",
            "fileCredit",
        ):
            assert form.fields[field_name].disabled is True
        assert form.has_changed() is False
