import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from domains.administrative.models import BankAccount, ChartOfAccount
from domains.condominium.models import Condominium


def _create_second_condominium(_address, _type_condo):
    return Condominium.objects.create(
        code='COND002',
        name='Condomínio Secundário',
        cnpj='22.333.444/0001-72',
        state_registration='111222333',
        municipal_registration='444555666',
        type_condominium=_type_condo,
        address=_address,
    )


def _create_second_bank_account(_bank, _condo, _acc_type):
    return BankAccount.objects.create(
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


def _create_chart_account(
    _condo, _chart_type, _chart_class, _chart_status, code='001.000.000.000',
):
    return ChartOfAccount.objects.create(
        condominium=_condo,
        account_code=code,
        account_name='Conta Teste',
        account_type=_chart_type,
        account_level=1,
        account_class=_chart_class,
        status=_chart_status,
        effective_start_date='2024-01-01',
    )


@pytest.mark.django_db
class TestCashAccountAjax:
    def test_bank_accounts_by_condominium(
        self, client, admin_user, _condo, _bank_account,
    ):
        client.force_login(admin_user)

        response = client.get(
            reverse('filter_bank_accounts_by_condominium'),
            {'condominium_id': _condo.pk},
        )

        assert response.status_code == 200
        results = response.json()['results']
        assert results == [
            {
                'id': _bank_account.pk,
                'text': 'Conta Principal - Itaú',
            },
        ]

    def test_bank_accounts_exclude_other_condominium(
        self, client, admin_user, _condo, _bank_account,
        _bank, _acc_type, _address, _type_condo,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_bank_account = _create_second_bank_account(
            _bank, other_condo, _acc_type,
        )
        client.force_login(admin_user)

        response = client.get(
            reverse('filter_bank_accounts_by_condominium'),
            {'condominium_id': _condo.pk},
        )

        result_ids = [item['id'] for item in response.json()['results']]
        assert _bank_account.pk in result_ids
        assert other_bank_account.pk not in result_ids

    def test_bank_accounts_without_condominium_returns_400(
        self, client, admin_user,
    ):
        client.force_login(admin_user)

        response = client.get(
            reverse('filter_bank_accounts_by_condominium'),
        )

        assert response.status_code == 400
        assert response.json()['results'] == []

    def test_bank_accounts_with_invalid_condominium_returns_400(
        self, client, admin_user,
    ):
        client.force_login(admin_user)

        response = client.get(
            reverse('filter_bank_accounts_by_condominium'),
            {'condominium_id': 'abc'},
        )

        assert response.status_code == 400
        assert response.json()['results'] == []

    def test_chart_accounts_by_condominium(
        self, client, admin_user, _condo, _chart_account,
    ):
        client.force_login(admin_user)

        response = client.get(
            reverse('filter_chart_accounts_by_condominium'),
            {'condominium_id': _condo.pk},
        )

        assert response.status_code == 200
        results = response.json()['results']
        assert results == [
            {
                'id': _chart_account.pk,
                'text': '001.000.000.000 - Conta Teste',
            },
        ]

    def test_chart_accounts_exclude_other_condominium(
        self, client, admin_user, _condo, _chart_account,
        _address, _type_condo,
        _chart_type, _chart_class, _chart_status,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_chart_account = _create_chart_account(
            other_condo, _chart_type, _chart_class, _chart_status,
        )
        client.force_login(admin_user)

        response = client.get(
            reverse('filter_chart_accounts_by_condominium'),
            {'condominium_id': _condo.pk},
        )

        result_ids = [item['id'] for item in response.json()['results']]
        assert _chart_account.pk in result_ids
        assert other_chart_account.pk not in result_ids

    def test_endpoint_requires_staff_user(self, client):
        regular_user = User.objects.create_user(
            username='regular', password='teste123',
        )
        client.force_login(regular_user)

        response = client.get(
            reverse('filter_bank_accounts_by_condominium'),
            {'condominium_id': 1},
        )

        assert response.status_code == 302
