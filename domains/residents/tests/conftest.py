import pytest
from django.contrib.auth.models import User

from domains.condominium.models import Condominium
from domains.parameters.models import (
    Addresses,
    ResidentType,
    States,
    StructionCondominium,
    TypesCondominium,
)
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


@pytest.fixture
def _resident_type():
    return ResidentType.objects.create(description="Morador(a)")


def make_resident(
    unit,
    name,
    cpf,
    email="morador@example.com",
    payer=False,
    is_active=True,
    resident_type=None,
):
    return Resident.objects.create(
        unit=unit,
        name=name,
        email=email,
        phone="11999999999",
        cpf=cpf,
        rg=cpf,
        sex="M",
        payer=payer,
        is_active=is_active,
        type_of_resident=resident_type,
    )


@pytest.fixture
def _resident(_unit, _resident_type):
    return make_resident(
        _unit,
        "Morador Um",
        "529.982.247-25",
        email="morador1@example.com",
        resident_type=_resident_type,
    )


@pytest.fixture
def _payer(_unit, _resident_type):
    return make_resident(
        _unit,
        "Pagador Um",
        "111.444.777-35",
        email="pagador1@example.com",
        payer=True,
        resident_type=_resident_type,
    )


@pytest.fixture
def _inactive_payer(_unit, _resident_type):
    return make_resident(
        _unit,
        "Pagador Inativo",
        "123.456.789-09",
        email="pagador.inativo@example.com",
        payer=True,
        is_active=False,
        resident_type=_resident_type,
    )


@pytest.fixture
def _user():
    return User.objects.create_user(username="operador", password="senha")


@pytest.fixture
def _staff_user():
    return User.objects.create_user(
        username="administrador",
        password="senha",
        is_staff=True,
        is_superuser=True,
    )
