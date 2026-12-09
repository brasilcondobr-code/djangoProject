from datetime import date
from decimal import Decimal

import pytest
from django.contrib import admin
from django.contrib.admin.sites import AdminSite
from django.test import RequestFactory
from django.urls import reverse

from domains.financial.admin import CashAdmin, ScopeMonthFilter
from domains.financial.forms import CashForm
from domains.financial.models import Cash


@pytest.mark.django_db
class TestCashAdminConfiguration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.model_admin = CashAdmin(Cash, self.site)
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        return request

    def test_registered_in_default_admin_site(self):
        assert admin.site._registry[Cash] is not None

    def test_form(self):
        assert self.model_admin.form is CashForm

    def test_list_display(self):
        assert self.model_admin.list_display == (
            "id",
            "cashAccount",
            "release_type_display",
            "transactionDate",
            "scope_display",
            "documentNumber",
            "value_display",
            "is_active",
        )

    def test_list_filter(self):
        assert self.model_admin.list_filter == (
            "releaseType",
            ScopeMonthFilter,
            "is_active",
            "cashAccount__condominium",
        )

    def test_search_fields(self):
        assert "cashAccount__cash_account" in (
            self.model_admin.search_fields
        )
        assert "cashAccount__condominium__name" in (
            self.model_admin.search_fields
        )
        assert "documentNumber" in self.model_admin.search_fields

    def test_autocomplete_fields(self):
        assert self.model_admin.autocomplete_fields == ("cashAccount",)

    def test_readonly_fields(self):
        assert self.model_admin.readonly_fields == (
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        )

    def test_fieldsets_have_principal_and_auditoria_tabs(self):
        names = [fieldset[0] for fieldset in self.model_admin.fieldsets]
        assert names == ["Principal", "Auditoria"]

        principal = self.model_admin.fieldsets[0][1]["fields"]
        auditoria = self.model_admin.fieldsets[1][1]["fields"]
        assert "cashAccount" in principal
        assert "releaseType" in principal
        assert "value" in principal
        assert "is_active" in auditoria
        assert "created_by" in auditoria
        assert "updated_by" in auditoria

    def test_jazzmin_section_order(self):
        assert self.model_admin.jazzmin_section_order == (
            "Principal",
            "Auditoria",
        )

    def test_actions(self):
        assert self.model_admin.actions == ("excluir_lancamentos",)

    def test_delete_selected_is_removed(self, _user):
        actions = self.model_admin.get_actions(self._request(_user))
        assert "delete_selected" not in actions
        assert "excluir_lancamentos" in actions

    def test_change_permission_is_blocked_for_existing(
        self, _user, _cash
    ):
        request = self._request(_user)
        assert self.model_admin.has_change_permission(request, None) is True
        assert (
            self.model_admin.has_change_permission(request, _cash) is False
        )

    def test_readonly_fields_for_existing(self, _user, _cash):
        readonly = self.model_admin.get_readonly_fields(
            self._request(_user),
            _cash,
        )
        assert "cashAccount" in readonly
        assert "value" in readonly

    def test_release_type_display(self, _cash):
        assert self.model_admin.release_type_display(_cash) == "Entrada"

    def test_scope_display(self, _cash):
        assert self.model_admin.scope_display(_cash) == "Janeiro/2026"

    def test_scope_display_without_scope(self):
        assert self.model_admin.scope_display(Cash()) == "-"

    def test_value_display(self, _cash):
        assert self.model_admin.value_display(_cash) == "150,00"

    def test_media_includes_cash_js(self):
        assert "js/cash_admin.js" in str(self.model_admin.media)

    def test_media_includes_cash_css(self):
        assert "css/cash_admin.css" in str(self.model_admin.media)

    def _valid_admin_data(self, cash_account, **overrides):
        data = {
            "cashAccount": cash_account.pk,
            "releaseType": Cash.ReleaseType.INFLOW,
            "transactionDate": "2026-01-10",
            "scope": "01-2026",
            "documentNumber": "DOC-1",
            "value": "150,00",
            "notes": "",
            "is_active": "on",
            "_save": "Salvar",
        }
        data.update(overrides)
        return data

    def test_add_view_creates_with_audit(
        self, _client, _user, _cash_account
    ):
        _client.force_login(_user)
        response = _client.post(
            reverse("admin:financial_cash_add"),
            self._valid_admin_data(_cash_account),
        )
        assert response.status_code == 302

        entry = Cash.objects.get()
        assert entry.value == Decimal("150.00")
        assert entry.scope == date(2026, 1, 1)
        assert entry.created_by_id == _user.pk
        assert entry.updated_by_id == _user.pk

    def test_change_view_is_read_only(self, _client, _user, _cash):
        _client.force_login(_user)
        response = _client.post(
            reverse(
                "admin:financial_cash_change",
                args=[_cash.pk],
            ),
            self._valid_admin_data(
                _cash.cashAccount,
                value="200,00",
            ),
        )
        assert response.status_code == 403

        _cash.refresh_from_db()
        assert _cash.value == Decimal("150.00")

    def test_delete_view_removes_entry(self, _client, _user, _cash):
        _client.force_login(_user)
        cash_id = _cash.pk
        response = _client.post(
            reverse(
                "admin:financial_cash_delete",
                args=[cash_id],
            ),
            {"post": "yes"},
        )
        assert response.status_code == 302
        assert not Cash.objects.filter(pk=cash_id).exists()
