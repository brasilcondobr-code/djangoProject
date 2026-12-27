from unittest.mock import patch

import pytest
from django.contrib import admin
from django.test import RequestFactory

from domains.residents.admin import ResidentAdmin
from domains.residents.forms import ResidentFormAdmin
from domains.residents.models import Resident

pytestmark = pytest.mark.django_db


@pytest.fixture
def model_admin():
    return admin.site._registry[Resident]


def _form_data(unit, **overrides):
    data = {
        "unit": unit.pk,
        "name": "Novo Morador",
        "email": "novo.morador@example.com",
        "phone": "11999999999",
        "cpf": "390.533.447-05",
        "rg": "390.533.447-05",
        "sex": "M",
        "is_primary": "",
        "payer": "",
        "is_resident": "on",
        "is_active": "on",
        "status": "",
    }
    data.update(overrides)
    return data


class TestResidentAdminLayout:

    def test_principal_tab_replaces_general_and_contains_payer(
        self, model_admin
    ):
        fieldsets = model_admin.get_fieldsets(None)
        names = [name for name, _ in fieldsets]

        assert names == [
            "Principal",
            "Receita Federal",
            "Antecedentes",
            "Auditoria",
        ]

        principal_fields = fieldsets[0][1]["fields"]
        assert principal_fields.index("payer") == (
            principal_fields.index("is_primary") + 1
        )
        assert principal_fields.index("is_active") == (
            principal_fields.index("is_resident") + 1
        )

    def test_auditoria_tab_contains_the_required_fields(self, model_admin):
        fieldsets = dict(model_admin.get_fieldsets(None))

        assert fieldsets["Auditoria"]["fields"] == (
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        )
        assert "is_active" not in fieldsets["Auditoria"]["fields"]

    def test_audit_fields_are_readonly(self, model_admin):
        for field in (
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ):
            assert field in model_admin.readonly_fields

    def test_form_does_not_expose_audit_fields(self):
        form = ResidentFormAdmin()

        assert "payer" in form.fields
        assert "status" not in form.fields
        for field in (
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ):
            assert field not in form.fields

    def test_change_form_renders_principal_and_auditoria_tabs(
        self, client, _staff_user, _payer
    ):
        client.force_login(_staff_user)

        response = client.get(
            f"/admin/residents/resident/{_payer.pk}/change/"
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert 'href="#principal-tab"' in content
        assert 'href="#auditoria-tab"' in content
        assert 'href="#general-tab"' not in content
        assert "field-status" not in content


class TestResidentAudit:

    def test_save_model_sets_audit_users(
        self, model_admin, _unit, _user, _staff_user
    ):
        request = RequestFactory().post("/admin/residents/resident/add/")
        request.user = _user

        resident = Resident(
            unit=_unit,
            name="Morador Auditado",
            email="auditado@example.com",
            phone="11999999999",
            cpf="390.533.447-05",
            rg="390.533.447-05",
            sex="M",
        )
        model_admin.save_model(request, resident, form=None, change=False)
        resident.refresh_from_db()

        assert resident.created_by_id == _user.pk
        assert resident.updated_by_id == _user.pk

        request.user = _staff_user
        resident.name = "Morador Auditado Editado"
        model_admin.save_model(request, resident, form=None, change=True)
        resident.refresh_from_db()

        assert resident.created_by_id == _user.pk
        assert resident.updated_by_id == _staff_user.pk

    def test_admin_add_sets_audit_users(
        self, client, _staff_user, _user, _unit
    ):
        client.force_login(_staff_user)
        data = _form_data(
            _unit,
            name="Morador via Admin",
            email="via.admin@example.com",
            created_by=_user.pk,
            updated_by=_user.pk,
        )

        with patch(
            "domains.residents.forms.consult_cpf", return_value=None
        ):
            response = client.post(
                "/admin/residents/resident/add/", data=data
            )

        assert response.status_code == 302
        resident = Resident.objects.get(name="Morador via Admin")
        assert resident.created_by_id == _staff_user.pk
        assert resident.updated_by_id == _staff_user.pk

    def test_admin_change_preserves_created_by_and_updates_updated_by(
        self, client, _staff_user, _user, _payer
    ):
        _payer.created_by = _user
        _payer.save(update_fields=["created_by"])
        client.force_login(_staff_user)
        data = _form_data(
            _payer.unit,
            name=_payer.name,
            email=_payer.email,
            cpf=_payer.cpf,
            rg=_payer.rg,
            payer="on",
        )

        with patch(
            "domains.residents.forms.consult_cpf", return_value=None
        ):
            response = client.post(
                f"/admin/residents/resident/{_payer.pk}/change/",
                data=data,
            )

        assert response.status_code == 302
        _payer.refresh_from_db()
        assert _payer.created_by_id == _user.pk
        assert _payer.updated_by_id == _staff_user.pk


class TestResidentPayerForm:

    def test_payer_is_optional(self, _unit):
        with patch(
            "domains.residents.forms.consult_cpf", return_value=None
        ):
            form = ResidentFormAdmin(data=_form_data(_unit))

        assert form.is_valid(), form.errors
        assert form.instance.payer is False

    def test_form_rejects_a_second_payer_in_the_unit(self, _unit, _payer):
        data = _form_data(
            _unit,
            name="Segundo Pagador",
            email="segundo.pagador@example.com",
            payer="on",
        )

        with patch(
            "domains.residents.forms.consult_cpf", return_value=None
        ):
            form = ResidentFormAdmin(data=data)

        assert not form.is_valid()
        assert "mais de um pagador" in str(form.errors)

    def test_form_allows_editing_the_existing_payer(self, _payer):
        data = _form_data(
            _payer.unit,
            name=_payer.name,
            email=_payer.email,
            cpf=_payer.cpf,
            rg=_payer.rg,
            payer="on",
        )

        with patch(
            "domains.residents.forms.consult_cpf", return_value=None
        ):
            form = ResidentFormAdmin(data=data, instance=_payer)

        assert form.is_valid(), form.errors

    def test_admin_does_not_save_second_payer(
        self, client, _staff_user, _unit, _payer
    ):
        client.force_login(_staff_user)
        data = _form_data(
            _unit,
            name="Segundo Pagador",
            email="segundo.pagador@example.com",
            payer="on",
        )

        with patch(
            "domains.residents.forms.consult_cpf", return_value=None
        ):
            response = client.post(
                "/admin/residents/resident/add/", data=data
            )

        assert response.status_code == 200
        assert not Resident.objects.filter(name="Segundo Pagador").exists()
        assert "mais de um pagador" in response.content.decode()
