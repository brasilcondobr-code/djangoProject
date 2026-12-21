import importlib

import pytest
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import migrations, models as django_models
from django.db.models.deletion import SET_NULL
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from domains.parameters import models as parameter_models
from domains.parameters.admin import (
    AUDIT_FIELDS,
    ParameterAuditAdminMixin,
)

GROUP_A_MODEL_NAMES = [
    'TypesCondominium',
    'StructionCondominium',
    'States',
    'Addresses',
    'MeterType',
    'AssetCategory',
    'AssetStateCondition',
    'AssetMaintenanceFrequency',
    'AssetBrand',
    'AssetStatus',
    'AssetType',
    'BankAccountType',
    'Chartofaccountstype',
    'Accountingclasstypes',
    'ChartofaccountsMaingroup',
    'ChartofaccountsSubgroup',
    'ChartofaccountsStatus',
    'AssemblyStatus',
    'TopicOption',
    'CategoryPhone',
]

GROUP_B_MODEL_NAMES = [
    'TypesVisitorRestrictions',
    'ResidentType',
    'DocumentType',
    'InfractionsType',
]

GROUP_C_MODEL_NAMES = ['VotingType']

GROUP_D_MODEL_NAMES = [
    'ConciergeServiceCategory',
    'TypesOfRental',
    'TypesOfMaintenanceReservations',
    'FundFinancial',
    'FinancialTransaction',
]

ALL_MODEL_NAMES = (
    GROUP_A_MODEL_NAMES
    + GROUP_B_MODEL_NAMES
    + GROUP_C_MODEL_NAMES
    + GROUP_D_MODEL_NAMES
)


def _model(name):
    return getattr(parameter_models, name)


def _model_admin(name):
    return admin.site._registry[_model(name)]


def test_all_30_models_are_covered():
    assert len(ALL_MODEL_NAMES) == 30
    assert len(set(ALL_MODEL_NAMES)) == 30


@pytest.mark.parametrize('model_name', ALL_MODEL_NAMES)
def test_audit_foreign_keys_configuration(model_name):
    model = _model(model_name)
    user_model = get_user_model()

    for field_name, verbose_name in (
        ('created_by', 'Usuário que criou o registro'),
        ('updated_by', 'Usuário de atualização'),
    ):
        field = model._meta.get_field(field_name)
        assert isinstance(field, django_models.ForeignKey)
        assert field.remote_field.model == user_model
        assert field.remote_field.on_delete is SET_NULL
        assert field.null is True
        assert field.blank is True
        assert field.editable is False
        assert field.verbose_name == verbose_name


@pytest.mark.parametrize('model_name', ALL_MODEL_NAMES)
def test_audit_timestamp_fields_configuration(model_name):
    model = _model(model_name)
    created_at = model._meta.get_field('created_at')
    updated_at = model._meta.get_field('updated_at')

    assert isinstance(created_at, django_models.DateTimeField)
    assert isinstance(updated_at, django_models.DateTimeField)
    assert created_at.auto_now_add is True
    assert updated_at.auto_now is True


@pytest.mark.parametrize('model_name', ALL_MODEL_NAMES)
def test_audit_fields_are_not_duplicated(model_name):
    field_names = [field.name for field in _model(model_name)._meta.fields]

    for field_name in AUDIT_FIELDS:
        assert field_names.count(field_name) == 1


@pytest.mark.parametrize('model_name', ALL_MODEL_NAMES)
def test_admin_uses_audit_mixin_and_auditoria_tab(model_name):
    model = _model(model_name)
    model_admin = _model_admin(model_name)

    assert admin.site.is_registered(model)
    assert isinstance(model_admin, ParameterAuditAdminMixin)
    assert model_admin.readonly_fields == AUDIT_FIELDS
    assert getattr(model_admin.save_model, '__func__') is (
        ParameterAuditAdminMixin.save_model
    )

    fieldsets = dict(model_admin.fieldsets)
    assert 'Dados principais' in fieldsets
    assert 'Auditoria' in fieldsets
    assert fieldsets['Auditoria']['fields'] == AUDIT_FIELDS

    other_fields = []
    for name, options in model_admin.fieldsets:
        if name != 'Auditoria':
            other_fields.extend(options['fields'])
    for audit_field in AUDIT_FIELDS:
        assert audit_field not in other_fields


@pytest.mark.parametrize('model_name', ALL_MODEL_NAMES)
def test_admin_fieldsets_include_all_non_audit_model_fields(model_name):
    model = _model(model_name)
    model_admin = _model_admin(model_name)
    expected_fields = {
        field.name
        for field in model._meta.fields
        if field.name != 'id' and field.name not in AUDIT_FIELDS
    }
    admin_fields = set()
    for name, options in model_admin.fieldsets:
        if name != 'Auditoria':
            admin_fields.update(options['fields'])

    assert admin_fields == expected_fields


@pytest.mark.parametrize('model_name', GROUP_D_MODEL_NAMES)
def test_group_d_auditoria_keeps_only_existing_timestamps_plus_users(
    model_name,
):
    model_admin = _model_admin(model_name)
    fieldsets = dict(model_admin.fieldsets)

    assert fieldsets['Auditoria']['fields'] == AUDIT_FIELDS
    assert fieldsets['Auditoria'].get('classes') == ('collapse',)


def test_types_of_rental_preserves_limites_tab():
    names = [name for name, _ in _model_admin('TypesOfRental').fieldsets]
    assert names == ['Dados principais', 'Limites', 'Auditoria']


def test_addresses_active_is_immediately_after_country():
    fields = dict(_model_admin('Addresses').fieldsets)['Dados principais'][
        'fields'
    ]

    assert fields[fields.index('country') + 1] == 'is_active'


@pytest.mark.django_db
@pytest.mark.parametrize(
    'model_name,attrs,update_attrs',
    [
        ('CategoryPhone', {'name': 'Auditoria Telefone'}, {'name': 'Outro'}),
        (
            'ResidentType',
            {'description': 'Auditoria Morador'},
            {'description': 'Outro Morador'},
        ),
        (
            'DocumentType',
            {'description': 'Auditoria Documento'},
            {'description': 'Outro Documento'},
        ),
        (
            'InfractionsType',
            {'description': 'Auditoria Infração'},
            {'description': 'Outra Infração'},
        ),
    ],
)
def test_new_timestamp_fields_are_automatic(
    model_name, attrs, update_attrs
):
    model = _model(model_name)
    instance = model.objects.create(**attrs)

    assert instance.created_at is not None
    assert instance.updated_at is not None
    original_created_at = instance.created_at
    original_updated_at = instance.updated_at

    for field_name, value in update_attrs.items():
        setattr(instance, field_name, value)
    instance.save()
    instance.refresh_from_db()

    assert instance.created_at == original_created_at
    assert instance.updated_at >= original_updated_at


@pytest.mark.django_db
@pytest.mark.parametrize(
    'model_name,attrs',
    [
        ('TypesCondominium', {'name': 'Tipo Auditoria'}),
        ('ResidentType', {'description': 'Morador Auditoria'}),
        ('VotingType', {'description': 'Votação Auditoria'}),
        ('ConciergeServiceCategory', {'description': 'Portaria Auditoria'}),
    ],
)
def test_save_model_sets_and_preserves_authorship(
    model_name, attrs, django_user_model
):
    factory = RequestFactory()
    creator = django_user_model.objects.create_user(
        username=f'creator-{model_name.lower()}',
    )
    editor = django_user_model.objects.create_user(
        username=f'editor-{model_name.lower()}',
    )
    request = factory.post('/admin/')
    request.user = creator

    model = _model(model_name)
    instance = model(**attrs)
    model_admin = _model_admin(model_name)
    model_admin.save_model(request, instance, form=None, change=False)

    instance.refresh_from_db()
    assert instance.created_by == creator
    assert instance.updated_by == creator

    request.user = editor
    model_admin.save_model(request, instance, form=None, change=True)

    instance.refresh_from_db()
    assert instance.created_by == creator
    assert instance.updated_by == editor


@pytest.mark.django_db
def test_admin_add_ignores_client_audit_values(
    client, django_user_model
):
    user = django_user_model.objects.create_superuser(
        username='audit_admin_add',
        email='audit_admin_add@test.local',
        password='x',
    )
    intruder = django_user_model.objects.create_user(
        username='audit_intruder_add',
    )
    client.force_login(user)

    response = client.post(
        reverse('admin:parameters_typescondominium_add'),
        {
            'name': 'Tipo Criado pelo Admin',
            'is_active': 'on',
            'created_by': str(intruder.pk),
            'updated_by': str(intruder.pk),
            '_save': 'Salvar',
        },
    )

    assert response.status_code == 302
    instance = parameter_models.TypesCondominium.objects.get(
        name='Tipo Criado pelo Admin'
    )
    assert instance.created_by == user
    assert instance.updated_by == user


@pytest.mark.django_db
def test_admin_change_preserves_creator_and_updates_editor(
    client, django_user_model
):
    creator = django_user_model.objects.create_user(
        username='audit_creator_change',
    )
    editor = django_user_model.objects.create_superuser(
        username='audit_editor_change',
        email='audit_editor_change@test.local',
        password='x',
    )
    intruder = django_user_model.objects.create_user(
        username='audit_intruder_change',
    )
    instance = parameter_models.TypesCondominium.objects.create(
        name='Tipo Original',
        created_by=creator,
        updated_by=creator,
    )
    client.force_login(editor)

    response = client.post(
        reverse(
            'admin:parameters_typescondominium_change',
            args=[instance.pk],
        ),
        {
            'name': 'Tipo Editado',
            'is_active': 'on',
            'created_by': str(intruder.pk),
            'updated_by': str(intruder.pk),
            '_save': 'Salvar',
        },
    )

    assert response.status_code == 302
    instance.refresh_from_db()
    assert instance.name == 'Tipo Editado'
    assert instance.created_by == creator
    assert instance.updated_by == editor


@pytest.mark.django_db
@pytest.mark.parametrize(
    'model_name,create_url_name,update_url_name,create_data,update_data',
    [
        (
            'DocumentType',
            'document-type-create',
            'document-type-update',
            {'description': 'Documento Via View', 'is_active': 'on'},
            {'description': 'Documento Via View Editado', 'is_active': 'on'},
        ),
        (
            'InfractionsType',
            'infractions-type-create',
            'infractions-type-update',
            {
                'description': 'Infração Via View',
                'infraction_type': 'A',
                'is_active': 'on',
            },
            {
                'description': 'Infração Via View Editada',
                'infraction_type': 'M',
                'is_active': 'on',
            },
        ),
    ],
)
def test_parameter_crud_views_set_and_preserve_audit_fields(
    model_name,
    create_url_name,
    update_url_name,
    create_data,
    update_data,
    client,
    django_user_model,
):
    creator = django_user_model.objects.create_user(
        username=f'view_creator_{model_name.lower()}',
    )
    editor = django_user_model.objects.create_user(
        username=f'view_editor_{model_name.lower()}',
    )
    intruder = django_user_model.objects.create_user(
        username=f'view_intruder_{model_name.lower()}',
    )
    client.force_login(creator)

    response = client.post(
        reverse(create_url_name),
        {
            **create_data,
            'created_by': str(intruder.pk),
            'updated_by': str(intruder.pk),
        },
    )

    assert response.status_code == 302
    model = _model(model_name)
    instance = model.objects.get(description=create_data['description'])
    assert instance.created_by == creator
    assert instance.updated_by == creator

    client.force_login(editor)
    response = client.post(
        reverse(update_url_name, args=[instance.pk]),
        {
            **update_data,
            'created_by': str(intruder.pk),
            'updated_by': str(intruder.pk),
        },
    )

    assert response.status_code == 302
    instance.refresh_from_db()
    assert instance.description == update_data['description']
    assert instance.created_by == creator
    assert instance.updated_by == editor


@pytest.mark.django_db
def test_admin_pages_render_auditoria_tab(client, django_user_model):
    user = django_user_model.objects.create_superuser(
        username='audit_render',
        email='audit_render@test.local',
        password='x',
    )
    client.force_login(user)

    for model_name in (
        'typescondominium',
        'addresses',
        'residenttype',
        'votingtype',
        'conciergeservicecategory',
    ):
        response = client.get(
            reverse(f'admin:parameters_{model_name}_add')
        )
        assert response.status_code == 200
        content = response.content.decode()
        assert 'Dados principais' in content
        assert 'Auditoria' in content
        assert 'Usuário que criou o registro' in content
        assert 'Usuário de atualização' in content


class TestParametersAuditMigration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.migration = importlib.import_module(
            'domains.parameters.migrations.'
            '0041_parameter_audit_fields'
        )
        self.operations = [
            operation
            for operation in self.migration.Migration.operations
            if isinstance(operation, migrations.AddField)
        ]

    def test_dependencies(self):
        dependencies = self.migration.Migration.dependencies
        assert ('parameters', '0040_financialtransaction') in dependencies
        assert any(dependency[0] == 'auth' for dependency in dependencies)

    def test_adds_audit_fields_for_all_30_models(self):
        added_users = {
            operation.model_name
            for operation in self.operations
            if operation.name in ('created_by', 'updated_by')
        }
        expected_models = {
            _model(name)._meta.model_name for name in ALL_MODEL_NAMES
        }

        assert added_users == expected_models
        assert len(self.operations) == 68

    def test_user_foreign_keys_use_set_null(self):
        user_operations = [
            operation
            for operation in self.operations
            if operation.name in ('created_by', 'updated_by')
        ]
        assert len(user_operations) == 60
        for operation in user_operations:
            field = operation.field
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.remote_field.on_delete is SET_NULL

    def test_new_timestamps_use_safe_one_off_default(self):
        timestamp_operations = [
            operation
            for operation in self.operations
            if operation.name in ('created_at', 'updated_at')
        ]
        assert len(timestamp_operations) == 8
        assert {
            operation.model_name for operation in timestamp_operations
        } == {
            'categoryphone',
            'documenttype',
            'infractionstype',
            'residenttype',
        }
        for operation in timestamp_operations:
            assert operation.preserve_default is False
            assert operation.field.null is False
            assert operation.field.default is timezone.now

    def test_migration_has_no_data_operations(self):
        operation_names = {
            operation.__class__.__name__
            for operation in self.migration.Migration.operations
        }
        assert 'RunPython' not in operation_names
        assert 'RunSQL' not in operation_names
