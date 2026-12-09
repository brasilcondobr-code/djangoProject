import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError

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
class TestCashAccountModel:
    def test_create_generates_first_code(
        self, _condo, _bank_account, _chart_account,
    ):
        account = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )

        assert account.pk is not None
        assert account.cash_account == '001.001'
        assert account.is_active is True
        assert str(account) == '001.001 - Condomínio Teste'

    def test_second_account_increments_code(
        self, _condo, _bank_account, _chart_account,
    ):
        CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )
        second = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )

        assert second.cash_account == '001.002'

    def test_sequence_created_on_generation(
        self, _condo, _bank_account, _chart_account,
    ):
        CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )

        sequence = CashAccountSequence.objects.get(condominium=_condo)
        assert sequence.last_number == 1

    def test_code_not_reused_after_delete(
        self, _condo, _bank_account, _chart_account,
    ):
        first = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )
        assert first.cash_account == '001.001'
        first.delete()

        second = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )
        assert second.cash_account == '001.002'

    def test_sequence_is_per_condominium(
        self, _condo, _bank_account, _chart_account,
        _bank, _acc_type, _address, _type_condo,
        _chart_type, _chart_class, _chart_status,
    ):
        first = CashAccount.objects.create(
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
        second = CashAccount.objects.create(
            condominium=other_condo,
            bank_account=other_bank_account,
            chart_of_account=other_chart_account,
        )

        assert first.cash_account == '001.001'
        assert second.cash_account == '001.001'

    def test_composite_unique_constraint(
        self, _condo, _bank, _bank_account, _acc_type, _chart_account,
    ):
        second_bank_account = _create_second_bank_account(
            _bank, _condo, _acc_type,
        )
        CashAccount.objects.create(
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

        with pytest.raises(IntegrityError):
            CashAccount.objects.create(
                condominium=_condo,
                bank_account=_bank_account,
                chart_of_account=_chart_account,
                cash_account='001.001',
            )

    def test_required_fields(self):
        with pytest.raises(ValidationError):
            CashAccount().full_clean()

    def test_code_format_validator(
        self, _condo, _bank_account, _chart_account,
    ):
        account = CashAccount(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
            cash_account='ABC',
        )

        with pytest.raises(ValidationError):
            account.full_clean()

    def test_database_rejects_invalid_code_format(
        self, _condo, _bank_account, _chart_account,
    ):
        with pytest.raises(IntegrityError):
            CashAccount.objects.create(
                condominium=_condo,
                bank_account=_bank_account,
                chart_of_account=_chart_account,
                cash_account='ABC',
            )

    def test_bank_account_must_belong_to_condominium(
        self, _condo, _chart_account,
        _bank, _acc_type, _address, _type_condo,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_bank_account = _create_second_bank_account(
            _bank, other_condo, _acc_type,
        )
        account = CashAccount(
            condominium=_condo,
            bank_account=other_bank_account,
            chart_of_account=_chart_account,
            cash_account='001.001',
        )

        with pytest.raises(ValidationError):
            account.full_clean()

    def test_chart_account_must_belong_to_condominium(
        self, _condo, _bank_account,
        _address, _type_condo,
        _chart_type, _chart_class, _chart_status,
    ):
        other_condo = _create_second_condominium(_address, _type_condo)
        other_chart_account = _create_chart_account(
            other_condo, _chart_type, _chart_class, _chart_status,
        )
        account = CashAccount(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=other_chart_account,
            cash_account='001.001',
        )

        with pytest.raises(ValidationError):
            account.full_clean()

    def test_generated_and_audit_fields_are_not_editable(self):
        assert CashAccount._meta.get_field('cash_account').editable is False
        assert CashAccount._meta.get_field('created_by').editable is False
        assert CashAccount._meta.get_field('updated_by').editable is False

    def test_created_at_and_updated_at(
        self, _condo, _bank_account, _chart_account,
    ):
        account = CashAccount.objects.create(
            condominium=_condo,
            bank_account=_bank_account,
            chart_of_account=_chart_account,
        )

        assert account.created_at is not None
        assert account.updated_at is not None
