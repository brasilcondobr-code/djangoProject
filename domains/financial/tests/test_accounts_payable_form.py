from datetime import date
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms.models import inlineformset_factory
from django.utils import timezone

from domains.financial.forms import (
    AccountsPayableForm,
    AccountsPayablePaymentForm,
    AccountsPayablePaymentFormSet,
    AccountsPayablePaymentInlineForm,
)
from domains.financial.models import AccountsPayable, AccountsPayablePayment


def _payment_management_data(**row):
    data = {
        "payments-TOTAL_FORMS": "1",
        "payments-INITIAL_FORMS": "0",
        "payments-MIN_NUM_FORMS": "0",
        "payments-MAX_NUM_FORMS": "1000",
    }
    data.update(
        {f"payments-0-{name}": value for name, value in row.items()}
    )
    return data


def _uploaded_file(name="documento.pdf", content=b"conteudo"):
    return SimpleUploadedFile(name, content, content_type="application/pdf")


def _payment_formset(payable, data, files=None):
    factory = inlineformset_factory(
        AccountsPayable,
        AccountsPayablePayment,
        form=AccountsPayablePaymentInlineForm,
        formset=AccountsPayablePaymentFormSet,
        extra=1,
        fields=("financialTransaction", "creditDate", "amountCredit"),
    )
    if files is None and (
        data.get("payments-0-financialTransaction")
        or data.get("payments-0-amountCredit")
    ):
        files = {"payments-0-fileCredit": [_uploaded_file()]}
    return factory(data=data, files=files, instance=payable)


def _make_form(*args, files=None, **kwargs):
    if files is None:
        files = {"file": [_uploaded_file()]}
    return AccountsPayableForm(*args, files=files, **kwargs)


def _form_data(condo, entity, chart_account, financial_transaction, **overrides):
    data = {
        "condominium": condo.pk,
        "paymaster": entity.pk,
        "financialOperations": financial_transaction.pk,
        "title": "Energia elétrica",
        "scope": "01-2026",
        "dueDate": "2099-01-10",
        "documentNumber": "NF-001",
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
class TestAccountsPayableForm:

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
        form = AccountsPayableForm()
        today = timezone.localdate()

        assert form.initial["scope"] == today.strftime("%m-%Y")
        assert form.initial["dueDate"] == today
        assert form.instance.recordDate == today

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

    def test_duplicate_combination_is_rejected_on_add(
        self,
        _accounts_payable,
    ):
        _accounts_payable.recordDate = timezone.localdate()
        _accounts_payable.save(update_fields=["recordDate"])
        form = _make_form(
            data=_form_data(
                _accounts_payable.condominium,
                _accounts_payable.paymaster,
                _accounts_payable.chartOfAccounts,
                _accounts_payable.financialOperations,
                title=_accounts_payable.title,
                scope="01-2026",
                dueDate="2099-01-10",
            )
        )

        assert not form.is_valid()
        assert "Já existe uma conta a pagar" in str(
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

    def test_initial_values_are_formatted(self, _accounts_payable):
        form = AccountsPayableForm(instance=_accounts_payable)

        assert form.initial["scope"] == "01-2026"
        assert form.initial["originalValue"] == "1.000,00"
        assert form.initial["discountPercent"] == "10,00"


@pytest.mark.django_db
class TestAccountsPayablePaymentForm:

    def test_valid_payment_within_balance(
        self, _accounts_payable, _financial_transaction
    ):
        form = AccountsPayablePaymentForm(
            data={
                "accountsPayable": _accounts_payable.pk,
                "financialTransaction": _financial_transaction.pk,
                "creditDate": "2026-01-20",
                "amountCredit": "400,00",
            },
            files={"fileCredit": [_uploaded_file()]},
            accounts_payables=AccountsPayable.objects.filter(
                pk=_accounts_payable.pk
            ),
        )

        assert form.is_valid(), form.errors
        assert str(form.cleaned_data["amountCredit"]) == "400.00"

    def test_amount_above_balance_is_rejected(
        self, _accounts_payable, _financial_transaction
    ):
        form = AccountsPayablePaymentForm(
            data={
                "accountsPayable": _accounts_payable.pk,
                "financialTransaction": _financial_transaction.pk,
                "creditDate": "2026-01-20",
                "amountCredit": "1.000,00",
            },
            accounts_payables=AccountsPayable.objects.filter(
                pk=_accounts_payable.pk
            ),
        )

        assert not form.is_valid()
        assert "amountCredit" in form.errors

    def test_zero_amount_is_rejected(
        self, _accounts_payable, _financial_transaction
    ):
        form = AccountsPayablePaymentForm(
            data={
                "accountsPayable": _accounts_payable.pk,
                "financialTransaction": _financial_transaction.pk,
                "creditDate": "2026-01-20",
                "amountCredit": "0,00",
            },
            accounts_payables=AccountsPayable.objects.filter(
                pk=_accounts_payable.pk
            ),
        )

        assert not form.is_valid()
        assert "amountCredit" in form.errors

    def test_queryset_is_restricted(self):
        form = AccountsPayablePaymentForm(
            accounts_payables=AccountsPayable.objects.none()
        )

        assert not form.fields["accountsPayable"].queryset.exists()

    def test_amount_uses_same_mask_as_original_value(self):
        payment_field = AccountsPayablePaymentForm()["amountCredit"].field
        payment_attrs = payment_field.widget.attrs
        original_attrs = AccountsPayableForm()[
            "originalValue"
        ].field.widget.attrs

        for attr in ("class", "placeholder", "inputmode", "autocomplete"):
            assert payment_attrs[attr] == original_attrs[attr]


@pytest.mark.django_db
class TestAccountsPayablePaymentInlineForm:

    def test_valid_payment_row(
        self, _accounts_payable, _financial_transaction
    ):
        data = _payment_management_data(
            financialTransaction=_financial_transaction.pk,
            creditDate="2026-01-20",
            amountCredit="100,00",
        )

        formset = _payment_formset(_accounts_payable, data)

        assert formset.is_valid(), formset.errors
        assert formset.forms[0].cleaned_data["amountCredit"] == Decimal(
            "100.00"
        )

    def test_empty_row_is_ignored(self, _accounts_payable):
        formset = _payment_formset(
            _accounts_payable, _payment_management_data()
        )

        assert formset.is_valid(), formset.errors
        assert not formset.has_changed()

    def test_row_with_only_date_is_ignored(self, _accounts_payable):
        data = _payment_management_data(
            creditDate=timezone.localdate().isoformat()
        )

        formset = _payment_formset(_accounts_payable, data)

        assert formset.is_valid(), formset.errors
        assert not formset.has_changed()

    def test_row_above_balance_is_rejected(
        self, _accounts_payable, _financial_transaction
    ):
        data = _payment_management_data(
            financialTransaction=_financial_transaction.pk,
            creditDate="2026-01-20",
            amountCredit="1.000,00",
        )

        formset = _payment_formset(_accounts_payable, data)

        assert not formset.is_valid()
        assert any(
            "excede o saldo" in str(error)
            for error in formset.non_form_errors()
        )

    def test_existing_rows_are_disabled(
        self, _accounts_payable_payment
    ):
        payable = _accounts_payable_payment.accountsPayable
        formset = _payment_formset(
            payable,
            {
                "payments-TOTAL_FORMS": "1",
                "payments-INITIAL_FORMS": "1",
                "payments-MIN_NUM_FORMS": "0",
                "payments-MAX_NUM_FORMS": "1000",
                "payments-0-id": str(_accounts_payable_payment.pk),
            },
        )
        form = formset.forms[0]

        assert form.instance.pk == _accounts_payable_payment.pk
        for field_name in (
            "financialTransaction",
            "creditDate",
            "amountCredit",
            "fileCredit",
        ):
            assert form.fields[field_name].disabled is True
        assert form.has_changed() is False
