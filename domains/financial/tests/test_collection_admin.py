from datetime import date
from decimal import Decimal

import pytest
from django.contrib import admin
from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from domains.administrative.models import ChartOfAccount
from domains.financial.admin import CollectionAdmin
from domains.financial.forms import CollectionForm
from domains.financial.models import Collection
from domains.parameters.models import FinancialTransaction


@pytest.mark.django_db
class TestCollectionAdminConfiguration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.model_admin = CollectionAdmin(Collection, self.site)
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        return request

    def test_registered_in_default_admin_site(self):
        assert admin.site._registry[Collection] is not None

    def test_form_and_inlines(self):
        assert self.model_admin.form is CollectionForm
        assert self.model_admin.inlines == ()

    def test_list_display(self):
        assert self.model_admin.list_display == (
            "id",
            "condominium",
            "billingDate",
            "title",
            "scope_display",
            "dueDate",
            "total_display",
            "balance_display",
            "status_display",
            "is_active",
        )

    def test_fieldsets_have_three_sections(self):
        names = [fieldset[0] for fieldset in self.model_admin.fieldsets]

        assert names == ["Principal", "Composição", "Auditoria"]

    def test_principal_fieldset_places_title_after_billing_date(self):
        fields = self.model_admin.fieldsets[0][1]["fields"]

        assert fields.index("title") == fields.index("billingDate") + 1

    def test_principal_fieldset_places_discount_deadline_after_percent(
        self,
    ):
        fields = self.model_admin.fieldsets[0][1]["fields"]

        assert (
            fields.index("discountDeadline")
            == fields.index("discountPercent") + 1
        )

    def test_principal_fieldset_places_financial_fields_after_due_date(
        self,
    ):
        fields = self.model_admin.fieldsets[0][1]["fields"]
        due_date_index = fields.index("dueDate")

        assert tuple(fields[due_date_index + 1 : due_date_index + 4]) == (
            "financialOperations",
            "chartOfAccounts",
            "cashAccount",
        )

    def test_autocomplete_fields_include_searchable_relations(self):
        assert self.model_admin.autocomplete_fields == (
            "condominium",
            "financialOperations",
            "chartOfAccounts",
            "cashAccount",
        )

    def test_search_fields_include_cash_account_lookups(self):
        assert "cashAccount__cash_account" in self.model_admin.search_fields
        assert "cashAccount__condominium__name" in (
            self.model_admin.search_fields
        )
        assert "cashAccount" not in self.model_admin.search_fields

    def test_jazzmin_section_order(self):
        assert self.model_admin.jazzmin_section_order == (
            "Principal",
            "Composição",
            "Auditoria",
        )

    def test_readonly_fields(self):
        readonly = self.model_admin.readonly_fields

        for field in (
            "billingDate",
            "totalAmount",
            "balance",
            "status_display",
            "errorStatus",
            "composition_table",
            "created_by",
            "updated_by",
        ):
            assert field in readonly

    def test_actions(self):
        assert self.model_admin.actions == (
            "atualizar_cobranca",
            "excluir_cobrancas",
        )

    def test_delete_selected_is_removed(self, _user):
        actions = self.model_admin.get_actions(self._request(_user))

        assert "delete_selected" not in actions
        assert "atualizar_cobranca" in actions

    def test_display_methods(self, _collection):
        assert self.model_admin.scope_display(_collection) == "Janeiro/2026"
        assert self.model_admin.total_display(_collection) == "905,00"
        assert self.model_admin.balance_display(_collection) == "905,00"
        assert self.model_admin.status_display(_collection) == "A vencer"
        assert self.model_admin.status_display() == "A vencer"

    def test_display_methods_without_values(self):
        collection = Collection()

        assert self.model_admin.scope_display(collection) == "-"
        assert self.model_admin.total_display(collection) == "-"
        assert self.model_admin.composition_table() == "-"

    def test_composition_table_lists_linked_releases(
        self, _collection, _billing_release
    ):
        _billing_release.collection = _collection
        _billing_release.save(update_fields=["collection"])

        html = self.model_admin.composition_table(_collection)

        assert f"<td>{_billing_release.pk}</td>" in html
        assert "Lançamento Cobrado" in html


@pytest.mark.django_db
class TestCollectionAdminPermissions:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.model_admin = CollectionAdmin(Collection, self.site)
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        return request

    def test_to_be_won_can_be_changed_and_deleted(
        self, _user, _collection
    ):
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _collection
        ) is True
        assert self.model_admin.has_delete_permission(
            request, _collection
        ) is True

    def test_expired_cannot_be_changed_or_deleted(
        self, _user, _expired_collection
    ):
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _expired_collection
        ) is False
        assert self.model_admin.has_delete_permission(
            request, _expired_collection
        ) is False

    def test_inactive_cannot_be_changed_but_can_be_deleted(
        self, _user, _collection
    ):
        _collection.is_active = False
        _collection.save(update_fields=["is_active"])
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _collection
        ) is False
        assert self.model_admin.has_delete_permission(
            request, _collection
        ) is True

    def test_linked_collection_cannot_be_deleted(
        self, _user, _collection, _billing_release
    ):
        _billing_release.collection = _collection
        _billing_release.save(update_fields=["collection"])
        request = self._request(_user)

        assert self.model_admin.has_delete_permission(
            request, _collection
        ) is False

    def test_staff_without_permission_cannot_change(
        self, _staff_user, _collection
    ):
        request = self._request(_staff_user)

        assert self.model_admin.has_change_permission(
            request, _collection
        ) is False

    def test_collection_linked_to_receivable_cannot_be_deleted(
        self, _user, _collection, _accounts_receivable
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])
        request = self._request(_user)

        assert self.model_admin.has_delete_permission(
            request, _collection
        ) is False


@pytest.mark.django_db
class TestCollectionAdminIntegration:

    @pytest.fixture(autouse=True)
    def _relations(self, _chart_account, _financial_transaction):
        pass

    def _payload(self, unit, **overrides):
        payload = {
            "condominium": unit.pk,
            "title": "Taxa condominial",
            "scope": "05-2026",
            "originalValue": "1.000,00",
            "discountPercent": "10,00",
            "penaltyPercent": "2,00",
            "feesPercent": "1,00",
            "chargesPercent": "0,50",
            "discountDeadline": "2026-05-10",
            "dueDate": "2099-05-10",
            "financialOperations": (
                FinancialTransaction.objects.order_by("id").first().pk
            ),
            "chartOfAccounts": (
                ChartOfAccount.objects.order_by("id").first().pk
            ),
            "cashAccount": "",
            "is_active": "on",
            "_save": "Salvar",
        }
        payload.update(overrides)
        return payload

    def test_changelist_renders(self, _client, _user, _collection):
        _client.force_login(_user)

        response = _client.get(
            reverse("admin:financial_collection_changelist")
        )

        assert response.status_code == 200
        assert "Cobranças" in response.content.decode()

    def test_add_page_renders(self, _client, _user):
        _client.force_login(_user)

        response = _client.get(reverse("admin:financial_collection_add"))

        assert response.status_code == 200
        content = response.content.decode()
        assert "collection_admin.js" in content
        assert "Composição" in content
        assert "Créditos" not in content
        assert 'name="title"' in content
        assert 'maxlength="255"' in content
        assert 'name="financialOperations"' in content
        assert 'name="chartOfAccounts"' in content
        assert 'name="cashAccount"' in content
        assert '<select name="cashAccount"' in content
        assert '<datalist id="cashAccountOptions">' not in content
        assert "999.999" not in content
        expected_date = date_format(timezone.localdate(), "DATE_FORMAT")
        assert expected_date in content

    def test_tab_order_places_auditoria_last(self, _client, _user):
        _client.force_login(_user)

        response = _client.get(reverse("admin:financial_collection_add"))

        assert response.status_code == 200
        content = response.content.decode()
        nav = content.split('id="jazzy-tabs"', 1)[1].split("</ul>", 1)[0]
        assert nav.index("Principal") < nav.index("Composição")
        assert nav.index("Composição") < nav.index("Auditoria")

    def test_add_sets_server_fields(
        self, _client, _user, _unit, _cash_account
    ):
        _client.force_login(_user)
        transaction = FinancialTransaction.objects.order_by("id").first()
        chart_account = ChartOfAccount.objects.order_by("id").first()

        response = _client.post(
            reverse("admin:financial_collection_add"),
            self._payload(
                _unit,
                financialOperations=transaction.pk,
                chartOfAccounts=chart_account.pk,
                cashAccount=_cash_account.pk,
            ),
        )

        assert response.status_code == 302, response.content
        collection = Collection.objects.get(scope=date(2026, 5, 1))
        assert collection.billingDate is not None
        assert collection.title == "Taxa condominial"
        assert collection.financialOperations == transaction
        assert collection.chartOfAccounts == chart_account
        assert collection.cashAccount == _cash_account
        assert collection.status == Collection.Status.TO_BE_WON
        assert collection.totalAmount == Decimal("905.00")
        assert collection.balance == Decimal("905.00")
        assert collection.created_by == _user

    def test_add_requires_title(self, _client, _user, _unit):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_collection_add"),
            self._payload(_unit, title=""),
        )

        assert response.status_code == 200
        assert "title" in response.context["adminform"].form.errors
        assert not Collection.objects.filter(
            scope=date(2026, 5, 1)
        ).exists()

    def test_add_requires_financial_relations(self, _client, _user, _unit):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_collection_add"),
            self._payload(
                _unit,
                financialOperations="",
                chartOfAccounts="",
            ),
        )

        assert response.status_code == 200
        errors = response.context["adminform"].form.errors
        assert "financialOperations" in errors
        assert "chartOfAccounts" in errors
        assert not Collection.objects.filter(
            scope=date(2026, 5, 1)
        ).exists()

    def test_change_page_renders(self, _client, _user, _collection):
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_collection_change",
                args=[_collection.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert 'name="originalValue"' in content
        assert "composition_table" in content or "Composição" in content

    def test_change_page_has_no_credit_inline(
        self, _client, _user, _collection
    ):
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_collection_change",
                args=[_collection.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "credits-TOTAL_FORMS" not in content
        assert "Créditos" not in content

    def test_change_page_blocks_expired(
        self, _client, _user, _expired_collection
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse(
                "admin:financial_collection_change",
                args=[_expired_collection.pk],
            ),
            self._payload(
                _expired_collection.condominium,
                scope="02-2026",
                discountDeadline="2026-02-10",
                dueDate="2020-02-10",
            ),
        )

        assert response.status_code == 403
        _expired_collection.refresh_from_db()
        assert _expired_collection.status == Collection.Status.EXPIRED

    def test_change_recalculates_values(self, _client, _user, _collection):
        _client.force_login(_user)

        response = _client.post(
            reverse(
                "admin:financial_collection_change",
                args=[_collection.pk],
            ),
            self._payload(
                _collection.condominium,
                scope="01-2026",
                discountDeadline="2026-01-10",
                dueDate="2099-01-10",
                originalValue="200,00",
                discountPercent="0,00",
                penaltyPercent="",
                feesPercent="",
                chargesPercent="",
            ),
        )

        assert response.status_code == 302, response.content
        _collection.refresh_from_db()
        assert _collection.totalAmount == Decimal("200.00")
        assert _collection.balance == Decimal("200.00")
        assert _collection.updated_by == _user

    def test_delete_to_be_won(self, _client, _user, _collection):
        _client.force_login(_user)
        pk = _collection.pk

        response = _client.post(
            reverse("admin:financial_collection_delete", args=[pk]),
            {"post": "yes"},
        )

        assert response.status_code == 302
        assert not Collection.objects.filter(pk=pk).exists()

    def test_action_update_collections(
        self, _client, _user, _collection
    ):
        _collection.dueDate = date(2020, 1, 10)
        _collection.save(update_fields=["dueDate"])
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_collection_changelist"),
            {
                "action": "atualizar_cobranca",
                "_selected_action": [str(_collection.pk)],
                "select_across": "0",
                "index": "0",
            },
            follow=True,
        )

        assert response.status_code == 200
        _collection.refresh_from_db()
        assert _collection.status == Collection.Status.EXPIRED
        messages = [
            str(message) for message in response.context["messages"]
        ]
        assert any("atualizada" in message for message in messages)

    def test_action_delete_collections(
        self, _client, _user, _collection
    ):
        _client.force_login(_user)
        pk = _collection.pk

        response = _client.post(
            reverse("admin:financial_collection_changelist"),
            {
                "action": "excluir_cobrancas",
                "_selected_action": [str(pk)],
                "select_across": "0",
                "index": "0",
            },
            follow=True,
        )

        assert response.status_code == 200
        assert not Collection.objects.filter(pk=pk).exists()
