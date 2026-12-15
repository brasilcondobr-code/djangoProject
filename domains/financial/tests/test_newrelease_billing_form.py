from datetime import timedelta
from decimal import Decimal

import pytest
from django import forms as django_forms
from django.utils import timezone

from domains.financial.forms import NewReleaseBillingForm
from domains.financial.models import NewRelease
from domains.parameters.models import FinancialTransaction


@pytest.mark.django_db
class TestNewReleaseBillingForm:

    def test_initial_values_come_from_selected_releases(
        self, _current_release, _financial_transaction
    ):
        form = NewReleaseBillingForm(releases=[_current_release])

        assert form.initial.get("title") in (None, "")
        assert form["title"].value() in (None, "")
        assert form.fields["title"].required is True
        assert form.initial["dueDate"] == _current_release.launchDate
        assert (
            form.initial["discountDeadline"]
            == _current_release.launchDate
        )
        assert (
            form.initial["financialOperations"]
            == _financial_transaction.pk
        )
        assert (
            form.initial["chartOfAccounts"]
            == _current_release.chartOfAccounts_id
        )
        assert form.original_total == Decimal("150.00")
        assert 'value="150,00"' in str(form["originalValue"])
        assert form["discountAmount"].value() in (None, "")
        assert 'placeholder="0,00"' in str(form["discountAmount"])
        assert 'value="150,00"' in str(form["totalAmount"])

    def test_title_is_not_derived_from_release_titles(
        self,
        _unit,
        _resident,
        _chart_account,
        _fund,
        _user,
    ):
        first = NewRelease.objects.create(
            condominium=_unit,
            paymaster=_resident,
            title="Taxa 1",
            scope=timezone.localdate().replace(day=1),
            launchDate=timezone.localdate(),
            chartOfAccounts=_chart_account,
            fund=_fund,
            launchType=NewRelease.LaunchType.DEBITO,
            value=Decimal("100.00"),
            created_by=_user,
            updated_by=_user,
        )
        second = NewRelease.objects.create(
            condominium=_unit,
            paymaster=_resident,
            title="Taxa 2",
            scope=timezone.localdate().replace(day=1),
            launchDate=timezone.localdate(),
            chartOfAccounts=_chart_account,
            fund=_fund,
            launchType=NewRelease.LaunchType.DEBITO,
            value=Decimal("50.00"),
            created_by=_user,
            updated_by=_user,
        )

        form = NewReleaseBillingForm(releases=[first, second])

        assert form.initial.get("title") in (None, "")
        assert form["title"].value() in (None, "")
        assert form.original_total == Decimal("150.00")

    def test_valid_form_parses_fields_and_preview_is_server_calculated(
        self,
        _current_release,
        _financial_transaction,
        _chart_account,
        _cash_account,
    ):
        due_date = timezone.localdate() + timedelta(days=5)
        form = NewReleaseBillingForm(
            data={
                "title": "  Taxa especial  ",
                "discountPercent": "10,50",
                "penaltyPercent": "2",
                "feesPercent": "1.25",
                "chargesPercent": "0,50",
                "dueDate": due_date.isoformat(),
                "discountDeadline": due_date.isoformat(),
                "financialOperations": _financial_transaction.pk,
                "chartOfAccounts": _chart_account.pk,
                "cashAccount": _cash_account.pk,
                "discountAmount": "20,00",
                "totalAmount": "1,00",
            },
            releases=[_current_release],
        )

        assert form.is_valid(), form.errors
        cleaned = form.cleaned_data
        assert cleaned["title"] == "Taxa especial"
        assert cleaned["discountPercent"] == Decimal("10.50")
        assert cleaned["penaltyPercent"] == Decimal("2.00")
        assert cleaned["feesPercent"] == Decimal("1.25")
        assert cleaned["chargesPercent"] == Decimal("0.50")
        assert cleaned["dueDate"] == due_date
        assert cleaned["discountDeadline"] == due_date
        assert cleaned["financialOperations"] == _financial_transaction
        assert cleaned["chartOfAccounts"] == _chart_account
        assert cleaned["cashAccount"] == _cash_account
        assert cleaned["discountAmount"] == Decimal("20.00")
        # Campo derivado desabilitado ignora valor manipulado.
        assert cleaned["totalAmount"] == "130,75"

    def test_discount_amount_is_optional_and_accepts_zero(
        self, _current_release
    ):
        without_discount = NewReleaseBillingForm(
            data={"title": "Cobrança"},
            releases=[_current_release],
        )

        assert without_discount.is_valid(), without_discount.errors
        assert without_discount.cleaned_data["discountAmount"] is None

        with_zero = NewReleaseBillingForm(
            data={"title": "Cobrança", "discountAmount": "0,00"},
            releases=[_current_release],
        )

        assert with_zero.is_valid(), with_zero.errors
        assert with_zero.cleaned_data["discountAmount"] == Decimal("0.00")

    def test_empty_percents_are_valid_and_none(
        self, _current_release
    ):
        form = NewReleaseBillingForm(
            data={"title": "Cobrança"}, releases=[_current_release]
        )

        assert form.is_valid(), form.errors
        assert form.cleaned_data["discountPercent"] is None
        assert form.cleaned_data["penaltyPercent"] is None
        assert form.cleaned_data["feesPercent"] is None
        assert form.cleaned_data["chargesPercent"] is None
        assert form.cleaned_data["dueDate"] is None
        assert form.cleaned_data["discountDeadline"] is None

    def test_title_is_required(self, _current_release):
        form = NewReleaseBillingForm(data={}, releases=[_current_release])

        assert not form.is_valid()
        assert form.errors["title"] == [
            "Informe o título da cobrança."
        ]

    @pytest.mark.parametrize(
        "raw_percent",
        ["150,00", "-1", "abc", "10,123", "100,01"],
    )
    def test_invalid_percent_is_rejected(
        self, _current_release, raw_percent
    ):
        form = NewReleaseBillingForm(
            data={"title": "Cobrança", "discountPercent": raw_percent},
            releases=[_current_release],
        )

        assert not form.is_valid()
        assert "discountPercent" in form.errors

    @pytest.mark.parametrize(
        "raw_amount",
        ["-1", "abc", "10,123", "150,01", "1000000000000,00"],
    )
    def test_invalid_discount_amount_is_rejected(
        self, _current_release, raw_amount
    ):
        form = NewReleaseBillingForm(
            data={"title": "Cobrança", "discountAmount": raw_amount},
            releases=[_current_release],
        )

        assert not form.is_valid()
        assert "discountAmount" in form.errors

    def test_invalid_date_is_rejected(self, _current_release):
        form = NewReleaseBillingForm(
            data={"title": "Cobrança", "dueDate": "2026-02-30"},
            releases=[_current_release],
        )

        assert not form.is_valid()
        assert "dueDate" in form.errors

    def test_title_max_length_is_rejected(self, _current_release):
        form = NewReleaseBillingForm(
            data={"title": "x" * 256},
            releases=[_current_release],
        )

        assert not form.is_valid()
        assert "title" in form.errors

    def test_related_querysets_only_offer_active_options(
        self, _financial_transaction, _cash_account
    ):
        inactive_operation = FinancialTransaction.objects.create(
            description="Operação inativa",
            is_active=False,
        )
        _cash_account.is_active = False
        _cash_account.save(update_fields=["is_active"])

        form = NewReleaseBillingForm()

        assert (
            _financial_transaction
            in form.fields["financialOperations"].queryset
        )
        assert (
            inactive_operation
            not in form.fields["financialOperations"].queryset
        )
        assert _cash_account not in form.fields["cashAccount"].queryset

    def test_widgets_and_preview_fields(self):
        form = NewReleaseBillingForm()

        for field_name in NewReleaseBillingForm.PREVIEW_FIELDS:
            assert form.fields[field_name].disabled is True
        assert "discountAmount" not in NewReleaseBillingForm.PREVIEW_FIELDS
        assert form.fields["discountAmount"].disabled is False
        assert form.fields["discountAmount"].required is False
        assert form.fields["originalValue"].disabled is True
        assert form.fields["dueDate"].widget.input_type == "date"
        assert (
            form.fields["discountDeadline"].widget.input_type == "date"
        )
        assert isinstance(
            form.fields["financialOperations"].widget,
            django_forms.Select,
        )
        assert isinstance(
            form.fields["chartOfAccounts"].widget,
            django_forms.Select,
        )
        assert isinstance(
            form.fields["cashAccount"].widget,
            django_forms.Select,
        )
        assert form.fields["title"].required is True
        assert form.fields["title"].max_length == 255
