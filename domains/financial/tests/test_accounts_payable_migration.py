import importlib

from django.db import migrations

migration_module = importlib.import_module(
    "domains.financial.migrations.0007_accounts_payable"
)


class TestAccountsPayableMigration:

    def test_depends_on_previous_financial_migration(self):
        assert ("financial", "0006_cash_ledger_fields") in (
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
            "AccountsPayable",
            "AccountsPayablePayment",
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
