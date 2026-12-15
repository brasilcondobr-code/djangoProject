from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, models, transaction

from domains.administrative.models import CashAccount, ChartOfAccount
from domains.financial.models import Collection, NewRelease
from domains.parameters.models import FinancialTransaction


@pytest.mark.django_db
class TestCollectionModel:

    def test_defaults(self):
        collection = Collection()

        assert collection.status == Collection.Status.TO_BE_WON
        assert collection.is_active is True
        assert collection.balance == Decimal("0.00")
        assert collection.errorStatus == ""

    def test_title_field_configuration(self):
        field = Collection._meta.get_field("title")

        assert field.max_length == 255
        assert field.verbose_name == "Título"
        assert field.blank is False

    def test_financial_operations_field_configuration(self):
        field = Collection._meta.get_field("financialOperations")

        assert field.related_model is FinancialTransaction
        assert field.remote_field.on_delete is models.CASCADE
        assert field.remote_field.related_name == "parameters"
        assert field.blank is False
        assert field.verbose_name == "Operações Financeiras"

    def test_chart_of_accounts_field_configuration(self):
        field = Collection._meta.get_field("chartOfAccounts")

        assert field.related_model is ChartOfAccount
        assert field.remote_field.on_delete is models.CASCADE
        assert field.remote_field.related_name == "administrative"
        assert field.blank is False
        assert field.verbose_name == "Plano de Contas"

    def test_cash_account_field_configuration(self):
        field = Collection._meta.get_field("cashAccount")

        assert isinstance(field, models.ForeignKey)
        assert field.related_model is CashAccount
        assert field.remote_field.on_delete is models.PROTECT
        assert field.remote_field.related_name == "collections"
        assert field.null is True
        assert field.blank is True
        assert field.verbose_name == "Conta de Caixa"

    def test_status_labels(self):
        assert Collection.Status.TO_BE_WON.label == "A vencer"
        assert Collection.Status.EXPIRED.label == "Vencido"
        assert Collection.Status.PAID.label == "Pago"
        assert Collection.Status.PARTIAL.label == "Parcial"

    def test_str(self, _collection):
        text = str(_collection)

        assert f"#{_collection.pk}" in text
        assert "01/2026" in text

    def test_unique_constraint(self, _collection, _unit, _user):
        with pytest.raises(IntegrityError), transaction.atomic():
            Collection.objects.create(
                condominium=_unit,
                title=_collection.title,
                billingDate=_collection.billingDate,
                scope=_collection.scope,
                discountDeadline=date(2026, 1, 10),
                dueDate=_collection.dueDate,
                financialOperations=_collection.financialOperations,
                chartOfAccounts=_collection.chartOfAccounts,
                cashAccount=None,
                created_by=_user,
                updated_by=_user,
            )

    def test_percent_validators_reject_out_of_range(self, _collection):
        _collection.discountPercent = Decimal("101.00")

        with pytest.raises(ValidationError):
            _collection.full_clean()

    def test_new_release_can_be_linked(self, _collection, _billing_release):
        _billing_release.collection = _collection
        _billing_release.save(update_fields=["collection"])

        assert list(_collection.new_releases.all()) == [_billing_release]
        assert _billing_release.collection_id == _collection.pk

    def test_new_release_relation_is_optional(self, _new_release):
        assert _new_release.collection_id is None
        assert NewRelease.objects.filter(collection__isnull=True).exists()
