import pytest
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from domains.administrative.models import (
    BankAccount,
    CashAccount,
    CashAccountSequence,
    ChartOfAccount,
)
from domains.administrative.services.cash_account_service import (
    CashAccountService,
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
class TestCashAccountService:
    def test_next_code_is_sequential(self, _condo):
        first = CashAccountService.next_code(_condo)
        second = CashAccountService.next_code(_condo)

        assert first == '001.001'
        assert second == '001.002'

    def test_next_code_is_per_condominium(
        self, _condo, _address, _type_condo,
    ):
        first = CashAccountService.next_code(_condo)
        other_condo = _create_second_condominium(_address, _type_condo)
        second = CashAccountService.next_code(other_condo)

        assert first == '001.001'
        assert second == '001.001'

    def test_create_sets_audit_fields(
        self, _condo, _bank_account, _chart_account,
    ):
        user = User.objects.create_user(
            username='cash_user', password='teste123',
        )

        account = CashAccountService.create_cash_account(
            {
                'condominium': _condo,
                'bank_account': _bank_account,
                'chart_of_account': _chart_account,
                'is_active': True,
            },
            user=user,
        )

        assert account.cash_account == '001.001'
        assert account.created_by == user
        assert account.updated_by == user

    def test_create_rejects_bank_account_from_other_condominium(
        self, _condo, _chart_account,
        _bank, _acc_type, _address, _type_condo,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_bank_account = _create_second_bank_account(
            _bank, other_condo, _acc_type,
        )

        with pytest.raises(ValidationError):
            CashAccountService.create_cash_account({
                'condominium': _condo,
                'bank_account': other_bank_account,
                'chart_of_account': _chart_account,
                'is_active': True,
            })

        assert not CashAccountSequence.objects.filter(
            condominium=_condo,
        ).exists()

    def test_create_rejects_chart_account_from_other_condominium(
        self, _condo, _bank_account,
        _address, _type_condo,
        _chart_type, _chart_class, _chart_status,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_chart_account = _create_chart_account(
            other_condo, _chart_type, _chart_class, _chart_status,
        )

        with pytest.raises(ValidationError):
            CashAccountService.create_cash_account({
                'condominium': _condo,
                'bank_account': _bank_account,
                'chart_of_account': other_chart_account,
                'is_active': True,
            })

    def test_create_does_not_reuse_code_after_delete(
        self, _condo, _bank_account, _chart_account,
    ):
        data = {
            'condominium': _condo,
            'bank_account': _bank_account,
            'chart_of_account': _chart_account,
            'is_active': True,
        }
        first = CashAccountService.create_cash_account(data)
        assert first.cash_account == '001.001'
        first.delete()

        second = CashAccountService.create_cash_account(data)
        assert second.cash_account == '001.002'

    def test_update_rejects_condominium_change(
        self, _condo, _bank_account, _chart_account,
        _address, _type_condo,
    ):
        account = CashAccountService.create_cash_account({
            'condominium': _condo,
            'bank_account': _bank_account,
            'chart_of_account': _chart_account,
            'is_active': True,
        })
        other_condo = _create_second_condominium(_address, _type_condo)

        with pytest.raises(ValidationError):
            CashAccountService.update_cash_account(
                account,
                {'condominium': other_condo},
            )

    def test_update_sets_updated_by_and_keeps_code(
        self, _condo, _bank_account, _chart_account,
    ):
        creator = User.objects.create_user(
            username='creator', password='teste123',
        )
        editor = User.objects.create_user(
            username='editor', password='teste123',
        )
        account = CashAccountService.create_cash_account(
            {
                'condominium': _condo,
                'bank_account': _bank_account,
                'chart_of_account': _chart_account,
                'is_active': True,
            },
            user=creator,
        )

        updated = CashAccountService.update_cash_account(
            account,
            {'is_active': False},
            user=editor,
        )

        assert updated.cash_account == '001.001'
        assert updated.created_by == creator
        assert updated.updated_by == editor
        assert updated.is_active is False

    def test_limit_raises_validation_error(self, _condo):
        CashAccountSequence.objects.create(
            condominium=_condo,
            last_number=999,
        )

        with pytest.raises(ValidationError):
            CashAccountService.next_code(_condo)

        sequence = CashAccountSequence.objects.get(condominium=_condo)
        assert sequence.last_number == 999

    def test_database_rejects_duplicate_composite_key(
        self, _condo, _bank_account, _chart_account,
    ):
        CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
            cash_account='001.001',
        )

        with pytest.raises(IntegrityError):
            CashAccount.objects.create(
                condominium=_condo,
                bank_account=_bank_account,
                chart_of_account=_chart_account,
                cash_account='001.001',
            )
