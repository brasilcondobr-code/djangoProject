import importlib

import pytest
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import migrations, models as django_models
from django.db.models.deletion import SET_NULL
from django.test import RequestFactory
from django.urls import reverse

from domains.personalities.admin import (
    AUDIT_FIELDS,
    PersonalityAuditAdminMixin,
)
from domains.personalities.forms import BusinessSectorForm, EntityForm
from domains.personalities.models import BusinessSector, Entity

MODEL_CONFIGS = (
    (
        BusinessSector,
        ('created_personalities_businesssectors',
         'updated_personalities_businesssectors'),
    ),
    (
        Entity,
        ('created_personalities_entities',
         'updated_personalities_entities'),
    ),
)


@pytest.mark.parametrize('model,related_names', MODEL_CONFIGS)
def test_audit_foreign_keys_configuration(model, related_names):
    user_model = get_user_model()

    for field_name, verbose_name, related_name in (
        (
            'created_by',
            'Usuário que criou o registro',
            related_names[0],
        ),
        ('updated_by', 'Usuário de atualização', related_names[1]),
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


@pytest.mark.parametrize('model,related_names', MODEL_CONFIGS)
def test_audit_fields_are_not_duplicated(model, related_names):
    field_names = [field.name for field in model._meta.fields]

    for field_name in AUDIT_FIELDS:
        assert field_names.count(field_name) == 1


@pytest.mark.parametrize('model,related_names', MODEL_CONFIGS)
def test_audit_timestamps_are_automatic(model, related_names):
    created_at = model._meta.get_field('created_at')
    updated_at = model._meta.get_field('updated_at')

    assert isinstance(created_at, django_models.DateTimeField)
    assert isinstance(updated_at, django_models.DateTimeField)
    assert created_at.auto_now_add is True
    assert updated_at.auto_now is True


@pytest.mark.django_db
def test_businesssector_timestamps_are_automatic():
    sector = BusinessSector.objects.create(description='Timestamps Setor')
    original_created_at = sector.created_at
    original_updated_at = sector.updated_at

    assert original_created_at is not None
    assert original_updated_at is not None

    sector.description = 'Timestamps Setor Editado'
    sector.save()
    sector.refresh_from_db()

    assert sector.created_at == original_created_at
    assert sector.updated_at >= original_updated_at


@pytest.mark.django_db
def test_entity_timestamps_are_automatic():
    entity = Entity.objects.create(
        code='TIMESTAMP-001',
        kind='PF',
        name='Entidade Timestamps',
        cpf_cnpj='52998224725',
        rg_ie='123456',
        email='timestamps@test.local',
        phone='(11) 99999-9999',
    )
    original_created_at = entity.created_at
    original_updated_at = entity.updated_at

    assert original_created_at is not None
    assert original_updated_at is not None

    entity.name = 'Entidade Timestamps Editada'
    entity.save()
    entity.refresh_from_db()

    assert entity.created_at == original_created_at
    assert entity.updated_at >= original_updated_at


@pytest.mark.parametrize(
    'form_class,forbidden_fields',
    [
        (
            BusinessSectorForm,
            (
                'created_by',
                'updated_by',
                'created_at',
                'updated_at',
            ),
        ),
        (
            EntityForm,
            (
                'created_by',
                'updated_by',
                'created_at',
                'updated_at',
            ),
        ),
    ],
)
def test_forms_do_not_expose_audit_fields(form_class, forbidden_fields):
    fields = form_class().fields

    for field_name in forbidden_fields:
        assert field_name not in fields


class TestPersonalitiesAuditAdminConfiguration:

    def test_businesssector_admin_configuration(self):
        model_admin = admin.site._registry[BusinessSector]

        assert admin.site.is_registered(BusinessSector)
        assert isinstance(model_admin, PersonalityAuditAdminMixin)
        assert model_admin.readonly_fields == AUDIT_FIELDS
        assert getattr(model_admin.save_model, '__func__') is (
            PersonalityAuditAdminMixin.save_model
        )

        names = [name for name, _ in model_admin.fieldsets]
        assert names == [None, 'Auditoria']

        fieldsets = dict(model_admin.fieldsets)
        assert fieldsets[None]['fields'] == ('description', 'is_active')
        assert fieldsets['Auditoria']['fields'] == AUDIT_FIELDS
        for audit_field in AUDIT_FIELDS:
            assert audit_field not in fieldsets[None]['fields']

    def test_entity_admin_configuration(self):
        model_admin = admin.site._registry[Entity]

        assert admin.site.is_registered(Entity)
        assert isinstance(model_admin, PersonalityAuditAdminMixin)
        assert getattr(model_admin.save_model, '__func__') is (
            PersonalityAuditAdminMixin.save_model
        )

        names = [name for name, _ in model_admin.fieldsets]
        assert names == [None, 'Receita Federal', 'Auditoria']

        fieldsets = dict(model_admin.fieldsets)
        assert fieldsets[None]['fields'] == (
            'code',
            'kind',
            'business_sector',
            'name',
            'trade_name',
            'cpf_cnpj',
            'rg_ie',
            'municipal_registration',
            'date_of_birth_opening',
            'sex',
            'email',
            'phone',
            'address',
            'observations',
            'is_active',
        )
        assert fieldsets['Receita Federal']['fields'] == (
            'situation',
            'regular',
            'death',
            'api_status',
            'retorno_api',
            'date_time_appointment',
        )
        assert fieldsets['Auditoria']['fields'] == AUDIT_FIELDS
        assert model_admin.readonly_fields == AUDIT_FIELDS + (
            'api_status',
            'retorno_api',
            'date_time_appointment',
        )
        for fieldset_name in (None, 'Receita Federal'):
            for audit_field in AUDIT_FIELDS:
                assert audit_field not in fieldsets[fieldset_name]['fields']


@pytest.mark.django_db
class TestPersonalitiesAuditAdminPersistence:

    def _request(self, user):
        request = RequestFactory().post('/admin/')
        request.user = user
        return request

    @pytest.mark.parametrize(
        'model,create_kwargs,update_kwargs',
        [
            (
                BusinessSector,
                {'description': 'Setor Auditoria'},
                {'description': 'Setor Auditoria Editado'},
            ),
            (
                Entity,
                {
                    'code': 'AUDIT-001',
                    'kind': 'PF',
                    'name': 'Entidade Auditoria',
                    'cpf_cnpj': '52998224725',
                    'rg_ie': '123456',
                    'email': 'entidade.auditoria@test.local',
                    'phone': '(11) 99999-9999',
                },
                {'name': 'Entidade Auditoria Editada'},
            ),
        ],
    )
    def test_save_model_sets_and_preserves_authorship(
        self,
        model,
        create_kwargs,
        update_kwargs,
        django_user_model,
    ):
        creator = django_user_model.objects.create_user(
            username=f'creator-{model._meta.model_name}',
        )
        editor = django_user_model.objects.create_user(
            username=f'editor-{model._meta.model_name}',
        )
        model_admin = admin.site._registry[model]
        instance = model(**create_kwargs)

        model_admin.save_model(
            self._request(creator),
            instance,
            form=None,
            change=False,
        )
        instance.refresh_from_db()
        assert instance.created_by == creator
        assert instance.updated_by == creator

        for field_name, value in update_kwargs.items():
            setattr(instance, field_name, value)
        model_admin.save_model(
            self._request(editor),
            instance,
            form=None,
            change=True,
        )
        instance.refresh_from_db()
        assert instance.created_by == creator
        assert instance.updated_by == editor


@pytest.mark.django_db
class TestPersonalitiesAuditAdminPages:

    def _superuser(self, django_user_model, username):
        return django_user_model.objects.create_superuser(
            username=username,
            email=f'{username}@test.local',
            password='x',
        )

    def test_businesssector_add_ignores_client_audit_values(
        self,
        client,
        django_user_model,
    ):
        user = self._superuser(django_user_model, 'sector_admin_add')
        intruder = django_user_model.objects.create_user(
            username='sector_intruder_add',
        )
        client.force_login(user)

        response = client.post(
            reverse('admin:personalities_businesssector_add'),
            {
                'description': 'Setor Criado pelo Admin',
                'is_active': 'on',
                'created_by': str(intruder.pk),
                'updated_by': str(intruder.pk),
                'created_at': '2000-01-01 00:00:00',
                'updated_at': '2000-01-01 00:00:00',
                '_save': 'Salvar',
            },
        )

        assert response.status_code == 302
        sector = BusinessSector.objects.get(
            description='Setor Criado pelo Admin'
        )
        assert sector.created_by == user
        assert sector.updated_by == user
        assert sector.created_at is not None
        assert sector.updated_at is not None
        assert sector.created_at.year > 2000
        assert sector.updated_at.year > 2000

    def test_businesssector_change_preserves_creator_and_updates_editor(
        self,
        client,
        django_user_model,
    ):
        creator = django_user_model.objects.create_user(
            username='sector_creator_change',
        )
        editor = self._superuser(
            django_user_model, 'sector_editor_change'
        )
        intruder = django_user_model.objects.create_user(
            username='sector_intruder_change',
        )
        sector = BusinessSector.objects.create(
            description='Setor Original',
            created_by=creator,
            updated_by=creator,
        )
        original_created_at = sector.created_at
        client.force_login(editor)

        response = client.post(
            reverse(
                'admin:personalities_businesssector_change',
                args=[sector.pk],
            ),
            {
                'description': 'Setor Editado',
                'is_active': 'on',
                'created_by': str(intruder.pk),
                'updated_by': str(intruder.pk),
                'created_at': '2000-01-01 00:00:00',
                'updated_at': '2000-01-01 00:00:00',
                '_save': 'Salvar',
            },
        )

        assert response.status_code == 302
        sector.refresh_from_db()
        assert sector.description == 'Setor Editado'
        assert sector.created_by == creator
        assert sector.updated_by == editor
        assert sector.created_at == original_created_at
        assert sector.updated_at.year > 2000

    def test_entity_add_ignores_client_audit_values(
        self,
        client,
        django_user_model,
        monkeypatch,
    ):
        monkeypatch.setattr(
            'domains.personalities.forms.consult_cpf',
            lambda cpf: None,
        )
        user = self._superuser(django_user_model, 'entity_admin_add')
        intruder = django_user_model.objects.create_user(
            username='entity_intruder_add',
        )
        client.force_login(user)

        response = client.post(
            reverse('admin:personalities_entity_add'),
            {
                'code': 'ENTITY-ADD-001',
                'kind': 'PF',
                'name': 'Entidade Criada pelo Admin',
                'cpf_cnpj': '52998224725',
                'rg_ie': '123456',
                'email': 'entity.add@test.local',
                'phone': '(11) 99999-9999',
                'is_active': 'on',
                'created_by': str(intruder.pk),
                'updated_by': str(intruder.pk),
                'created_at': '2000-01-01 00:00:00',
                'updated_at': '2000-01-01 00:00:00',
                '_save': 'Salvar',
            },
        )

        assert response.status_code == 302, response.content
        entity = Entity.objects.get(code='ENTITY-ADD-001')
        assert entity.created_by == user
        assert entity.updated_by == user
        assert entity.created_at is not None
        assert entity.updated_at is not None
        assert entity.created_at.year > 2000
        assert entity.updated_at.year > 2000

    def test_entity_change_preserves_creator_and_updates_editor(
        self,
        client,
        django_user_model,
        monkeypatch,
    ):
        monkeypatch.setattr(
            'domains.personalities.forms.consult_cpf',
            lambda cpf: None,
        )
        creator = django_user_model.objects.create_user(
            username='entity_creator_change',
        )
        editor = self._superuser(
            django_user_model, 'entity_editor_change'
        )
        intruder = django_user_model.objects.create_user(
            username='entity_intruder_change',
        )
        entity = Entity.objects.create(
            code='ENTITY-CHANGE-001',
            kind='PF',
            name='Entidade Original',
            cpf_cnpj='52998224725',
            rg_ie='123456',
            email='entity.change@test.local',
            phone='(11) 99999-9999',
            situation='Regular',
            created_by=creator,
            updated_by=creator,
        )
        original_created_at = entity.created_at
        client.force_login(editor)

        response = client.post(
            reverse(
                'admin:personalities_entity_change',
                args=[entity.pk],
            ),
            {
                'code': 'ENTITY-CHANGE-001',
                'kind': 'PF',
                'name': 'Entidade Editada',
                'cpf_cnpj': '52998224725',
                'rg_ie': '123456',
                'email': 'entity.change@test.local',
                'phone': '(11) 99999-9999',
                'is_active': 'on',
                'created_by': str(intruder.pk),
                'updated_by': str(intruder.pk),
                'created_at': '2000-01-01 00:00:00',
                'updated_at': '2000-01-01 00:00:00',
                '_save': 'Salvar',
            },
        )

        assert response.status_code == 302, response.content
        entity.refresh_from_db()
        assert entity.name == 'Entidade Editada'
        assert entity.created_by == creator
        assert entity.updated_by == editor
        assert entity.created_at == original_created_at
        assert entity.updated_at.year > 2000

    def test_add_pages_render_auditoria_tab_and_readonly_fields(
        self,
        client,
        django_user_model,
    ):
        user = self._superuser(django_user_model, 'personalities_render')
        client.force_login(user)

        for url_name, created_label, updated_label in (
            (
                'admin:personalities_businesssector_add',
                'Data de Criação',
                'Data de Atualização',
            ),
            (
                'admin:personalities_entity_add',
                'Criado em',
                'Atualizado em',
            ),
        ):
            response = client.get(reverse(url_name))
            assert response.status_code == 200
            content = response.content.decode()
            assert 'Auditoria' in content
            assert 'Usuário que criou o registro' in content
            assert 'Usuário de atualização' in content
            assert created_label in content
            assert updated_label in content

    def test_entity_auditoria_tab_is_after_receita_federal(
        self,
        client,
        django_user_model,
    ):
        user = self._superuser(django_user_model, 'personalities_tabs')
        client.force_login(user)

        response = client.get(
            reverse('admin:personalities_entity_add')
        )

        assert response.status_code == 200
        content = response.content.decode()
        nav = content.split('id="jazzy-tabs"', 1)[1].split('</ul>', 1)[0]
        assert nav.index('Receita Federal') < nav.index('Auditoria')

    def test_businesssector_auditoria_tab_appears_in_form(
        self,
        client,
        django_user_model,
    ):
        user = self._superuser(
            django_user_model, 'personalities_sector_tabs'
        )
        client.force_login(user)

        response = client.get(
            reverse('admin:personalities_businesssector_add')
        )

        assert response.status_code == 200
        content = response.content.decode()
        nav = content.split('id="jazzy-tabs"', 1)[1].split('</ul>', 1)[0]
        assert 'Auditoria' in nav

    def test_add_validation_is_preserved(
        self,
        client,
        django_user_model,
    ):
        user = self._superuser(
            django_user_model, 'personalities_validation'
        )
        BusinessSector.objects.create(description='Setor Existente')
        client.force_login(user)

        response = client.post(
            reverse('admin:personalities_businesssector_add'),
            {
                'description': 'setor existente',
                'is_active': 'on',
                '_save': 'Salvar',
            },
        )

        assert response.status_code == 200
        form = response.context['adminform'].form
        assert 'description' in form.errors

    def test_non_staff_user_cannot_access_admin_add(
        self,
        client,
        django_user_model,
    ):
        user = django_user_model.objects.create_user(
            username='personalities_non_staff',
            password='x',
        )
        client.force_login(user)

        response = client.get(
            reverse('admin:personalities_businesssector_add')
        )

        assert response.status_code == 302
        assert reverse('admin:login') in response['Location']


class TestPersonalitiesAuditMigration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.migration = importlib.import_module(
            'domains.personalities.migrations.'
            '0012_personalities_audit_fields'
        )
        self.operations = [
            operation
            for operation in self.migration.Migration.operations
            if isinstance(operation, migrations.AddField)
        ]

    def test_dependencies(self):
        dependencies = self.migration.Migration.dependencies
        assert (
            'personalities',
            '0011_alter_businesssector_table_alter_entity_table',
        ) in dependencies
        user_app_label = settings.AUTH_USER_MODEL.split('.')[0]
        assert any(
            dependency[0] == user_app_label
            for dependency in dependencies
        )

    def test_adds_only_the_four_audit_foreign_keys(self):
        assert len(self.operations) == 4
        added_fields = {
            (operation.model_name, operation.name)
            for operation in self.operations
        }
        assert added_fields == {
            ('businesssector', 'created_by'),
            ('businesssector', 'updated_by'),
            ('entity', 'created_by'),
            ('entity', 'updated_by'),
        }

    def test_user_foreign_keys_use_safe_configuration(self):
        for operation in self.operations:
            field = operation.field
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.remote_field.on_delete is SET_NULL
            assert field.remote_field.model == settings.AUTH_USER_MODEL

    def test_migration_has_no_data_or_timestamp_operations(self):
        operation_names = {
            operation.__class__.__name__
            for operation in self.migration.Migration.operations
        }
        assert operation_names == {'AddField'}
        assert all(
            operation.name in ('created_by', 'updated_by')
            for operation in self.operations
        )
