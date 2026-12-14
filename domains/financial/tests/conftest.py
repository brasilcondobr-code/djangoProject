from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth.models import User
from django.test import Client
from django.utils import timezone

from domains.administrative.models import (
    Bank,
    BankAccount,
    CashAccount,
    ChartOfAccount,
)
from domains.condominium.models import Condominium
from domains.financial.models import Cash, NewRelease
from domains.parameters.models import (
    Accountingclasstypes,
    Addresses,
    BankAccountType,
    ChartofaccountsStatus,
    Chartofaccountstype,
    ResidentType,
    States,
    StructionCondominium,
    TypesCondominium,
)
from domains.parameters.models.fund_financial import FundFinancial
from domains.residents.models import CondominiumUnit, Resident


@pytest.fixture
def _state():
    return States.objects.create(name="São Paulo", abbreviation="SP")


@pytest.fixture
def _address(_state):
    return Addresses.objects.create(
        zip_code="01001-000",
        street="Rua Teste",
        number=100,
        city="São Paulo",
        state=_state,
    )


@pytest.fixture
def _type_condo():
    return TypesCondominium.objects.create(name="Prédio")


@pytest.fixture
def _structure_condo():
    return StructionCondominium.objects.create(name="Padrão")


@pytest.fixture
def _condo(_address, _type_condo, _structure_condo):
    return Condominium.objects.create(
        code="COND001",
        name="Condomínio Teste",
        cnpj="11.222.333/0001-81",
        state_registration="123456789",
        municipal_registration="987654321",
        type_condominium=_type_condo,
        struction_condominium=_structure_condo,
        address=_address,
    )


@pytest.fixture
def _condo_two(_state, _type_condo, _structure_condo):
    address = Addresses.objects.create(
        zip_code="02002-000",
        street="Rua Dois",
        number=200,
        city="São Paulo",
        state=_state,
    )
    return Condominium.objects.create(
        code="COND002",
        name="Condomínio Dois",
        cnpj="22.333.444/0001-82",
        state_registration="222222222",
        municipal_registration="333333333",
        type_condominium=_type_condo,
        struction_condominium=_structure_condo,
        address=address,
    )


@pytest.fixture
def _unit(_condo):
    return CondominiumUnit.objects.create(
        condominium=_condo,
        tower="A",
        unit_number="101",
        floor="terreo",
    )


@pytest.fixture
def _unit_two(_condo):
    return CondominiumUnit.objects.create(
        condominium=_condo,
        tower="A",
        unit_number="102",
        floor="1",
    )


@pytest.fixture
def _unit_other_condo(_condo_two):
    return CondominiumUnit.objects.create(
        condominium=_condo_two,
        tower="B",
        unit_number="201",
        floor="2",
    )


def _make_resident(
    unit, name, cpf, email, is_active=True, resident_type=None
):
    return Resident.objects.create(
        unit=unit,
        name=name,
        email=email,
        phone="11999999999",
        cpf=cpf,
        rg=cpf,
        sex="M",
        type_of_resident=resident_type,
        is_active=is_active,
    )


@pytest.fixture
def _resident_type():
    return ResidentType.objects.create(description="Morador(a)")


@pytest.fixture
def _resident(_unit, _resident_type):
    return _make_resident(
        _unit,
        "Morador Um",
        "111.111.111-11",
        "morador1@example.com",
        resident_type=_resident_type,
    )


@pytest.fixture
def _resident_two(_unit_two, _resident_type):
    return _make_resident(
        _unit_two,
        "Morador Dois",
        "222.222.222-22",
        "morador2@example.com",
        resident_type=_resident_type,
    )


@pytest.fixture
def _resident_other_condo(_unit_other_condo, _resident_type):
    return _make_resident(
        _unit_other_condo,
        "Morador Outro",
        "333.333.333-33",
        "morador3@example.com",
        resident_type=_resident_type,
    )


@pytest.fixture
def _resident_inactive(_unit, _resident_type):
    return _make_resident(
        _unit,
        "Morador Inativo",
        "444.444.444-44",
        "morador4@example.com",
        resident_type=_resident_type,
        is_active=False,
    )


@pytest.fixture
def _chart_type():
    return Chartofaccountstype.objects.create(
        code="T001",
        description="Receita",
        nature="credora",
    )


@pytest.fixture
def _account_class(_chart_type):
    return Accountingclasstypes.objects.create(
        code="C001",
        description="Entradas",
        account_type=_chart_type,
    )


@pytest.fixture
def _account_status():
    return ChartofaccountsStatus.objects.create(description="Ativa")


@pytest.fixture
def _chart_account(_condo, _chart_type, _account_class, _account_status):
    return ChartOfAccount.objects.create(
        condominium=_condo,
        account_code="1.1.1",
        account_name="Taxa Condominial",
        account_type=_chart_type,
        account_class=_account_class,
        account_level=1,
        status=_account_status,
        effective_start_date=date(2026, 1, 1),
    )


@pytest.fixture
def _chart_account_other(
    _condo_two, _chart_type, _account_class, _account_status
):
    return ChartOfAccount.objects.create(
        condominium=_condo_two,
        account_code="1.1.1",
        account_name="Taxa Condominial Dois",
        account_type=_chart_type,
        account_class=_account_class,
        account_level=1,
        status=_account_status,
        effective_start_date=date(2026, 1, 1),
    )


@pytest.fixture
def _bank():
    return Bank.objects.create(
        compe=341,
        bank_name="Itaú",
        is_active=True,
    )


@pytest.fixture
def _bank_account_type():
    return BankAccountType.objects.create(description="Conta Corrente")


@pytest.fixture
def _bank_account(_bank, _condo, _bank_account_type):
    return BankAccount.objects.create(
        bank=_bank,
        condominium=_condo,
        account_type=_bank_account_type,
        initial_balance_date=date(2024, 1, 1),
        account_name="Conta Principal",
        agency="1234",
        account_number="12345",
        account_digit="1",
        is_active=True,
    )


@pytest.fixture
def _cash_account(_condo, _bank_account, _chart_account):
    return CashAccount.objects.create(
        condominium=_condo,
        bank_account=_bank_account,
        chart_of_account=_chart_account,
        is_active=True,
    )


@pytest.fixture
def _cash(_cash_account, _user):
    return Cash.objects.create(
        cashAccount=_cash_account,
        releaseType=Cash.ReleaseType.INFLOW,
        transactionDate=date(2026, 1, 10),
        scope=date(2026, 1, 1),
        documentNumber="DOC-001",
        value=Decimal("150.00"),
        notes="",
        created_by=_user,
        updated_by=_user,
    )


@pytest.fixture
def _valid_cash_form_data(_cash_account):
    return {
        "cashAccount": _cash_account.pk,
        "releaseType": Cash.ReleaseType.INFLOW,
        "transactionDate": "2026-01-10",
        "scope": "01-2026",
        "documentNumber": "DOC-001",
        "value": "150,00",
        "notes": "",
        "is_active": "on",
    }


@pytest.fixture
def _fund(_condo):
    return FundFinancial.objects.create(
        condominium=_condo,
        description="Fundo de Reserva",
    )


@pytest.fixture
def _fund_other(_condo_two):
    return FundFinancial.objects.create(
        condominium=_condo_two,
        description="Fundo de Reserva Dois",
    )


@pytest.fixture
def _user(db):
    return User.objects.create_superuser(
        username="admin_test",
        email="admin@example.com",
        password="secret123",
    )


@pytest.fixture
def _staff_user(db):
    return User.objects.create_user(
        username="staff_test",
        email="staff@example.com",
        password="secret123",
        is_staff=True,
    )


@pytest.fixture
def _client():
    return Client()


@pytest.fixture
def _new_release(
    _unit, _resident, _chart_account, _fund, _user
):
    return NewRelease.objects.create(
        condominium=_unit,
        paymaster=_resident,
        title="Taxa Condominial",
        scope=date(2026, 1, 1),
        launchDate=date(2026, 1, 10),
        chartOfAccounts=_chart_account,
        fund=_fund,
        launchType=NewRelease.LaunchType.DEBITO,
        value=Decimal("150.00"),
        created_by=_user,
        updated_by=_user,
    )


@pytest.fixture
def _billing_release(
    _unit, _resident, _chart_account, _fund, _user
):
    return NewRelease.objects.create(
        condominium=_unit,
        paymaster=_resident,
        title="Lançamento Cobrado",
        scope=date(2026, 2, 1),
        launchDate=date(2026, 2, 10),
        chartOfAccounts=_chart_account,
        fund=_fund,
        launchType=NewRelease.LaunchType.DEBITO,
        value=Decimal("200.00"),
        status=NewRelease.Status.COBRANCA,
        created_by=_user,
        updated_by=_user,
    )


@pytest.fixture
def _current_release(_unit, _resident, _chart_account, _fund, _user):
    """Lançamento em aberto na competência atual e no vencimento de hoje."""
    today = timezone.localdate()
    return NewRelease.objects.create(
        condominium=_unit,
        paymaster=_resident,
        title="Taxa Atual",
        scope=today.replace(day=1),
        launchDate=today,
        chartOfAccounts=_chart_account,
        fund=_fund,
        launchType=NewRelease.LaunchType.DEBITO,
        value=Decimal("150.00"),
        created_by=_user,
        updated_by=_user,
    )


@pytest.fixture
def _valid_form_data(_unit, _resident, _chart_account, _fund):
    return {
        "condominium": _unit.pk,
        "paymaster": _resident.pk,
        "title": "Taxa Condominial",
        "scope": "01-2026",
        "launchDate": "2026-01-10",
        "chartOfAccounts": _chart_account.pk,
        "fund": _fund.pk,
        "launchType": NewRelease.LaunchType.DEBITO,
        "value": "150,00",
        "notes": "",
        "is_active": "on",
    }


@pytest.fixture
def _financial_transaction():
    from domains.parameters.models import FinancialTransaction

    return FinancialTransaction.objects.create(
        description="Pagamento de cobrança"
    )


def _make_collection(unit, user, **overrides):
    from domains.financial.models import Collection

    data = {
        "condominium": unit,
        "billingDate": date(2026, 1, 5),
        "scope": date(2026, 1, 1),
        "originalValue": Decimal("1000.00"),
        "discountPercent": Decimal("10.00"),
        "penaltyPercent": Decimal("2.00"),
        "feesPercent": Decimal("1.00"),
        "chargesPercent": Decimal("0.50"),
        "discountAmount": Decimal("100.00"),
        "fineAmount": Decimal("20.00"),
        "interestAmount": Decimal("10.00"),
        "chargesAmount": Decimal("5.00"),
        "discountDeadline": date(2026, 1, 10),
        "dueDate": date(2099, 1, 10),
        "totalAmount": Decimal("935.00"),
        "balance": Decimal("935.00"),
        "status": Collection.Status.TO_BE_WON,
        "created_by": user,
        "updated_by": user,
    }
    data.update(overrides)
    return Collection.objects.create(**data)


@pytest.fixture
def _collection(_unit, _user):
    return _make_collection(_unit, _user)


@pytest.fixture
def _expired_collection(_unit, _user):
    from domains.financial.models import Collection

    return _make_collection(
        _unit,
        _user,
        billingDate=date(2026, 2, 5),
        scope=date(2026, 2, 1),
        originalValue=Decimal("100.00"),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        discountDeadline=date(2026, 2, 10),
        dueDate=date(2020, 2, 10),
        totalAmount=Decimal("100.00"),
        balance=Decimal("100.00"),
        status=Collection.Status.EXPIRED,
    )


@pytest.fixture
def _partial_collection(_unit, _user):
    from domains.financial.models import Collection, Payment

    collection = _make_collection(
        _unit,
        _user,
        billingDate=date(2026, 3, 5),
        scope=date(2026, 3, 1),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        discountDeadline=date(2026, 3, 10),
        dueDate=date(2099, 3, 10),
        totalAmount=Decimal("1000.00"),
        balance=Decimal("600.00"),
        status=Collection.Status.PARTIAL,
    )
    Payment.objects.create(
        collection=collection,
        financialTransaction=_financial_transaction_fixture(),
        dateReceived=date(2026, 3, 10),
        amountReceived=Decimal("400.00"),
        created_by=_user,
        updated_by=_user,
    )
    return collection


@pytest.fixture
def _paid_collection(_unit, _user):
    from domains.financial.models import Collection, Payment

    collection = _make_collection(
        _unit,
        _user,
        billingDate=date(2026, 4, 5),
        scope=date(2026, 4, 1),
        originalValue=Decimal("100.00"),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        discountDeadline=date(2026, 4, 10),
        dueDate=date(2099, 4, 10),
        totalAmount=Decimal("100.00"),
        balance=Decimal("0.00"),
        status=Collection.Status.PAID,
    )
    Payment.objects.create(
        collection=collection,
        financialTransaction=_financial_transaction_fixture(),
        dateReceived=date(2026, 4, 10),
        amountReceived=Decimal("100.00"),
        created_by=_user,
        updated_by=_user,
    )
    return collection


def _financial_transaction_fixture():
    from domains.parameters.models import FinancialTransaction

    return FinancialTransaction.objects.get_or_create(
        description="Operação de teste"
    )[0]


@pytest.fixture
def _collection_credit(_collection, _user):
    from domains.financial.models import CollectionCredit

    credit = CollectionCredit.objects.create(
        collection=_collection,
        financialTransaction=_financial_transaction_fixture(),
        creditDate=date(2026, 1, 15),
        amountCredit=Decimal("100.00"),
        created_by=_user,
        updated_by=_user,
    )
    _collection.balance = Decimal("835.00")
    _collection.status = _collection.Status.PARTIAL
    _collection.save(update_fields=["balance", "status", "updated_at"])
    return credit


@pytest.fixture
def _collection_payment(_collection, _user):
    from domains.financial.models import Payment

    payment = Payment.objects.create(
        collection=_collection,
        financialTransaction=_financial_transaction_fixture(),
        dateReceived=date(2026, 1, 15),
        amountReceived=Decimal("100.00"),
        created_by=_user,
        updated_by=_user,
    )
    _collection.balance = Decimal("835.00")
    _collection.status = _collection.Status.PARTIAL
    _collection.save(update_fields=["balance", "status", "updated_at"])
    return payment


@pytest.fixture
def _entity():
    from domains.personalities.models import Entity

    return Entity.objects.create(
        code="ENT001",
        kind="PJ",
        name="Fornecedor Teste",
        cpf_cnpj="44.555.666/0001-77",
        rg_ie="123456789",
        email="fornecedor@example.com",
        phone="1133334444",
    )


@pytest.fixture
def _entity_two():
    from domains.personalities.models import Entity

    return Entity.objects.create(
        code="ENT002",
        kind="PJ",
        name="Fornecedor Dois",
        cpf_cnpj="55.666.777/0001-88",
        rg_ie="987654321",
        email="fornecedor2@example.com",
        phone="1144445555",
    )


def _make_accounts_payable(condo, entity, chart_account, user, **overrides):
    from domains.financial.models import AccountsPayable

    data = {
        "condominium": condo,
        "paymaster": entity,
        "financialOperations": _financial_transaction_fixture(),
        "title": "Energia elétrica",
        "recordDate": date(2026, 1, 5),
        "dueDate": date(2099, 1, 10),
        "scope": date(2026, 1, 1),
        "documentNumber": "NF-001",
        "originalValue": Decimal("1000.00"),
        "discountPercent": Decimal("10.00"),
        "penaltyPercent": Decimal("2.00"),
        "feesPercent": Decimal("1.00"),
        "chargesPercent": Decimal("0.50"),
        "discountAmount": Decimal("100.00"),
        "fineAmount": Decimal("20.00"),
        "interestAmount": Decimal("10.00"),
        "chargesAmount": Decimal("5.00"),
        "totalAmount": Decimal("935.00"),
        "balance": Decimal("935.00"),
        "status": AccountsPayable.Status.TO_BE_WON,
        "chartOfAccounts": chart_account,
        "created_by": user,
        "updated_by": user,
    }
    data.update(overrides)
    return AccountsPayable.objects.create(**data)


@pytest.fixture
def _accounts_payable(_condo, _entity, _chart_account, _cash_account, _user):
    return _make_accounts_payable(
        _condo,
        _entity,
        _chart_account,
        _user,
        cashAccount=_cash_account,
    )


@pytest.fixture
def _expired_accounts_payable(_condo, _entity, _chart_account, _user):
    from domains.financial.models import AccountsPayable

    return _make_accounts_payable(
        _condo,
        _entity,
        _chart_account,
        _user,
        title="Água",
        recordDate=date(2026, 2, 5),
        dueDate=date(2020, 2, 10),
        scope=date(2026, 2, 1),
        originalValue=Decimal("100.00"),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        totalAmount=Decimal("100.00"),
        balance=Decimal("100.00"),
        status=AccountsPayable.Status.EXPIRED,
    )


@pytest.fixture
def _partial_accounts_payable(_condo, _entity, _chart_account, _user):
    from domains.financial.models import (
        AccountsPayable,
        AccountsPayablePayment,
    )

    payable = _make_accounts_payable(
        _condo,
        _entity,
        _chart_account,
        _user,
        title="Internet",
        recordDate=date(2026, 3, 5),
        dueDate=date(2099, 3, 10),
        scope=date(2026, 3, 1),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        totalAmount=Decimal("1000.00"),
        balance=Decimal("600.00"),
        status=AccountsPayable.Status.PARTIAL,
    )
    AccountsPayablePayment.objects.create(
        accountsPayable=payable,
        financialTransaction=_financial_transaction_fixture(),
        creditDate=date(2026, 3, 10),
        amountCredit=Decimal("400.00"),
        created_by=_user,
        updated_by=_user,
    )
    return payable


@pytest.fixture
def _paid_accounts_payable(_condo, _entity, _chart_account, _user):
    from domains.financial.models import (
        AccountsPayable,
        AccountsPayablePayment,
    )

    payable = _make_accounts_payable(
        _condo,
        _entity,
        _chart_account,
        _user,
        title="Telefone",
        recordDate=date(2026, 4, 5),
        dueDate=date(2099, 4, 10),
        scope=date(2026, 4, 1),
        originalValue=Decimal("100.00"),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        totalAmount=Decimal("100.00"),
        balance=Decimal("0.00"),
        status=AccountsPayable.Status.PAID,
    )
    AccountsPayablePayment.objects.create(
        accountsPayable=payable,
        financialTransaction=_financial_transaction_fixture(),
        creditDate=date(2026, 4, 10),
        amountCredit=Decimal("100.00"),
        created_by=_user,
        updated_by=_user,
    )
    return payable


@pytest.fixture
def _accounts_payable_payment(_accounts_payable, _user):
    from domains.financial.models import AccountsPayablePayment

    payment = AccountsPayablePayment.objects.create(
        accountsPayable=_accounts_payable,
        financialTransaction=_financial_transaction_fixture(),
        creditDate=date(2026, 1, 15),
        amountCredit=Decimal("100.00"),
        created_by=_user,
        updated_by=_user,
    )
    _accounts_payable.balance = Decimal("835.00")
    _accounts_payable.status = _accounts_payable.Status.PARTIAL
    _accounts_payable.save(
        update_fields=["balance", "status", "updated_at"]
    )
    return payment


@pytest.fixture
def _valid_accounts_payable_form_data(
    _condo, _entity, _chart_account, _cash_account
):
    return {
        "condominium": _condo.pk,
        "paymaster": _entity.pk,
        "financialOperations": _financial_transaction_fixture().pk,
        "title": "Energia elétrica",
        "scope": "01-2026",
        "dueDate": "2099-01-10",
        "documentNumber": "NF-001",
        "originalValue": "1.000,00",
        "discountPercent": "10,00",
        "penaltyPercent": "2,00",
        "feesPercent": "1,00",
        "chargesPercent": "0,50",
        "chartOfAccounts": _chart_account.pk,
        "cashAccount": _cash_account.pk,
        "is_active": "on",
    }


def _make_accounts_receivable(condo, entity, chart_account, user, **overrides):
    from domains.financial.models import AccountsReceivable

    data = {
        "condominium": condo,
        "paymaster": entity,
        "financialOperations": _financial_transaction_fixture(),
        "title": "Aluguel de salão",
        "receivedDate": date(2026, 1, 5),
        "dueDate": date(2099, 1, 10),
        "scope": date(2026, 1, 1),
        "documentNumber": "REC-001",
        "originalValue": Decimal("1000.00"),
        "discountPercent": Decimal("10.00"),
        "penaltyPercent": Decimal("2.00"),
        "feesPercent": Decimal("1.00"),
        "chargesPercent": Decimal("0.50"),
        "discountAmount": Decimal("100.00"),
        "fineAmount": Decimal("20.00"),
        "interestAmount": Decimal("10.00"),
        "chargesAmount": Decimal("5.00"),
        "totalAmount": Decimal("935.00"),
        "balance": Decimal("935.00"),
        "status": AccountsReceivable.Status.TO_BE_WON,
        "chartOfAccounts": chart_account,
        "created_by": user,
        "updated_by": user,
    }
    data.update(overrides)
    return AccountsReceivable.objects.create(**data)


@pytest.fixture
def _accounts_receivable(
    _condo, _entity, _chart_account, _cash_account, _user
):
    return _make_accounts_receivable(
        _condo,
        _entity,
        _chart_account,
        _user,
        cashAccount=_cash_account,
    )


@pytest.fixture
def _expired_accounts_receivable(_condo, _entity, _chart_account, _user):
    from domains.financial.models import AccountsReceivable

    return _make_accounts_receivable(
        _condo,
        _entity,
        _chart_account,
        _user,
        title="Taxa de mudança",
        receivedDate=date(2026, 2, 5),
        dueDate=date(2020, 2, 10),
        scope=date(2026, 2, 1),
        originalValue=Decimal("100.00"),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        totalAmount=Decimal("100.00"),
        balance=Decimal("100.00"),
        status=AccountsReceivable.Status.EXPIRED,
    )


@pytest.fixture
def _partial_accounts_receivable(_condo, _entity, _chart_account, _user):
    from domains.financial.models import (
        AccountsReceivable,
        AccountsReceivableReceipt,
    )

    receivable = _make_accounts_receivable(
        _condo,
        _entity,
        _chart_account,
        _user,
        title="Reserva de churrasqueira",
        receivedDate=date(2026, 3, 5),
        dueDate=date(2099, 3, 10),
        scope=date(2026, 3, 1),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        totalAmount=Decimal("1000.00"),
        balance=Decimal("600.00"),
        status=AccountsReceivable.Status.PARTIAL,
    )
    AccountsReceivableReceipt.objects.create(
        accountsReceivable=receivable,
        financialTransaction=_financial_transaction_fixture(),
        creditDate=date(2026, 3, 10),
        amountCredit=Decimal("400.00"),
        created_by=_user,
        updated_by=_user,
    )
    return receivable


@pytest.fixture
def _received_accounts_receivable(_condo, _entity, _chart_account, _user):
    from domains.financial.models import (
        AccountsReceivable,
        AccountsReceivableReceipt,
    )

    receivable = _make_accounts_receivable(
        _condo,
        _entity,
        _chart_account,
        _user,
        title="Multa de obra",
        receivedDate=date(2026, 4, 5),
        dueDate=date(2099, 4, 10),
        scope=date(2026, 4, 1),
        originalValue=Decimal("100.00"),
        discountPercent=None,
        penaltyPercent=None,
        feesPercent=None,
        chargesPercent=None,
        discountAmount=None,
        fineAmount=None,
        interestAmount=None,
        chargesAmount=None,
        totalAmount=Decimal("100.00"),
        balance=Decimal("0.00"),
        status=AccountsReceivable.Status.RECEIVED,
    )
    AccountsReceivableReceipt.objects.create(
        accountsReceivable=receivable,
        financialTransaction=_financial_transaction_fixture(),
        creditDate=date(2026, 4, 10),
        amountCredit=Decimal("100.00"),
        created_by=_user,
        updated_by=_user,
    )
    return receivable


@pytest.fixture
def _accounts_receivable_receipt(_accounts_receivable, _user):
    from domains.financial.models import AccountsReceivableReceipt

    receipt = AccountsReceivableReceipt.objects.create(
        accountsReceivable=_accounts_receivable,
        financialTransaction=_financial_transaction_fixture(),
        creditDate=date(2026, 1, 15),
        amountCredit=Decimal("100.00"),
        created_by=_user,
        updated_by=_user,
    )
    _accounts_receivable.balance = Decimal("835.00")
    _accounts_receivable.status = _accounts_receivable.Status.PARTIAL
    _accounts_receivable.save(
        update_fields=["balance", "status", "updated_at"]
    )
    return receipt


@pytest.fixture
def _valid_accounts_receivable_form_data(
    _condo, _entity, _chart_account, _cash_account
):
    return {
        "condominium": _condo.pk,
        "paymaster": _entity.pk,
        "financialOperations": _financial_transaction_fixture().pk,
        "title": "Aluguel de salão",
        "scope": "01-2026",
        "dueDate": "2099-01-10",
        "documentNumber": "REC-001",
        "originalValue": "1.000,00",
        "discountPercent": "10,00",
        "penaltyPercent": "2,00",
        "feesPercent": "1,00",
        "chargesPercent": "0,50",
        "chartOfAccounts": _chart_account.pk,
        "cashAccount": _cash_account.pk,
        "is_active": "on",
    }
