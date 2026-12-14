import importlib

import pytest

migration_module = importlib.import_module(
    "domains.financial.migrations.0006_cash_ledger_fields"
)


class _FakeManager:
    def __init__(self, has_records):
        self._has_records = has_records

    def exists(self):
        return self._has_records


class _FakeModel:
    def __init__(self, has_records):
        self.objects = _FakeManager(has_records)


class _FakeApps:
    def __init__(self, cash_records=False):
        self._model = _FakeModel(cash_records)

    def get_model(self, app_label, model_name):
        assert app_label == "financial"
        assert model_name == "Cash"
        return self._model


class TestCashMigrationGuard:

    def test_aborts_when_cash_has_records(self):
        with pytest.raises(RuntimeError) as excinfo:
            migration_module.ensure_cash_table_is_empty(
                _FakeApps(cash_records=True), None
            )

        assert "financial_cash" in str(excinfo.value)
        assert "preservar os dados" in str(excinfo.value)

    def test_proceeds_when_cash_is_empty(self):
        assert (
            migration_module.ensure_cash_table_is_empty(
                _FakeApps(), None
            )
            is None
        )

    def test_reverse_is_noop(self):
        from django.db import migrations

        assert (
            migration_module.Migration.operations[0].reverse_code
            == migrations.RunPython.noop
        )
