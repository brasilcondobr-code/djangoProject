import re

import pytest
from django.contrib import admin
from django.contrib.admin.sites import AdminSite
from django.contrib.auth.models import User
from django.http import HttpRequest
from django.urls import reverse

from domains.administrative.admin import CashAccountAdmin
from domains.administrative.forms import CashAccountForm
from domains.administrative.models import BankAccount, CashAccount


@pytest.mark.django_db
class TestCashAccountAdmin:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.admin = CashAccountAdmin(CashAccount, self.site)

    def _request(self, user):
        request = HttpRequest()
        request.user = user
        return request

    def test_admin_registered(self):
        assert admin.site.is_registered(CashAccount)

    def test_admin_form(self):
        assert self.admin.form == CashAccountForm

    def test_admin_list_display(self):
        assert self.admin.list_display == (
            'cash_account',
            'condominium',
            'bank_account',
            'chart_of_account',
            'is_active',
            'created_at',
        )

    def test_admin_list_filter(self):
        assert self.admin.list_filter == (
            'condominium',
            'bank_account',
            'chart_of_account',
            'is_active',
        )

    def test_admin_search_fields(self):
        assert self.admin.search_fields == (
            'cash_account',
            'condominium__name',
            'bank_account__account_name',
            'bank_account__account_number',
            'chart_of_account__account_code',
            'chart_of_account__account_name',
        )

    def test_admin_readonly_fields(self):
        assert self.admin.readonly_fields == (
            'cash_account_input',
            'created_by',
            'updated_by',
            'created_at',
            'updated_at',
        )

    def test_admin_list_select_related(self):
        assert self.admin.list_select_related == (
            'condominium',
            'bank_account',
            'bank_account__bank',
            'chart_of_account',
        )

    def test_admin_ordering(self):
        assert self.admin.ordering == ('condominium', 'cash_account')

    def test_admin_fieldsets(self):
        fieldset_names = [name for name, _ in self.admin.fieldsets]
        assert fieldset_names == ['Principal', 'Auditoria']

    def test_admin_media_includes_javascript(self):
        assert any(
            'js/cashaccount_admin' in entry
            for entry in self.admin.Media.js
        )

    def test_get_readonly_fields_on_add(self, admin_user):
        request = self._request(admin_user)
        readonly_fields = self.admin.get_readonly_fields(request, None)

        assert 'cash_account_input' in readonly_fields
        assert 'condominium' not in readonly_fields

    def test_get_readonly_fields_on_change(
        self, admin_user, _condo, _bank_account, _chart_account,
    ):
        account = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )
        request = self._request(admin_user)
        readonly_fields = self.admin.get_readonly_fields(request, account)

        assert 'cash_account_input' in readonly_fields
        assert 'condominium' in readonly_fields

    def test_save_model_sets_audit_fields_on_create(
        self, admin_user, _condo, _bank_account, _chart_account,
    ):
        request = self._request(admin_user)
        account = CashAccount(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
            is_active=True,
        )

        self.admin.save_model(request, account, form=None, change=False)

        assert account.pk is not None
        assert account.cash_account == '001.001'
        assert account.created_by == admin_user
        assert account.updated_by == admin_user

    def test_save_model_keeps_creator_and_updates_editor(
        self, _condo, _bank_account, _chart_account,
    ):
        creator = User.objects.create_user(
            username='creator', password='teste123',
        )
        editor = User.objects.create_user(
            username='editor', password='teste123',
        )
        account = CashAccount(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
            is_active=True,
        )
        self.admin.save_model(
            self._request(creator), account, form=None, change=False,
        )

        self.admin.save_model(
            self._request(editor), account, form=None, change=True,
        )

        account.refresh_from_db()
        assert account.cash_account == '001.001'
        assert account.created_by == creator
        assert account.updated_by == editor

    def test_admin_delete(
        self, admin_user, _condo, _bank_account, _chart_account,
    ):
        account = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )
        pk = account.pk
        request = self._request(admin_user)

        self.admin.delete_model(request, account)

        assert CashAccount.objects.filter(pk=pk).count() == 0

    def test_admin_add_view_creates_account_with_generated_code(
        self, client, admin_user, _condo, _bank_account, _chart_account,
    ):
        client.force_login(admin_user)
        url = reverse('admin:administrative_cashaccount_add')

        response = client.post(url, {
            'condominium': _condo.pk,
            'bank_account': _bank_account.pk,
            'chart_of_account': _chart_account.pk,
            'is_active': True,
            '_save': 'Salvar',
        })

        assert response.status_code == 302
        account = CashAccount.objects.get()
        assert account.cash_account == '001.001'
        assert account.created_by == admin_user
        assert account.updated_by == admin_user

    def test_admin_add_form_renders_ajax_urls_on_condominium_select(
        self, client, admin_user, _condo,
    ):
        client.force_login(admin_user)

        response = client.get(
            reverse('admin:administrative_cashaccount_add'),
        )

        html = response.content.decode()
        select_tag = re.search(
            r'<select[^>]*id="id_condominium"[^>]*>',
            html,
        )
        assert select_tag is not None
        assert (
            'data-bank-accounts-url="%s"'
            % reverse('filter_bank_accounts_by_condominium')
        ) in select_tag.group(0)
        assert (
            'data-chart-accounts-url="%s"'
            % reverse('filter_chart_accounts_by_condominium')
        ) in select_tag.group(0)

    def test_admin_add_form_loads_filter_script(self, client, admin_user):
        """O formulário deve carregar o JS do filtro e as URLs de AJAX."""

        client.force_login(admin_user)

        response = client.get(
            reverse('admin:administrative_cashaccount_add'),
        )

        html = response.content.decode()
        assert 'cashaccount_admin_v3.js' in html
        assert 'bank-accounts-by-condominium' in html
        assert 'chart-accounts-by-condominium' in html

    def test_admin_add_form_renders_cash_account_input(
        self, client, admin_user,
    ):
        client.force_login(admin_user)

        response = client.get(
            reverse('admin:administrative_cashaccount_add'),
        )

        html = response.content.decode()
        assert 'placeholder="Gerado automaticamente pelo sistema"' in html
        assert 'readonly' in html

    def test_admin_change_view_keeps_code_and_condominium(
        self, client, admin_user, _condo, _bank_account, _chart_account,
        _bank, _acc_type,
    ):
        account = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
            created_by=admin_user,
        )
        second_bank_account = BankAccount.objects.create(
            bank=_bank,
            condominium=_condo,
            account_type=_acc_type,
            initial_balance_date='2024-01-01',
            account_name='Conta Secundária',
            agency='5678',
            account_number='54321',
            account_digit='2',
            is_active=True,
        )
        client.force_login(admin_user)
        url = reverse(
            'admin:administrative_cashaccount_change',
            args=[account.pk],
        )

        response = client.post(url, {
            'bank_account': second_bank_account.pk,
            'chart_of_account': _chart_account.pk,
            'is_active': True,
            '_save': 'Salvar',
        })

        assert response.status_code == 302
        account.refresh_from_db()
        assert account.cash_account == '001.001'
        assert account.condominium_id == _condo.pk
        assert account.bank_account_id == second_bank_account.pk
        assert account.created_by == admin_user
        assert account.updated_by == admin_user

    def test_change_model_does_not_allow_code_editing(
        self, admin_user, _condo, _bank_account, _chart_account,
    ):
        account = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )
        original_code = account.cash_account

        request = self._request(admin_user)
        readonly_fields = self.admin.get_readonly_fields(request, account)

        assert 'cash_account_input' in readonly_fields
        account.refresh_from_db()
        assert account.cash_account == original_code
