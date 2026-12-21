import importlib

from django.db import migrations
from django.db.models.deletion import PROTECT

migration_module = importlib.import_module(
    "domains.financial.migrations."
    "0009_accountsreceivable_accountsreceivableattachment_and_more"
)

composition_migration_module = importlib.import_module(
    "domains.financial.migrations."
    "0017_collection_accountsreceivable"
)


class TestAccountsReceivableMigration:

    def test_depends_on_previous_financial_migration(self):
        assert ("financial", "0008_accountspayableattachment_and_more") in (
            migration_module.Migration.dependencies
        )

    def test_creates_new_models_only(self):
        operations = migration_module.Migration.operations
        create_models = [
            operation
            for operation in operations
            if isinstance(operation, migrations.CreateModel)
        ]

        assert [operation.name for operation in create_models] == [
            "AccountsReceivable",
            "AccountsReceivableAttachment",
            "AccountsReceivableReceipt",
            "AccountsReceivableReceiptAttachment",
        ]
        assert all(
            isinstance(operation, migrations.CreateModel)
            or isinstance(operation, migrations.AddConstraint)
            for operation in operations
        )

    def test_has_no_data_operations(self):
        operations = migration_module.Migration.operations

        assert not any(
            isinstance(operation, (migrations.RunPython, migrations.RunSQL))
            for operation in operations
        )

    def test_attachment_uses_receivable_path(self):
        operations = migration_module.Migration.operations
        attachments = [
            operation
            for operation in operations
            if isinstance(operation, migrations.CreateModel)
            and operation.name
            in (
                "AccountsReceivableAttachment",
                "AccountsReceivableReceiptAttachment",
            )
        ]

        assert len(attachments) == 2
        for operation in attachments:
            upload_to = dict(operation.fields)["file"].upload_to
            assert upload_to == "financial/accountsReceivable/"


class TestAccountsReceivableCompositionMigration:

    def test_depends_on_previous_financial_migration(self):
        assert (
            "financial",
            "0016_alter_collection_cashaccount",
        ) in composition_migration_module.Migration.dependencies

    def test_adds_nullable_protected_relation_without_data_operations(
        self,
    ):
        operations = composition_migration_module.Migration.operations

        assert len(operations) == 1
        operation = operations[0]
        assert isinstance(operation, migrations.AddField)
        assert operation.model_name == "collection"
        assert operation.name == "accountsReceivable"
        field = operation.field
        assert field.null is True
        assert field.blank is True
        assert field.remote_field.on_delete is PROTECT
        assert field.remote_field.related_name == "collections"
        assert field.remote_field.model == (
            "financial.accountsreceivable"
        )
        assert not any(
            isinstance(
                operation,
                (migrations.RunPython, migrations.RunSQL),
            )
            for operation in operations
        )
