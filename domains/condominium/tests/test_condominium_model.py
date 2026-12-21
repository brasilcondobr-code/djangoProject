import pytest
from django.db import models

from domains.condominium.models import Condominium


@pytest.mark.django_db
class TestCondominiumDocumentField:

    def test_file_field_configuration(self):
        field = Condominium._meta.get_field("file")

        assert isinstance(field, models.FileField)
        assert field.upload_to == "administrative/documents/"
        assert field.null is False
        assert field.blank is False
        assert field.verbose_name == "Logotipo"
        assert [validator.__name__ for validator in field.validators] == [
            "validate_document_extension",
            "validate_document_size",
            "validate_document_dimensions",
        ]

    def test_audit_user_fields_configuration(self):
        created_by = Condominium._meta.get_field("created_by")
        updated_by = Condominium._meta.get_field("updated_by")

        for field, related_name, verbose_name in (
            (
                created_by,
                "created_condominiums",
                "Usuário que criou o registro",
            ),
            (
                updated_by,
                "updated_condominiums",
                "Usuário de atualização",
            ),
        ):
            assert isinstance(field, models.ForeignKey)
            assert field.remote_field.on_delete is models.CASCADE
            assert field.remote_field.related_name == related_name
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.verbose_name == verbose_name

    def test_audit_timestamp_fields_configuration(self):
        created_at = Condominium._meta.get_field("created_at")
        updated_at = Condominium._meta.get_field("updated_at")

        assert created_at.auto_now_add is True
        assert created_at.verbose_name == "Criado em"
        assert updated_at.auto_now is True
        assert updated_at.verbose_name == "Atualizado em"
