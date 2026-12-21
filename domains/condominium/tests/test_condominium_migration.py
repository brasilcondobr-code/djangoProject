import importlib

from django.db import migrations
from django.db.models.deletion import CASCADE

migration_module = importlib.import_module(
    "domains.condominium.migrations."
    "0039_condominium_file_audit_fields"
)


class TestCondominiumFileAuditMigration:

    def test_depends_on_previous_condominium_migration(self):
        assert (
            "condominium",
            "0038_alter_collaborator_name_alter_condominium_is_active_and_more",
        ) in migration_module.Migration.dependencies

    def test_adds_file_and_audit_fields_without_data_operations(self):
        operations = migration_module.Migration.operations
        added_fields = {
            operation.name: operation
            for operation in operations
            if isinstance(operation, migrations.AddField)
        }

        assert set(added_fields) == {
            "file",
            "created_by",
            "updated_by",
        }
        file_field = added_fields["file"].field
        assert file_field.upload_to == "administrative/documents/"
        assert file_field.null is False
        assert file_field.blank is False
        assert added_fields["file"].preserve_default is False
        for name in ("created_by", "updated_by"):
            field = added_fields[name].field
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.remote_field.on_delete is CASCADE
        assert not any(
            isinstance(
                operation,
                (migrations.RunPython, migrations.RunSQL),
            )
            for operation in operations
        )
