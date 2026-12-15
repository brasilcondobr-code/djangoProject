from datetime import date, timedelta
from decimal import Decimal

import pytest
from django import forms
from django.utils import timezone

from domains.administrative.models import ChartOfAccount
from domains.financial.forms import CollectionForm
from domains.financial.models import Collection
from domains.parameters.models import FinancialTransaction


def _form_data(unit, **overrides):
    data = {
        "condominium": unit.pk,
        "title": "Taxa condominial",
        "scope": "01-2026",
        "originalValue": "1.000,00",
        "discountPercent": "10,00",
        "penaltyPercent": "2,00",
        "feesPercent": "1,00",
        "chargesPercent": "0,50",
        "discountDeadline": "2026-01-10",
        "dueDate": "2099-01-10",
        "financialOperations": (
            FinancialTransaction.objects.order_by("id").first().pk
        ),
        "chartOfAccounts": (
            ChartOfAccount.objects.order_by("id").first().pk
        ),
        "cashAccount": "",
        "is_active": "on",
    }
    data.update(overrides)
    return data


@pytest.mark.django_db
class TestCollectionForm:

    @pytest.fixture(autouse=True)
    def _relations(self, _chart_account, _financial_transaction):
        pass

    def test_valid_form_normalizes_scope_and_values(self, _unit):
        form = CollectionForm(data=_form_data(_unit))

        assert form.is_valid(), form.errors
        cleaned = form.cleaned_data
        assert cleaned["title"] == "Taxa condominial"
        assert cleaned["scope"] == date(2026, 1, 1)
        assert str(cleaned["originalValue"]) == "1000.00"
        assert str(cleaned["discountPercent"]) == "10.00"
        assert str(cleaned["penaltyPercent"]) == "2.00"
        assert str(cleaned["feesPercent"]) == "1.00"
        assert str(cleaned["chargesPercent"]) == "0.50"
        assert cleaned["financialOperations"].pk == (
            FinancialTransaction.objects.order_by("id").first().pk
        )
        assert cleaned["chartOfAccounts"].pk == (
            ChartOfAccount.objects.order_by("id").first().pk
        )
        assert cleaned["cashAccount"] is None

    def test_new_form_defaults_scope_to_current_month(self):
        form = CollectionForm()
        expected = timezone.localdate().strftime("%m-%Y")

        assert form.initial["scope"] == expected

    def test_new_form_presents_current_billing_date(self):
        form = CollectionForm()

        assert form.instance.billingDate == timezone.localdate()

    def test_title_is_required(self, _unit):
        form = CollectionForm(data=_form_data(_unit, title=""))

        assert not form.is_valid()
        assert "title" in form.errors

    def test_title_max_length_is_255(self):
        form = CollectionForm()

        assert form.fields["title"].max_length == 255
        assert 'maxlength="255"' in str(form["title"])

    def test_title_rejects_more_than_255_characters(self, _unit):
        form = CollectionForm(data=_form_data(_unit, title="x" * 256))

        assert not form.is_valid()
        assert "title" in form.errors

    def test_discount_percent_is_limited_to_six_characters(self):
        form = CollectionForm()

        assert form.fields["discountPercent"].max_length == 6
        assert 'maxlength="6"' in str(form["discountPercent"])

    def test_discount_percent_rejects_more_than_six_characters(self, _unit):
        form = CollectionForm(
            data=_form_data(_unit, discountPercent="100,000")
        )

        assert not form.is_valid()
        assert "discountPercent" in form.errors

    def test_clean_refreshes_total_and_balance(self, _unit):
        form = CollectionForm(data=_form_data(_unit))

        assert form.is_valid(), form.errors
        assert form.instance.fineAmount == Decimal("0.00")
        assert form.instance.interestAmount == Decimal("0.00")
        assert form.instance.totalAmount == Decimal("905.00")
        assert form.instance.balance == Decimal("905.00")

    def test_clean_applies_fine_and_interest_when_overdue(self, _unit):
        form = CollectionForm(
            data=_form_data(
                _unit,
                dueDate=timezone.localdate() - timedelta(days=60),
            )
        )

        assert form.is_valid(), form.errors
        assert form.instance.fineAmount == Decimal("20.00")
        assert form.instance.interestAmount == Decimal("20.00")
        assert form.instance.totalAmount == Decimal("945.00")
        assert form.instance.balance == Decimal("945.00")

    @pytest.mark.parametrize("raw_scope", ["2026-01", "1-2026", "13-2026"])
    def test_invalid_scope_formats(self, _unit, raw_scope):
        form = CollectionForm(data=_form_data(_unit, scope=raw_scope))

        assert not form.is_valid()
        assert "scope" in form.errors

    def test_required_dates(self, _unit):
        form = CollectionForm(
            data=_form_data(_unit, discountDeadline="", dueDate="")
        )

        assert not form.is_valid()
        assert "discountDeadline" in form.errors
        assert "dueDate" in form.errors

    def test_percent_above_one_hundred_is_rejected(self, _unit):
        form = CollectionForm(
            data=_form_data(_unit, discountPercent="100,01")
        )

        assert not form.is_valid()
        assert "discountPercent" in form.errors

    def test_negative_original_value_is_rejected(self, _unit):
        form = CollectionForm(data=_form_data(_unit, originalValue="-1,00"))

        assert not form.is_valid()
        assert "originalValue" in form.errors

    def test_original_value_is_optional(self, _unit):
        form = CollectionForm(data=_form_data(_unit, originalValue=""))

        assert form.is_valid(), form.errors
        assert form.cleaned_data["originalValue"] is None

    def test_duplicate_combination_is_rejected_on_add(self, _unit, _user):
        Collection.objects.create(
            condominium=_unit,
            title="Taxa condominial",
            billingDate=timezone.localdate(),
            scope=date(2026, 1, 1),
            discountDeadline=date(2026, 1, 10),
            dueDate=date(2099, 1, 10),
            financialOperations=(
                FinancialTransaction.objects.order_by("id").first()
            ),
            chartOfAccounts=(
                ChartOfAccount.objects.order_by("id").first()
            ),
            cashAccount=None,
            created_by=_user,
            updated_by=_user,
        )

        form = CollectionForm(data=_form_data(_unit))

        assert not form.is_valid()
        assert "Já existe uma cobrança" in str(form.non_field_errors())

    def test_discount_deadline_is_placed_after_discount_percent(self):
        fields = list(CollectionForm().fields)

        assert (
            fields.index("discountDeadline")
            == fields.index("discountPercent") + 1
        )

    def test_fields_after_due_date(self):
        fields = list(CollectionForm().fields)

        due_date_index = fields.index("dueDate")
        assert fields.index("financialOperations") == due_date_index + 1
        assert fields.index("chartOfAccounts") == due_date_index + 2
        assert fields.index("cashAccount") == due_date_index + 3

    def test_required_financial_relations(self, _unit):
        form = CollectionForm(
            data=_form_data(
                _unit,
                financialOperations="",
                chartOfAccounts="",
            )
        )

        assert not form.is_valid()
        assert "financialOperations" in form.errors
        assert "chartOfAccounts" in form.errors

    def test_chart_account_must_belong_to_unit_condominium(
        self, _unit, _chart_account_other
    ):
        form = CollectionForm(
            data=_form_data(
                _unit,
                chartOfAccounts=_chart_account_other.pk,
            )
        )

        assert not form.is_valid()
        assert "chartOfAccounts" in form.errors

    def test_cash_account_is_optional(self, _unit):
        form = CollectionForm(data=_form_data(_unit, cashAccount=""))

        assert form.is_valid(), form.errors
        assert form.cleaned_data["cashAccount"] is None

    def test_cash_account_widget_is_select_and_optional(self):
        form = CollectionForm()
        field = form.fields["cashAccount"]

        assert field.required is False
        assert isinstance(field.widget, forms.Select)
        assert not isinstance(field.widget, forms.TextInput)
        html = str(form["cashAccount"])
        assert "<select" in html
        assert "999.999" not in field.help_text

    def test_cash_account_accepts_registered_account(
        self, _unit, _cash_account
    ):
        form = CollectionForm(
            data=_form_data(_unit, cashAccount=_cash_account.pk)
        )

        assert form.is_valid(), form.errors
        assert form.cleaned_data["cashAccount"] == _cash_account

    def test_cash_account_rejects_invalid_content(self, _unit):
        form = CollectionForm(data=_form_data(_unit, cashAccount="abc"))

        assert not form.is_valid()
        assert "cashAccount" in form.errors

    def test_cash_account_must_belong_to_condominium(
        self, _unit_other_condo, _chart_account_other, _cash_account
    ):
        form = CollectionForm(
            data=_form_data(
                _unit_other_condo,
                chartOfAccounts=_chart_account_other.pk,
                cashAccount=_cash_account.pk,
            )
        )

        assert not form.is_valid()
        assert "cashAccount" in form.errors

    def test_inactive_cash_account_is_rejected(self, _unit, _cash_account):
        _cash_account.is_active = False
        _cash_account.save(update_fields=["is_active"])
        form = CollectionForm(
            data=_form_data(_unit, cashAccount=_cash_account.pk)
        )

        assert not form.is_valid()
        assert "cashAccount" in form.errors

    def test_cash_account_lists_registered_accounts(
        self, _unit, _cash_account
    ):
        form = CollectionForm()
        options = list(form.fields["cashAccount"].queryset)

        assert _cash_account in options
        html = str(form["cashAccount"])
        assert f'value="{_cash_account.pk}"' in html
        assert "cashAccountOptions" not in html

    def test_initial_values_are_formatted(self, _collection):
        form = CollectionForm(instance=_collection)

        assert form.initial["scope"] == "01-2026"
        assert form.initial["originalValue"] == "1.000,00"
        assert form.initial["discountPercent"] == "10,00"
