from io import BytesIO

import pytest
from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from django.urls import reverse
from PIL import Image

from domains.condominium.admin import CondominiumAdmin
from domains.condominium.forms import CondominiumFormAdmin
from domains.condominium.models import Condominium


def _admin_payload(address, type_condominium, structure, **overrides):
    payload = {
        "code": "COND-ADMIN",
        "name": "Condomínio Admin",
        "cnpj": "11.222.333/0001-81",
        "state_registration": "123",
        "municipal_registration": "456",
        "type_condominium": type_condominium.pk,
        "struction_condominium": structure.pk,
        "address": address.pk,
        "is_active": "on",
        "_save": "Salvar",
    }
    payload.update(overrides)
    return payload


def _image_upload(name="documento.png", size=(100, 100)):
    buffer = BytesIO()
    Image.new("RGB", size, "white").save(buffer, format="PNG")
    return SimpleUploadedFile(
        name, buffer.getvalue(), content_type="image/png"
    )


@pytest.mark.django_db
class TestCondominiumAuditAdminConfiguration:

    def setup_method(self):
        self.model_admin = CondominiumAdmin(Condominium, admin.site)

    def test_uses_custom_condominium_form(self):
        assert self.model_admin.form is CondominiumFormAdmin

    def test_fieldsets_have_principal_and_auditoria(self):
        names = [fieldset[0] for fieldset in self.model_admin.fieldsets]

        assert names == ["Principal", "Auditoria"]

    def test_principal_fieldset_contains_file_and_is_active_after_file(self):
        fields = self.model_admin.fieldsets[0][1]["fields"]

        assert "file" in fields
        assert fields.index("is_active") == fields.index("file") + 1
        assert "created_by" not in fields
        assert "updated_by" not in fields
        assert "created_at" not in fields
        assert "updated_at" not in fields

    def test_auditoria_fieldset_has_requested_fields_and_order(self):
        fields = self.model_admin.fieldsets[1][1]["fields"]

        assert fields == (
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        )
        assert "is_active" not in fields

    def test_audit_fields_are_readonly(self):
        assert self.model_admin.readonly_fields == (
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        )

    def test_jazzmin_section_order(self):
        assert self.model_admin.jazzmin_section_order == (
            "Principal",
            "Auditoria",
        )


@pytest.mark.django_db
class TestCondominiumAuditAdminPersistence:

    def _request(self, user):
        request = RequestFactory().post("/admin/")
        request.user = user
        return request

    def test_save_model_sets_created_by_and_updated_by_on_add(
        self, _condo, django_user_model
    ):
        user = django_user_model.objects.create_user(
            username="condo-creator", password="x"
        )
        admin_instance = CondominiumAdmin(Condominium, admin.site)

        admin_instance.save_model(
            self._request(user), _condo, form=None, change=False
        )

        _condo.refresh_from_db()
        assert _condo.created_by == user
        assert _condo.updated_by == user

    def test_save_model_preserves_creator_and_updates_editor(
        self, _condo, django_user_model
    ):
        creator = django_user_model.objects.create_user(
            username="condo-creator", password="x"
        )
        editor = django_user_model.objects.create_user(
            username="condo-editor", password="x"
        )
        _condo.created_by = creator
        _condo.updated_by = creator
        _condo.save()
        admin_instance = CondominiumAdmin(Condominium, admin.site)

        admin_instance.save_model(
            self._request(editor), _condo, form=None, change=True
        )

        _condo.refresh_from_db()
        assert _condo.created_by == creator
        assert _condo.updated_by == editor


@pytest.mark.django_db
class TestCondominiumAuditAdminPages:

    def test_add_page_renders_file_and_auditoria_tab(
        self, client, django_user_model
    ):
        user = django_user_model.objects.create_superuser(
            username="condo-admin",
            email="condo-admin@test.local",
            password="x",
        )
        client.force_login(user)

        response = client.get(
            reverse("admin:condominium_condominium_add")
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert 'name="file"' in content
        assert 'accept=".jpg,.jpeg,.png,.bmp"' in content
        assert "Logotipo" in content
        assert 'name="is_active"' in content
        assert content.index('name="file"') < content.index('name="is_active"')
        assert "Auditoria" in content
        assert "Usuário que criou o registro" in content
        assert "Usuário de atualização" in content
        assert "Criado em" in content
        assert "Atualizado em" in content

    def test_auditoria_tab_is_after_principal(
        self, client, django_user_model
    ):
        user = django_user_model.objects.create_superuser(
            username="condo-admin",
            email="condo-admin@test.local",
            password="x",
        )
        client.force_login(user)

        response = client.get(
            reverse("admin:condominium_condominium_add")
        )

        content = response.content.decode()
        nav = content.split('id="jazzy-tabs"', 1)[1].split("</ul>", 1)[0]
        assert nav.index("Principal") < nav.index("Auditoria")

    def test_add_persists_file_and_audit_users(
        self,
        client,
        django_user_model,
        _condo_address,
        _condo_type,
        _condo_structure,
    ):
        user = django_user_model.objects.create_superuser(
            username="condo-admin",
            email="condo-admin@test.local",
            password="x",
        )
        client.force_login(user)

        response = client.post(
            reverse("admin:condominium_condominium_add"),
            _admin_payload(
                _condo_address,
                _condo_type,
                _condo_structure,
                file=_image_upload(),
            ),
        )

        assert response.status_code == 302, response.content
        condominium = Condominium.objects.get(code="COND-ADMIN")
        assert condominium.created_by == user
        assert condominium.updated_by == user
        assert condominium.file.name.startswith(
            "administrative/documents/"
        )

    def test_add_without_file_is_rejected(
        self,
        client,
        django_user_model,
        _condo_address,
        _condo_type,
        _condo_structure,
    ):
        user = django_user_model.objects.create_superuser(
            username="condo-admin",
            email="condo-admin@test.local",
            password="x",
        )
        client.force_login(user)

        response = client.post(
            reverse("admin:condominium_condominium_add"),
            _admin_payload(
                _condo_address,
                _condo_type,
                _condo_structure,
            ),
        )

        assert response.status_code == 200
        form = response.context["adminform"].form
        assert "file" in form.errors
        assert not Condominium.objects.filter(code="COND-ADMIN").exists()
