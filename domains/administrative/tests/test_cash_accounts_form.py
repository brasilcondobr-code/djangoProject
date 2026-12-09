import pytest

from domains.administrative.forms import CashAccountForm
from domains.administrative.models import (
    BankAccount,
    CashAccount,
    CashAccountSequence,
    ChartOfAccount,
)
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
class TestCashAccountForm:
    def test_form_valid_and_generates_code(
        self, _condo, _bank_account, _chart_account,
    ):
        form = CashAccountForm(data={
            'condominium': _condo.pk,
            'bank_account': _bank_account.pk,
            'chart_of_account': _chart_account.pk,
            'is_active': True,
        })

        assert form.is_valid(), form.errors
        account = form.save()
        assert account.cash_account == '001.001'

    def test_form_requires_fields(self):
        form = CashAccountForm(data={})

        assert not form.is_valid()
        assert 'condominium' in form.errors
        assert 'bank_account' in form.errors
        assert 'chart_of_account' in form.errors

    def test_form_does_not_include_generated_code(self):
        form = CashAccountForm()

        assert 'cash_account' not in form.fields

    def test_form_filters_bank_accounts_by_condominium(
        self, _condo, _bank_account,
        _bank, _acc_type, _address, _type_condo,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_bank_account = _create_second_bank_account(
            _bank, other_condo, _acc_type,
        )

        form = CashAccountForm(data={'condominium': _condo.pk})

        assert _bank_account in form.fields['bank_account'].queryset
        assert other_bank_account not in form.fields['bank_account'].queryset

    def test_form_rejects_bank_account_from_other_condominium(
        self, _condo, _chart_account,
        _bank, _acc_type, _address, _type_condo,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_bank_account = _create_second_bank_account(
            _bank, other_condo, _acc_type,
        )

        form = CashAccountForm(data={
            'condominium': _condo.pk,
            'bank_account': other_bank_account.pk,
            'chart_of_account': _chart_account.pk,
            'is_active': True,
        })

        assert not form.is_valid()
        assert 'bank_account' in form.errors

    def test_form_rejects_chart_account_from_other_condominium(
        self, _condo, _bank_account,
        _address, _type_condo,
        _chart_type, _chart_class, _chart_status,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_chart_account = _create_chart_account(
            other_condo, _chart_type, _chart_class, _chart_status,
        )

        form = CashAccountForm(data={
            'condominium': _condo.pk,
            'bank_account': _bank_account.pk,
            'chart_of_account': other_chart_account.pk,
            'is_active': True,
        })

        assert not form.is_valid()
        assert 'chart_of_account' in form.errors

    def test_form_blocks_condominium_change_on_edit(
        self, _condo, _bank_account, _chart_account,
        _bank, _acc_type, _address, _type_condo,
        _chart_type, _chart_class, _chart_status,
    ):
        account = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )

        other_condo = _create_second_condominium(_address, _type_condo)
        other_bank_account = _create_second_bank_account(
            _bank, other_condo, _acc_type,
        )
        other_chart_account = _create_chart_account(
            other_condo, _chart_type, _chart_class, _chart_status,
        )

        form = CashAccountForm(
            instance=account,
            data={
                'condominium': other_condo.pk,
                'bank_account': other_bank_account.pk,
                'chart_of_account': other_chart_account.pk,
                'is_active': True,
            },
        )

        assert not form.is_valid()
        assert 'condominium' in form.errors

    def test_form_rejects_composite_duplicate_on_edit(
        self, _condo, _bank, _bank_account, _chart_account, _acc_type,
    ):
        second_bank_account = _create_second_bank_account(
            _bank, _condo, _acc_type,
        )
        first = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
            cash_account='001.001',
        )
        CashAccount.objects.create(
            condominium=_condo,
            bank_account=second_bank_account,
            chart_of_account=_chart_account,
            cash_account='001.001',
        )

        form = CashAccountForm(
            instance=first,
            data={
                'condominium': _condo.pk,
                'bank_account': second_bank_account.pk,
                'chart_of_account': _chart_account.pk,
                'is_active': True,
            },
        )

        assert not form.is_valid()
        assert 'bank_account' in form.errors

    def test_form_rejects_when_limit_is_reached(
        self, _condo, _bank_account, _chart_account,
    ):
        CashAccountSequence.objects.create(
            condominium=_condo,
            last_number=999,
        )
        form = CashAccountForm(data={
            'condominium': _condo.pk,
            'bank_account': _bank_account.pk,
            'chart_of_account': _chart_account.pk,
            'is_active': True,
        })

        assert not form.is_valid()
        assert 'condominium' in form.errors
