import importlib
from unittest.mock import patch

import pytest
from django import forms
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import migrations
from django.db import models as django_models
from django.db.models.deletion import SET_NULL
from django.test import RequestFactory
from django.urls import reverse

from domains.residents.admin import (
    AUDIT_FIELDS,
    AnimalAdmin,
    CondominiumUnitAdmin,
    DocumentsAdmin,
    EmergencyAdmin,
    RealEstateAgencyAdmin,
    ResidentAdmin,
    ResidentsAuditAdminMixin,
    VehicleAdmin,
    VisitorAdmin,
)
from domains.residents.forms import (
    CondominiumUnitFormAdmin,
    RealEstateAgencyFormAdmin,
    ResidentFormAdmin,
    VehicleFormAdmin,
    VisitorFormAdmin,
)
from domains.residents.models import (
    Animal,
    CondominiumUnit,
    Documents,
    Emergency,
    RealEstateAgency,
    Resident,
    Vehicle,
    Visitor,
)

ALL_AUDITED_MODELS = (
    (CondominiumUnit, "created_resident_units", "updated_resident_units"),
    (Resident, "created_residents", "updated_residents"),
    (Vehicle, "created_resident_vehicles", "updated_resident_vehicles"),
    (Emergency, "created_resident_emergencies", "updated_resident_emergencies"),
    (Animal, "created_resident_animals", "updated_resident_animals"),
    (Visitor, "created_resident_visitors", "updated_resident_visitors"),
    (
        RealEstateAgency,
        "created_resident_realestateagencies",
        "updated_resident_realestateagencies",
    ),
    (Documents, "created_resident_documents", "updated_resident_documents"),
)

NEW_AUDITED_MODELS = (
    (CondominiumUnit, "created_resident_units", "updated_resident_units"),
    (Vehicle, "created_resident_vehicles", "updated_resident_vehicles"),
    (Emergency, "created_resident_emergencies", "updated_resident_emergencies"),
    (Animal, "created_resident_animals", "updated_resident_animals"),
    (Visitor, "created_resident_visitors", "updated_resident_visitors"),
    (
        RealEstateAgency,
        "created_resident_realestateagencies",
        "updated_resident_realestateagencies",
    ),
    (Documents, "created_resident_documents", "updated_resident_documents"),
)

ADMIN_SPECS = (
    (
        CondominiumUnit,
        CondominiumUnitAdmin,
        ("Principal", "Auditoria"),
        (
            "condominium",
            "tower",
            "unit_number",
            "floor",
            "identification",
            "unit_type",
            "bedrooms",
            "bathrooms",
            "suites",
            "garage_spaces",
            "area_total",
            "status",
            "for_sale",
            "for_rent",
            "sale_price",
            "rent_price",
            "notes",
        ),
        AUDIT_FIELDS,
        (),
    ),
    (
        Vehicle,
        VehicleAdmin,
        ("Principal", "Auditoria"),
        (
            "condo_unit",
            "vehicle_type",
            "license_plate",
            "brand",
            "model",
            "color",
            "year",
            "garage_space",
            "photo",
            "is_active",
        ),
        AUDIT_FIELDS,
        (),
    ),
    (
        Emergency,
        EmergencyAdmin,
        ("Principal", "Auditoria"),
        ("condo_unit", "type", "description", "is_active"),
        AUDIT_FIELDS,
        (),
    ),
    (
        Animal,
        AnimalAdmin,
        ("Principal", "Auditoria"),
        (
            "condo_unit",
            "name",
            "species",
            "breed",
            "age",
            "color",
            "gender",
            "photo",
            "notes",
            "is_active",
        ),
        AUDIT_FIELDS,
        (),
    ),
    (
        Visitor,
        VisitorAdmin,
        (None, "Receita Federal", "Antecedentes", "Restrições", "Auditoria"),
        (
            "condo_unit",
            "name",
            "cpf",
            "rg",
            "phone",
            "purpose",
            "photo",
            "is_active",
        ),
        AUDIT_FIELDS + ("api_status", "retorno_api", "date_time_appointment"),
        (),
    ),
    (
        RealEstateAgency,
        RealEstateAgencyAdmin,
        ("Principal", "Auditoria"),
        (
            "condo_unit",
            "name",
            "trade_name",
            "cnpj",
            "phone",
            "email",
            "website",
            "address",
            "contact_person",
            "is_active",
        ),
        AUDIT_FIELDS,
        (),
    ),
    (
        Resident,
        ResidentAdmin,
        ("Principal", "Receita Federal", "Antecedentes", "Auditoria"),
        (
            "unit",
            "type_of_resident",
            "name",
            "email",
            "phone",
            "cpf",
            "rg",
            "sex",
            "date_of_birth",
            "profission",
            "photo",
            "is_primary",
            "payer",
            "is_resident",
            "is_active",
        ),
        AUDIT_FIELDS + ("api_status", "retorno_api", "date_time_appointment"),
        (),
    ),
    (
        Documents,
        DocumentsAdmin,
        ("Principal", "Auditoria"),
        ("condo_unit", "title", "document_type", "file", "description", "is_active"),
        AUDIT_FIELDS,
        (),
    ),
)

INSTANCE_FACTORIES = (
    (
        "condominiumunit",
        CondominiumUnit,
        lambda _condo, _unit: CondominiumUnit(
            condominium=_condo,
            tower="Auditoria",
            unit_number="AUD-1",
            floor="terreo",
        ),
        "notes",
        "Unidade auditada editada",
    ),
    (
        "resident",
        Resident,
        lambda _condo, _unit: Resident(
            unit=_unit,
            name="Morador Auditoria Save",
            email="morador.audit.save@test.local",
            phone="11999999999",
            cpf="529.982.247-25",
            rg="529.982.247-25",
            sex="M",
        ),
        "name",
        "Morador Auditoria Save Editado",
    ),
    (
        "vehicle",
        Vehicle,
        lambda _condo, _unit: Vehicle(
            condo_unit=_unit,
            vehicle_type="car",
            license_plate="AUD1A23",
        ),
        "brand",
        "Marca Editada",
    ),
    (
        "emergency",
        Emergency,
        lambda _condo, _unit: Emergency(
            condo_unit=_unit,
            type="other",
            description="Emergência auditoria",
        ),
        "description",
        "Emergência auditoria editada",
    ),
    (
        "animal",
        Animal,
        lambda _condo, _unit: Animal(
            condo_unit=_unit,
            name="Animal Auditoria Save",
            species="dog",
            gender="U",
        ),
        "notes",
        "Nota editada",
    ),
    (
        "visitor",
        Visitor,
        lambda _condo, _unit: Visitor(
            condo_unit=_unit,
            name="Visitante Auditoria Save",
            cpf="529.982.247-25",
            rg="123456",
            phone="11999999999",
        ),
        "purpose",
        "Visita editada",
    ),
    (
        "realestateagency",
        RealEstateAgency,
        lambda _condo, _unit: RealEstateAgency(
            condo_unit=_unit,
            name="Imobiliária Auditoria Save",
            cnpj="11.222.333/0001-81",
            phone="11999999999",
            email="agency.audit.save@test.local",
        ),
        "contact_person",
        "Contato editado",
    ),
    (
        "documents",
        Documents,
        lambda _condo, _unit: Documents(
            condo_unit=_unit,
            title="Documento Auditoria Save",
            document_type="personal",
        ),
        "description",
        "Descrição editada",
    ),
)


def _post_cases(_condo, _unit, edited=False):
    unit_id = str(_unit.pk) if _unit is not None else "1"
    condo_id = str(_condo.pk) if _condo is not None else "1"
    unit_payload = {
        "condo_unit": unit_id,
    }
    cases = {
        "condominiumunit": (
            "admin:residents_condominiumunit",
            CondominiumUnit,
            {"unit_number": "901"},
            {
                "condominium": condo_id,
                "tower": "Z",
                "unit_number": "901",
                "floor": "terreo",
                "identification": "Z-901",
                "unit_type": "apartment",
                "bedrooms": "2",
                "bathrooms": "1",
                "suites": "0",
                "garage_spaces": "1",
                "area_total": "60.00",
                "status": "available",
                "for_sale": "",
                "for_rent": "",
                "sale_price": "",
                "rent_price": "",
                "notes": "Editado" if edited else "Unidade via admin",
            },
        ),
        "resident": (
            "admin:residents_resident",
            Resident,
            {"email": "morador.admin.audit@test.local"},
            {
                "unit": unit_id,
                "name": "Morador via Admin Auditoria",
                "email": "morador.admin.audit@test.local",
                "phone": "11999999999",
                "cpf": "390.533.447-05",
                "rg": "390.533.447-05",
                "sex": "M",
                "is_primary": "",
                "payer": "",
                "is_resident": "on",
                "is_active": "on",
            },
        ),
        "vehicle": (
            "admin:residents_vehicle",
            Vehicle,
            {"license_plate": "ABC1D23"},
            {
                **unit_payload,
                "vehicle_type": "car",
                "license_plate": "ABC1D23",
                "brand": "Marca",
                "model": "Modelo",
                "color": "Preto",
                "year": "2020",
                "garage_space": "V1",
                "is_active": "on",
            },
        ),
        "emergency": (
            "admin:residents_emergency",
            Emergency,
            {"description": "Emergência via Admin"},
            {
                **unit_payload,
                "type": "other",
                "description": "Emergência via Admin",
                "is_active": "on",
            },
        ),
        "animal": (
            "admin:residents_animal",
            Animal,
            {"name": "Animal via Admin"},
            {
                **unit_payload,
                "name": "Animal via Admin",
                "species": "dog",
                "breed": "SRD",
                "age": "2",
                "color": "Caramelo",
                "gender": "U",
                "notes": "",
                "is_active": "on",
            },
        ),
        "visitor": (
            "admin:residents_visitor",
            Visitor,
            {"name": "Visitante via Admin"},
            {
                **unit_payload,
                "name": "Visitante via Admin",
                "cpf": "529.982.247-25",
                "rg": "123456",
                "phone": "11999999999",
                "purpose": "Visita",
                "is_active": "on",
            },
        ),
        "realestateagency": (
            "admin:residents_realestateagency",
            RealEstateAgency,
            {"name": "Imobiliária via Admin"},
            {
                **unit_payload,
                "name": "Imobiliária via Admin",
                "trade_name": "Imob Admin",
                "cnpj": "11.222.333/0001-81",
                "phone": "11999999999",
                "email": "agency.admin.audit@test.local",
                "website": "",
                "address": "",
                "contact_person": "Contato",
                "is_active": "on",
            },
        ),
        "documents": (
            "admin:residents_documents",
            Documents,
            {"title": "Documento via Admin"},
            {
                **unit_payload,
                "title": "Documento via Admin",
                "document_type": "personal",
                "description": "Descrição",
                "is_active": "on",
            },
        ),
    }
    if edited:
        if "notes" in cases["condominiumunit"][3]:
            cases["condominiumunit"][3]["notes"] = "Editado"
        cases["resident"][3]["name"] = "Morador via Admin Editado"
        cases["vehicle"][3]["brand"] = "Marca Editada"
        cases["emergency"][3]["description"] = "Emergência via Admin Editada"
        cases["animal"][3]["notes"] = "Nota editada"
        cases["visitor"][3]["purpose"] = "Visita editada"
        cases["realestateagency"][3]["contact_person"] = "Contato editado"
        cases["documents"][3]["description"] = "Descrição editada"
    return cases


class TestResidentsAuditModels:

    @pytest.mark.parametrize(
        "model,created_related_name,updated_related_name",
        ALL_AUDITED_MODELS,
    )
    def test_audit_foreign_keys_configuration(
        self, model, created_related_name, updated_related_name
    ):
        user_model = get_user_model()

        for field_name, verbose_name, related_name in (
            (
                "created_by",
                "Usuário que criou o registro",
                created_related_name,
            ),
            ("updated_by", "Usuário de atualização", updated_related_name),
        ):
            field = model._meta.get_field(field_name)
            assert isinstance(field, django_models.ForeignKey)
            assert field.remote_field.model == user_model
            assert field.remote_field.on_delete is SET_NULL
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.verbose_name == verbose_name
            assert field.remote_field.related_name == related_name

    @pytest.mark.parametrize(
        "model,created_related_name,updated_related_name",
        ALL_AUDITED_MODELS,
    )
    def test_timestamps_preserve_automatic_behavior_and_labels(
        self, model, created_related_name, updated_related_name
    ):
        created_at = model._meta.get_field("created_at")
        updated_at = model._meta.get_field("updated_at")

        assert isinstance(created_at, django_models.DateTimeField)
        assert isinstance(updated_at, django_models.DateTimeField)
        assert created_at.auto_now_add is True
        assert updated_at.auto_now is True
        assert created_at.null is False
        assert updated_at.null is False
        assert created_at.verbose_name == "Criado em"
        assert updated_at.verbose_name == "Atualizado em"

    @pytest.mark.parametrize(
        "model,created_related_name,updated_related_name",
        ALL_AUDITED_MODELS,
    )
    def test_audit_fields_are_not_duplicated(
        self, model, created_related_name, updated_related_name
    ):
        field_names = [field.name for field in model._meta.fields]

        for field_name in AUDIT_FIELDS:
            assert field_names.count(field_name) == 1

    def test_realestateagency_active_is_boolean_with_false_default(self):
        field = RealEstateAgency._meta.get_field("is_active")

        assert isinstance(field, django_models.BooleanField)
        assert field.default is False

    @pytest.mark.django_db
    def test_realestateagency_new_records_default_to_inactive(self, _unit):
        agency = RealEstateAgency.objects.create(
            condo_unit=_unit,
            name="Imobiliária Nova",
            cnpj="11.222.333/0001-81",
            phone="11999999999",
            email="agency.new@test.local",
        )

        assert agency.is_active is False

    @pytest.mark.django_db
    @pytest.mark.parametrize(
        "case_id,model,builder,edit_field,edit_value",
        INSTANCE_FACTORIES,
    )
    def test_timestamps_are_automatic(
        self,
        _condo,
        _unit,
        case_id,
        model,
        builder,
        edit_field,
        edit_value,
    ):
        instance = builder(_condo, _unit)
        instance.save()
        instance.refresh_from_db()
        original_created_at = instance.created_at
        original_updated_at = instance.updated_at

        assert original_created_at is not None
        assert original_updated_at is not None

        setattr(instance, edit_field, edit_value)
        instance.save()
        instance.refresh_from_db()

        assert instance.created_at == original_created_at
        assert instance.updated_at >= original_updated_at


class TestResidentsAuditAdminConfiguration:

    @pytest.mark.parametrize(
        "model,admin_class,fieldset_names,principal_fields,expected_readonly,extra",
        ADMIN_SPECS,
    )
    def test_admin_uses_shared_mixin_and_expected_fieldsets(
        self,
        model,
        admin_class,
        fieldset_names,
        principal_fields,
        expected_readonly,
        extra,
    ):
        model_admin = admin.site._registry[model]

        assert isinstance(model_admin, admin_class)
        assert isinstance(model_admin, ResidentsAuditAdminMixin)
        assert model_admin.save_model.__func__ is (
            ResidentsAuditAdminMixin.save_model
        )
        names = tuple(name for name, _ in model_admin.fieldsets)
        assert names == fieldset_names

        fieldsets = dict(model_admin.fieldsets)
        principal_key = fieldset_names[0]
        assert fieldsets[principal_key]["fields"] == principal_fields
        assert fieldsets["Auditoria"]["fields"] == AUDIT_FIELDS
        assert model_admin.readonly_fields == expected_readonly

        for field_name in AUDIT_FIELDS:
            assert field_name not in fieldsets[principal_key]["fields"]

        for fieldset_name in fieldset_names[:-1]:
            for field_name in AUDIT_FIELDS:
                assert field_name not in fieldsets[fieldset_name]["fields"]

    def test_resident_active_is_immediately_after_is_resident(self):
        model_admin = admin.site._registry[Resident]
        principal = dict(model_admin.fieldsets)["Principal"]["fields"]

        assert principal.index("is_active") == (
            principal.index("is_resident") + 1
        )

    def test_visitor_auditoria_is_after_restricoes(self):
        model_admin = admin.site._registry[Visitor]
        names = [name for name, _ in model_admin.fieldsets]
        auditoria = dict(model_admin.fieldsets)["Auditoria"]["fields"]

        assert names == [
            None,
            "Receita Federal",
            "Antecedentes",
            "Restrições",
            "Auditoria",
        ]
        assert auditoria == AUDIT_FIELDS
        assert "created_at" not in dict(model_admin.fieldsets)[None]["fields"]
        assert "updated_at" not in dict(model_admin.fieldsets)[None]["fields"]

    def test_realestateagency_active_is_editable_checkbox_required(self):
        model_admin = admin.site._registry[RealEstateAgency]
        fields = dict(model_admin.fieldsets)["Principal"]["fields"]

        assert "is_active" in fields
        assert "is_active" not in model_admin.readonly_fields

        form = RealEstateAgencyFormAdmin()
        active = form.fields["is_active"]
        assert isinstance(active.widget, forms.CheckboxInput)
        assert active.required is True
        assert active.initial is False
        assert active.clean("on") is True
        with pytest.raises(forms.ValidationError):
            active.clean(False)
        rendered = str(form["is_active"])
        assert 'type="checkbox"' in rendered
        assert "required" in rendered

    @pytest.mark.parametrize(
        "form_class",
        [
            CondominiumUnitFormAdmin,
            ResidentFormAdmin,
            VehicleFormAdmin,
            VisitorFormAdmin,
            RealEstateAgencyFormAdmin,
        ],
    )
    def test_forms_do_not_expose_audit_fields(self, form_class):
        fields = form_class().fields

        for field_name in AUDIT_FIELDS:
            assert field_name not in fields

    @pytest.mark.django_db
    def test_all_admin_forms_do_not_expose_audit_fields(self, _staff_user):
        request = RequestFactory().get("/admin/")
        request.user = _staff_user

        for model, _, _ in ALL_AUDITED_MODELS:
            model_admin = admin.site._registry[model]
            form_class = model_admin.get_form(request)
            for field_name in AUDIT_FIELDS:
                assert field_name not in form_class.base_fields

    @pytest.mark.django_db
    def test_save_model_sets_and_preserves_authorship(
        self,
        _condo,
        _unit,
        django_user_model,
    ):
        for case_id, model, builder, edit_field, edit_value in INSTANCE_FACTORIES:
            creator = django_user_model.objects.create_user(
                username=f"creator_{case_id}"
            )
            editor = django_user_model.objects.create_user(
                username=f"editor_{case_id}"
            )
            model_admin = admin.site._registry[model]
            request = RequestFactory().post("/admin/")
            request.user = creator

            instance = builder(_condo, _unit)
            model_admin.save_model(request, instance, form=None, change=False)
            instance.refresh_from_db()
            assert instance.created_by == creator, case_id
            assert instance.updated_by == creator, case_id

            setattr(instance, edit_field, edit_value)
            request.user = editor
            model_admin.save_model(request, instance, form=None, change=True)
            instance.refresh_from_db()
            assert instance.created_by == creator, case_id
            assert instance.updated_by == editor, case_id


@pytest.mark.django_db
class TestResidentsAuditAdminPagesAndPersistence:

    def _create_superuser(self, django_user_model, username):
        return django_user_model.objects.create_superuser(
            username=username,
            email=f"{username}@test.local",
            password="x",
        )

    @pytest.mark.parametrize(
        "case_id",
        list(_post_cases(None, None).keys()),
    )
    def test_admin_add_and_change_ignore_client_audit_values(
        self,
        client,
        _condo,
        _unit,
        _staff_user,
        django_user_model,
        case_id,
    ):
        cases = _post_cases(_condo, _unit)
        url_base, model, lookup, payload = cases[case_id]
        creator = django_user_model.objects.create_user(
            username=f"audit_creator_{case_id}"
        )
        editor = self._create_superuser(
            django_user_model, f"audit_editor_{case_id}"
        )
        intruder = django_user_model.objects.create_user(
            username=f"audit_intruder_{case_id}"
        )

        add_payload = {
            **payload,
            "created_by": str(intruder.pk),
            "updated_by": str(intruder.pk),
            "created_at": "2000-01-01 00:00:00",
            "updated_at": "2000-01-01 00:00:00",
            "_save": "Salvar",
        }
        client.force_login(_staff_user)
        with patch("domains.residents.forms.consult_cpf", return_value=None):
            response = client.post(reverse(f"{url_base}_add"), add_payload)

        assert response.status_code == 302, (case_id, response.status_code)
        instance = model.objects.get(**lookup)
        assert instance.created_by_id == _staff_user.pk
        assert instance.updated_by_id == _staff_user.pk
        assert instance.created_at.year > 2000
        assert instance.updated_at.year > 2000

        instance.created_by = creator
        instance.save(update_fields=["created_by"])
        original_created_at = instance.created_at

        edit_payload = {
            **payload,
            "created_by": str(intruder.pk),
            "updated_by": str(intruder.pk),
            "created_at": "2000-01-01 00:00:00",
            "updated_at": "2000-01-01 00:00:00",
            "_save": "Salvar",
        }
        client.force_login(editor)
        with patch("domains.residents.forms.consult_cpf", return_value=None):
            response = client.post(
                reverse(f"{url_base}_change", args=[instance.pk]),
                edit_payload,
            )

        assert response.status_code == 302, (case_id, response.status_code)
        instance.refresh_from_db()
        assert instance.created_by_id == creator.pk
        assert instance.updated_by_id == editor.pk
        assert instance.created_at == original_created_at
        assert instance.updated_at.year > 2000

    def test_add_pages_render_auditoria_tabs_and_readonly_audit_fields(
        self, client, _staff_user
    ):
        client.force_login(_staff_user)
        page_specs = (
            (
                "admin:residents_condominiumunit_add",
                ("Principal", "Auditoria"),
            ),
            (
                "admin:residents_resident_add",
                ("Principal", "Receita Federal", "Antecedentes", "Auditoria"),
            ),
            (
                "admin:residents_vehicle_add",
                ("Principal", "Auditoria"),
            ),
            (
                "admin:residents_emergency_add",
                ("Principal", "Auditoria"),
            ),
            (
                "admin:residents_animal_add",
                ("Principal", "Auditoria"),
            ),
            (
                "admin:residents_visitor_add",
                ("Receita Federal", "Antecedentes", "Restrições", "Auditoria"),
            ),
            (
                "admin:residents_realestateagency_add",
                ("Principal", "Auditoria"),
            ),
            (
                "admin:residents_documents_add",
                ("Principal", "Auditoria"),
            ),
        )

        for url_name, labels in page_specs:
            response = client.get(reverse(url_name))
            assert response.status_code == 200
            content = response.content.decode()
            for label in labels:
                assert label in content, (url_name, label)
            assert "Usuário que criou o registro" in content
            assert "Usuário de atualização" in content
            assert "Criado em" in content
            assert "Atualizado em" in content
            assert 'name="created_by"' not in content
            assert 'name="updated_by"' not in content
            assert 'name="created_at"' not in content
            assert 'name="updated_at"' not in content

            nav = content.split('id="jazzy-tabs"', 1)[1].split("</ul>", 1)[0]
            positions = [nav.index(label) for label in labels]
            assert positions == sorted(positions), (url_name, labels)

    def test_resident_principal_renders_active_after_is_resident(
        self, client, _staff_user, _resident
    ):
        client.force_login(_staff_user)
        response = client.get(
            reverse("admin:residents_resident_change", args=[_resident.pk])
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert content.index('name="is_resident"') < content.index(
            'name="is_active"'
        )
        assert 'href="#principal-tab"' in content
        assert 'href="#auditoria-tab"' in content

    def test_realestateagency_add_page_renders_active_checkbox_required(
        self, client, _staff_user
    ):
        client.force_login(_staff_user)
        response = client.get(
            reverse("admin:residents_realestateagency_add")
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert 'name="is_active"' in content
        assert 'type="checkbox"' in content
        active_before, active_after = content.split('name="is_active"', 1)
        active_tag = (
            active_before.rsplit("<", 1)[1]
            + 'name="is_active"'
            + active_after.split(">", 1)[0]
        )
        assert "required" in active_tag
        assert "checked" not in active_tag
        assert "field-is_active" not in content or "readonly" not in content.split(
            "field-is_active", 1
        )[1].split("</div>", 1)[0]

    def test_realestateagency_add_rejects_unchecked_active(
        self, client, _staff_user, _condo, _unit
    ):
        payload = _post_cases(_condo, _unit)["realestateagency"][3].copy()
        payload.pop("is_active")
        client.force_login(_staff_user)

        with patch("domains.residents.forms.consult_cpf", return_value=None):
            response = client.post(
                reverse("admin:residents_realestateagency_add"), payload
            )

        assert response.status_code == 200
        assert (
            "O status de ativo é obrigatório."
            in response.content.decode()
        )
        assert not RealEstateAgency.objects.filter(
            name="Imobiliária via Admin"
        ).exists()

    def test_non_staff_user_cannot_access_new_auditoria_admin_pages(
        self, client, django_user_model
    ):
        user = django_user_model.objects.create_user(
            username="residents_non_staff", password="x"
        )
        client.force_login(user)

        for url_name in (
            "admin:residents_condominiumunit_add",
            "admin:residents_vehicle_add",
            "admin:residents_emergency_add",
            "admin:residents_animal_add",
            "admin:residents_visitor_add",
            "admin:residents_realestateagency_add",
            "admin:residents_documents_add",
        ):
            response = client.get(reverse(url_name))
            assert response.status_code == 302
            assert reverse("admin:login") in response["Location"]


class TestResidentsAuditMigration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.migration = importlib.import_module(
            "domains.residents.migrations.0050_residents_audit_fields"
        )
        self.operations = self.migration.Migration.operations

    def test_dependencies(self):
        dependencies = self.migration.Migration.dependencies
        assert (
            "residents",
            "0049_resident_created_by_resident_payer_resident_status_and_more",
        ) in dependencies
        user_app_label = get_user_model()._meta.app_label
        assert any(
            dependency[0] == user_app_label
            for dependency in dependencies
        )

    def test_adds_only_audit_foreign_keys_for_new_models(self):
        add_operations = [
            operation
            for operation in self.operations
            if isinstance(operation, migrations.AddField)
        ]
        expected = {
            (model._meta.model_name, field_name)
            for model, _, _ in NEW_AUDITED_MODELS
            for field_name in ("created_by", "updated_by")
        }
        assert len(add_operations) == 14
        assert {
            (operation.model_name, operation.name)
            for operation in add_operations
        } == expected

        related_names = set()
        for operation in add_operations:
            field = operation.field
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.remote_field.on_delete is SET_NULL
            assert field.remote_field.model == "auth.User"
            related_names.add(field.remote_field.related_name)
        assert len(related_names) == 14

    def test_alter_fields_preserve_behavior_and_change_default(self):
        alter_operations = [
            operation
            for operation in self.operations
            if isinstance(operation, migrations.AlterField)
        ]
        assert len(alter_operations) == 13
        altered = {
            (operation.model_name, operation.name): operation.field
            for operation in alter_operations
        }
        for model_name in (
            "animal",
            "documents",
            "emergency",
            "realestateagency",
            "vehicle",
            "visitor",
        ):
            for field_name in ("created_at", "updated_at"):
                field = altered[(model_name, field_name)]
                assert isinstance(field, django_models.DateTimeField)
                if field_name == "created_at":
                    assert field.auto_now_add is True
                else:
                    assert field.auto_now is True
                assert field.null is False
                assert field.verbose_name in (
                    "Criado em",
                    "Atualizado em",
                )
        active = altered[("realestateagency", "is_active")]
        assert isinstance(active, django_models.BooleanField)
        assert active.default is False
        assert active.verbose_name == "Ativo"

    def test_migration_has_no_data_operations(self):
        operation_names = {
            operation.__class__.__name__
            for operation in self.operations
        }
        assert operation_names <= {"AddField", "AlterField"}
        assert "RunPython" not in operation_names
        assert "RunSQL" not in operation_names
