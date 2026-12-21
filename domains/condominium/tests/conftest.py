import pytest

from domains.condominium.models import Condominium
from domains.parameters.models import (
    Addresses,
    States,
    StructionCondominium,
    TypesCondominium,
)


@pytest.fixture
def _condo_state(db):
    return States.objects.create(name="São Paulo", abbreviation="SP")


@pytest.fixture
def _condo_address(_condo_state):
    return Addresses.objects.create(
        zip_code="01001-000",
        street="Rua Teste",
        number=100,
        city="São Paulo",
        state=_condo_state,
    )


@pytest.fixture
def _condo_type(db):
    return TypesCondominium.objects.create(name="Residencial")


@pytest.fixture
def _condo_structure(db):
    return StructionCondominium.objects.create(name="Padrão")


@pytest.fixture
def _condo(_condo_address, _condo_type):
    return Condominium.objects.create(
        code="COND001",
        name="Condomínio Teste",
        cnpj="11.222.333/0001-81",
        state_registration="123456789",
        municipal_registration="987654321",
        type_condominium=_condo_type,
        address=_condo_address,
    )
