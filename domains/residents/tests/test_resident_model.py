import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from domains.residents.models import Resident

from .conftest import make_resident

pytestmark = pytest.mark.django_db


class TestResidentPayer:

    def test_payer_defaults_to_false_and_status_is_optional(self, _unit):
        resident = Resident.objects.create(
            unit=_unit,
            name="Sem Pagador",
            email="sem.pagador@example.com",
            phone="11999999999",
            cpf="390.533.447-05",
            rg="390.533.447-05",
            sex="M",
        )

        assert resident.payer is False
        assert resident.status is None
        assert resident.created_by is None
        assert resident.updated_by is None
        assert resident.is_active is True

    def test_multiple_non_payers_are_allowed_in_the_same_unit(self, _unit):
        first = make_resident(_unit, "Morador A", "390.533.447-05")
        second = make_resident(_unit, "Morador B", "168.995.350-09")

        assert first.payer is False
        assert second.payer is False
        assert Resident.objects.filter(unit=_unit, payer=False).count() == 2

    def test_second_payer_in_same_unit_is_blocked_by_database(
        self, _unit, _payer
    ):
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                make_resident(
                    _unit, "Segundo Pagador", "390.533.447-05", payer=True
                )

    def test_inactive_payer_still_occupies_the_unit_slot(
        self, _unit, _inactive_payer
    ):
        assert _inactive_payer.is_active is False

        with pytest.raises(IntegrityError):
            with transaction.atomic():
                make_resident(
                    _unit, "Outro Pagador", "390.533.447-05", payer=True
                )

    def test_payer_is_allowed_in_different_units(self, _unit_two, _payer):
        other = make_resident(
            _unit_two, "Pagador da Outra Unidade", "390.533.447-05", payer=True
        )

        assert _payer.payer is True
        assert other.payer is True

    def test_full_clean_reports_friendly_message_for_second_payer(
        self, _unit, _payer
    ):
        duplicate = Resident(
            unit=_unit,
            name="Segundo Pagador",
            email="segundo.pagador@example.com",
            phone="11999999999",
            cpf="390.533.447-05",
            rg="390.533.447-05",
            sex="M",
            payer=True,
        )

        with pytest.raises(ValidationError) as excinfo:
            duplicate.full_clean()

        assert "mais de um pagador" in str(excinfo.value)

    def test_full_clean_allows_editing_the_existing_payer(self, _payer):
        _payer.name = "Pagador Renomeado"

        _payer.full_clean()

    def test_status_accepts_255_characters_and_rejects_longer_values(
        self, _unit
    ):
        resident = make_resident(_unit, "Morador Status", "390.533.447-05")
        resident.status = "x" * 255
        resident.full_clean()

        resident.status = "x" * 256

        with pytest.raises(ValidationError) as excinfo:
            resident.full_clean()

        assert "status" in excinfo.value.message_dict
