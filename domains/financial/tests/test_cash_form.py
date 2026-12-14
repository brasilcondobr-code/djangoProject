from datetime import date
from decimal import Decimal

import pytest
from django.utils import timezone

from domains.financial.forms import CashForm
from domains.financial.models import Cash


@pytest.mark.django_db
class TestCashForm:

    def test_valid_inflow_form(self, _valid_cash_form_data):
        form = CashForm(data=_valid_cash_form_data)
        assert form.is_valid(), form.errors
        assert form.cleaned_data["value"] == Decimal("150.00")
        assert form.cleaned_data["scope"] == date(2026, 1, 1)

    def test_outflow_is_negative(self, _valid_cash_form_data):
        _valid_cash_form_data["releaseType"] = Cash.ReleaseType.OUTFLOW
        _valid_cash_form_data["value"] = "1.234,56"
        form = CashForm(data=_valid_cash_form_data)
        assert form.is_valid(), form.errors
        assert form.cleaned_data["value"] == Decimal("-1234.56")

    def test_zero_is_rejected(self, _valid_cash_form_data):
        _valid_cash_form_data["value"] = "0,00"
        form = CashForm(data=_valid_cash_form_data)
        assert not form.is_valid()
        assert "value" in form.errors

    @pytest.mark.parametrize("raw", ["1,234", "1.234,567", "abc"])
    def test_invalid_value_is_rejected(
        self, _valid_cash_form_data, raw
    ):
        _valid_cash_form_data["value"] = raw
        form = CashForm(data=_valid_cash_form_data)
        assert not form.is_valid()
        assert "value" in form.errors

    def test_invalid_scope_is_rejected(self, _valid_cash_form_data):
        _valid_cash_form_data["scope"] = "2026-01"
        form = CashForm(data=_valid_cash_form_data)
        assert not form.is_valid()
        assert "scope" in form.errors

    def test_initial_values_use_local_date(self, _cash_account):
        form = CashForm()
        today = timezone.localdate()
        assert form.initial["transactionDate"] == today
        assert form.initial["scope"] == today.strftime("%m-%Y")
        assert form.initial["releaseType"] == Cash.ReleaseType.INFLOW

    def test_inactive_cash_account_is_rejected(
        self, _cash_account, _valid_cash_form_data
    ):
        _cash_account.is_active = False
        _cash_account.save(update_fields=["is_active"])
        form = CashForm(data=_valid_cash_form_data)
        assert not form.is_valid()
        assert "cashAccount" in form.errors

    def test_cash_account_queryset_filters_inactive(self, _cash_account):
        form = CashForm()
        assert _cash_account in form.fields["cashAccount"].queryset

    def test_document_number_and_notes_are_trimmed(
        self, _valid_cash_form_data
    ):
        _valid_cash_form_data["documentNumber"] = "  DOC-1  "
        _valid_cash_form_data["notes"] = "  obs  "
        form = CashForm(data=_valid_cash_form_data)
        assert form.is_valid(), form.errors
        assert form.cleaned_data["documentNumber"] == "DOC-1"
        assert form.cleaned_data["notes"] == "obs"
