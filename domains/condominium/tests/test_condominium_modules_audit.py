import importlib

import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import migrations, models as django_models
from django.db.models.deletion import SET_NULL
from django.test import RequestFactory
from django.urls import reverse

from domains.condominium.admin import (
    AUDIT_FIELDS,
    CollaboratorsAdmin,
    CondominiumAuditAdminMixin,
    CondominiumAdmin,
    TypesCollaboratorsAdmin,
)
from domains.condominium.forms import (
    CollaboratorsFormAdmin,
    CondominiumFormAdmin,
)
from domains.condominium.models import (
    Collaborator,
    Condominium,
    TypesCollaborator,
)

AUDITED_MODELS = (
    (
        TypesCollaborator,
        "created_condominium_typescollaborators",
        "updated_condominium_typescollaborators",
        True,
    ),
    (
        Collaborator,
        "created_condominium_collaborators",
        "updated_condominium_collaborators",
        False,
    ),
)


@pytest.mark.parametrize(
    "model,created_related_name,updated_related_name,timestamps_nullable",
    AUDITED_MODELS,
)
def test_new_audit_foreign_keys_configuration(
    model,
    created_related_name,
    updated_related_name,
    timestamps_nullable,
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

    created_at = model._meta.get_field("created_at")
    updated_at = model._meta.get_field("updated_at")
    assert isinstance(created_at, django_models.DateTimeField)
    assert isinstance(updated_at, django_models.DateTimeField)
    assert created_at.auto_now_add is True
    assert updated_at.auto_now is True
    assert created_at.null is timestamps_nullable
    assert updated_at.null is timestamps_nullable
    assert created_at.verbose_name == "Criado em"
    assert updated_at.verbose_name == "Atualizado em"


@pytest.mark.parametrize(
    "model,created_related_name,updated_related_name,timestamps_nullable",
    AUDITED_MODELS,
)
def test_audit_fields_are_not_duplicated(
    model,
    created_related_name,
    updated_related_name,
    timestamps_nullable,
):
    field_names = [field.name for field in model._meta.fields]

    for field_name in AUDIT_FIELDS:
        assert field_names.count(field_name) == 1


@pytest.mark.django_db
def test_typescollaborator_timestamps_are_automatic():
    instance = TypesCollaborator.objects.create(name="Tipo Timestamp")
    original_created_at = instance.created_at
    original_updated_at = instance.updated_at

    assert original_created_at is not None
    assert original_updated_at is not None

    instance.name = "Tipo Timestamp Editado"
    instance.save()
    instance.refresh_from_db()

    assert instance.created_at == original_created_at
    assert instance.updated_at >= original_updated_at


@pytest.mark.django_db
def test_collaborator_timestamps_are_automatic(_condo):
    collaborator = Collaborator.objects.create(
        condominium=_condo,
        name="Colaborador Timestamp",
        cpf="52998224725",
        rg="123456",
        email="timestamp.collaborator@test.local",
        phone_number="(11) 99999-9999",
    )
    original_created_at = collaborator.created_at
    original_updated_at = collaborator.updated_at

    assert original_created_at is not None
    assert original_updated_at is not None

    collaborator.name = "Colaborador Timestamp Editado"
    collaborator.save()
    collaborator.refresh_from_db()

    assert collaborator.created_at == original_created_at
    assert collaborator.updated_at >= original_updated_at


@pytest.mark.parametrize(
    "form_class",
    [CondominiumFormAdmin, CollaboratorsFormAdmin],
)
def test_existing_forms_do_not_expose_audit_fields(form_class):
    fields = form_class().fields

    for field_name in AUDIT_FIELDS:
        assert field_name not in fields


class TestCondominiumModulesAuditAdminConfiguration:

    def test_all_admins_use_shared_audit_mixin(self):
        for model, admin_class in (
            (Condominium, CondominiumAdmin),
            (TypesCollaborator, TypesCollaboratorsAdmin),
            (Collaborator, CollaboratorsAdmin),
        ):
            model_admin = admin.site._registry[model]
            assert isinstance(model_admin, admin_class)
            assert isinstance(model_admin, CondominiumAuditAdminMixin)
            assert getattr(model_admin.save_model, "__func__") is (
                CondominiumAuditAdminMixin.save_model
            )

    def test_condominium_admin_fieldsets_and_is_active_position(self):
        model_admin = admin.site._registry[Condominium]
        names = [name for name, _ in model_admin.fieldsets]
        assert names == ["Principal", "Auditoria"]

        fieldsets = dict(model_admin.fieldsets)
        principal_fields = fieldsets["Principal"]["fields"]
        assert principal_fields.index("is_active") == (
            principal_fields.index("file") + 1
        )
        assert fieldsets["Auditoria"]["fields"] == AUDIT_FIELDS
        assert model_admin.readonly_fields == AUDIT_FIELDS

    def test_typescollaborator_admin_fieldsets(self):
        model_admin = admin.site._registry[TypesCollaborator]
        names = [name for name, _ in model_admin.fieldsets]

        assert names == ["Principal", "Auditoria"]
        fieldsets = dict(model_admin.fieldsets)
        assert fieldsets["Principal"]["fields"] == ("name", "is_active")
        assert fieldsets["Auditoria"]["fields"] == AUDIT_FIELDS
        assert model_admin.readonly_fields == AUDIT_FIELDS

        for field_name in AUDIT_FIELDS:
            assert field_name not in fieldsets["Principal"]["fields"]

    def test_collaborator_admin_fieldsets(self):
        model_admin = admin.site._registry[Collaborator]
        names = [name for name, _ in model_admin.fieldsets]

        assert names == [None, "Receita Federal", "Antecedentes", "Auditoria"]
        fieldsets = dict(model_admin.fieldsets)
        assert fieldsets[None]["fields"] == (
            "condominium",
            "name",
            "cpf",
            "rg",
            "email",
            "phone_number",
            "type_collaborator",
            "is_active",
            "photo",
            "observations",
        )
        assert fieldsets["Receita Federal"]["fields"] == (
            "situation",
            "regular",
            "death",
            "api_status",
            "retorno_api",
            "date_time_appointment",
        )
        assert fieldsets["Antecedentes"]["fields"] == (
            "certificate_presentation_date",
            "certificate_validity",
            "observations_certificate",
            "certificate_file",
        )
        assert fieldsets["Auditoria"]["fields"] == AUDIT_FIELDS
        assert model_admin.readonly_fields == AUDIT_FIELDS + (
            "api_status",
            "retorno_api",
            "date_time_appointment",
        )
        for fieldset_name in (None, "Receita Federal", "Antecedentes"):
            for field_name in AUDIT_FIELDS:
                assert field_name not in fieldsets[fieldset_name]["fields"]


@pytest.mark.django_db
class TestCondominiumModulesAuditAdminPersistence:

    def _request(self, user):
        request = RequestFactory().post("/admin/")
        request.user = user
        return request

    def test_typescollaborator_save_model_sets_and_preserves_authorship(
        self, django_user_model
    ):
        creator = django_user_model.objects.create_user(
            username="type-collaborator-creator"
        )
        editor = django_user_model.objects.create_user(
            username="type-collaborator-editor"
        )
        model_admin = admin.site._registry[TypesCollaborator]
        instance = TypesCollaborator(name="Tipo Auditoria")

        model_admin.save_model(
            self._request(creator), instance, form=None, change=False
        )
        instance.refresh_from_db()
        assert instance.created_by == creator
        assert instance.updated_by == creator

        instance.name = "Tipo Auditoria Editado"
        model_admin.save_model(
            self._request(editor), instance, form=None, change=True
        )
        instance.refresh_from_db()
        assert instance.created_by == creator
        assert instance.updated_by == editor

    def test_collaborator_save_model_sets_and_preserves_authorship(
        self, _condo, django_user_model
    ):
        creator = django_user_model.objects.create_user(
            username="collaborator-creator"
        )
        editor = django_user_model.objects.create_user(
            username="collaborator-editor"
        )
        model_admin = admin.site._registry[Collaborator]
        instance = Collaborator(
            condominium=_condo,
            name="Colaborador Auditoria",
            cpf="52998224725",
            rg="123456",
            email="collaborator.audit@test.local",
            phone_number="(11) 99999-9999",
        )

        model_admin.save_model(
            self._request(creator), instance, form=None, change=False
        )
        instance.refresh_from_db()
        assert instance.created_by == creator
        assert instance.updated_by == creator

        instance.name = "Colaborador Auditoria Editado"
        model_admin.save_model(
            self._request(editor), instance, form=None, change=True
        )
        instance.refresh_from_db()
        assert instance.created_by == creator
        assert instance.updated_by == editor


@pytest.mark.django_db
class TestCondominiumModulesAuditAdminPages:

    def _superuser(self, django_user_model, username):
        return django_user_model.objects.create_superuser(
            username=username,
            email=f"{username}@test.local",
            password="x",
        )

    def test_typescollaborator_add_and_change_ignore_client_audit_values(
        self, client, django_user_model
    ):
        user = self._superuser(django_user_model, "type_colab_admin_add")
        creator = django_user_model.objects.create_user(
            username="type_colab_creator"
        )
        editor = self._superuser(django_user_model, "type_colab_editor")
        intruder = django_user_model.objects.create_user(
            username="type_colab_intruder"
        )
        client.force_login(user)

        response = client.post(
            reverse("admin:condominium_typescollaborator_add"),
            {
                "name": "Tipo Via Admin",
                "is_active": "on",
                "created_by": str(intruder.pk),
                "updated_by": str(intruder.pk),
                "created_at": "2000-01-01 00:00:00",
                "updated_at": "2000-01-01 00:00:00",
                "_save": "Salvar",
            },
        )

        assert response.status_code == 302
        instance = TypesCollaborator.objects.get(name="Tipo Via Admin")
        assert instance.created_by == user
        assert instance.updated_by == user
        assert instance.created_at.year > 2000
        assert instance.updated_at.year > 2000

        instance.created_by = creator
        instance.save(update_fields=["created_by"])
        original_created_at = instance.created_at
        client.force_login(editor)
        response = client.post(
            reverse(
                "admin:condominium_typescollaborator_change",
                args=[instance.pk],
            ),
            {
                "name": "Tipo Via Admin Editado",
                "is_active": "on",
                "created_by": str(intruder.pk),
                "updated_by": str(intruder.pk),
                "created_at": "2000-01-01 00:00:00",
                "updated_at": "2000-01-01 00:00:00",
                "_save": "Salvar",
            },
        )

        assert response.status_code == 302
        instance.refresh_from_db()
        assert instance.name == "Tipo Via Admin Editado"
        assert instance.created_by == creator
        assert instance.updated_by == editor
        assert instance.created_at == original_created_at
        assert instance.updated_at.year > 2000

    def test_collaborator_add_and_change_ignore_client_audit_values(
        self, client, django_user_model, _condo, _condo_type
    ):
        user = self._superuser(django_user_model, "collab_admin_add")
        creator = django_user_model.objects.create_user(
            username="collab_creator"
        )
        editor = self._superuser(django_user_model, "collab_editor")
        intruder = django_user_model.objects.create_user(
            username="collab_intruder"
        )
        type_collaborator = TypesCollaborator.objects.create(
            name="Tipo Para Colaborador"
        )
        client.force_login(user)

        payload = {
            "condominium": str(_condo.pk),
            "name": "Colaborador Via Admin",
            "cpf": "52998224725",
            "rg": "123456",
            "email": "collab.via.admin@test.local",
            "phone_number": "(11) 99999-9999",
            "type_collaborator": str(type_collaborator.pk),
            "is_active": "on",
            "created_by": str(intruder.pk),
            "updated_by": str(intruder.pk),
            "created_at": "2000-01-01 00:00:00",
            "updated_at": "2000-01-01 00:00:00",
            "_save": "Salvar",
        }
        response = client.post(
            reverse("admin:condominium_collaborator_add"), payload
        )

        assert response.status_code == 302, response.content
        instance = Collaborator.objects.get(
            email="collab.via.admin@test.local"
        )
        assert instance.created_by == user
        assert instance.updated_by == user
        assert instance.created_at.year > 2000
        assert instance.updated_at.year > 2000

        instance.created_by = creator
        instance.save(update_fields=["created_by"])
        original_created_at = instance.created_at
        client.force_login(editor)
        payload.update(
            {
                "name": "Colaborador Via Admin Editado",
                "created_by": str(intruder.pk),
                "updated_by": str(intruder.pk),
                "created_at": "2000-01-01 00:00:00",
                "updated_at": "2000-01-01 00:00:00",
            }
        )
        response = client.post(
            reverse(
                "admin:condominium_collaborator_change",
                args=[instance.pk],
            ),
            payload,
        )

        assert response.status_code == 302, response.content
        instance.refresh_from_db()
        assert instance.name == "Colaborador Via Admin Editado"
        assert instance.created_by == creator
        assert instance.updated_by == editor
        assert instance.created_at == original_created_at
        assert instance.updated_at.year > 2000

    def test_add_pages_render_auditoria_tabs_and_existing_validation(
        self, client, django_user_model
    ):
        user = self._superuser(django_user_model, "condominium_render")
        client.force_login(user)

        for url_name, labels in (
            (
                "admin:condominium_typescollaborator_add",
                ("Principal", "Auditoria"),
            ),
            (
                "admin:condominium_collaborator_add",
                ("Receita Federal", "Antecedentes", "Auditoria"),
            ),
        ):
            response = client.get(reverse(url_name))
            assert response.status_code == 200
            content = response.content.decode()
            for label in labels:
                assert label in content
            assert "Usuário que criou o registro" in content
            assert "Usuário de atualização" in content
            assert "Criado em" in content
            assert "Atualizado em" in content

        response = client.get(
            reverse("admin:condominium_collaborator_add")
        )
        content = response.content.decode()
        nav = content.split('id="jazzy-tabs"', 1)[1].split("</ul>", 1)[0]
        assert nav.index("Receita Federal") < nav.index("Antecedentes")
        assert nav.index("Antecedentes") < nav.index("Auditoria")

    def test_non_staff_user_cannot_access_new_admin_pages(
        self, client, django_user_model
    ):
        user = django_user_model.objects.create_user(
            username="condominium_non_staff", password="x"
        )
        client.force_login(user)

        for url_name in (
            "admin:condominium_typescollaborator_add",
            "admin:condominium_collaborator_add",
        ):
            response = client.get(reverse(url_name))
            assert response.status_code == 302
            assert reverse("admin:login") in response["Location"]


class TestCondominiumCollaboratorAuditMigration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.migration = importlib.import_module(
            "domains.condominium.migrations."
            "0040_condominium_collaborator_audit_fields"
        )
        self.operations = self.migration.Migration.operations

    def test_dependencies(self):
        dependencies = self.migration.Migration.dependencies
        assert (
            "condominium",
            "0039_condominium_file_audit_fields",
        ) in dependencies
        user_app_label = get_user_model()._meta.app_label
        assert any(
            dependency[0] == user_app_label
            for dependency in dependencies
        )

    def test_adds_only_the_four_audit_foreign_keys(self):
        add_operations = [
            operation
            for operation in self.operations
            if isinstance(operation, migrations.AddField)
        ]
        assert len(add_operations) == 4
        added_fields = {
            (operation.model_name, operation.name)
            for operation in add_operations
        }
        assert added_fields == {
            ("typescollaborator", "created_by"),
            ("typescollaborator", "updated_by"),
            ("collaborator", "created_by"),
            ("collaborator", "updated_by"),
        }

        for operation in add_operations:
            field = operation.field
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.remote_field.on_delete is SET_NULL
            assert field.remote_field.model == "auth.User"

    def test_timestamp_alterations_preserve_type_nullability_and_behavior(self):
        alter_operations = [
            operation
            for operation in self.operations
            if isinstance(operation, migrations.AlterField)
        ]
        assert len(alter_operations) == 4
        altered_fields = {
            (operation.model_name, operation.name): operation.field
            for operation in alter_operations
        }
        assert set(altered_fields) == {
            ("typescollaborator", "created_at"),
            ("typescollaborator", "updated_at"),
            ("collaborator", "created_at"),
            ("collaborator", "updated_at"),
        }
        for (model_name, field_name), field in altered_fields.items():
            assert isinstance(field, django_models.DateTimeField)
            if field_name == "created_at":
                assert field.auto_now_add is True
            else:
                assert field.auto_now is True
            if model_name == "typescollaborator":
                assert field.null is True
            else:
                assert field.null is False

    def test_migration_has_no_data_operations(self):
        operation_names = {
            operation.__class__.__name__
            for operation in self.operations
        }
        assert operation_names <= {"AddField", "AlterField"}
        assert "RunPython" not in operation_names
        assert "RunSQL" not in operation_names
