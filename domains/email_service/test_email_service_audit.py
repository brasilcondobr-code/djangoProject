import pytest
from django.contrib.admin.sites import AdminSite
from django.db import models
from django.http import HttpRequest
from django.test import Client, RequestFactory
from django.urls import reverse

from domains.email_service.admin import (
    AUDIT_FIELDS,
    ConnectionStatusAdmin,
    EmailServiceAuditAdminMixin,
    SMTPConfigurationAdmin,
    TypesPriorityAdmin,
    TypesProviderAdmin,
    UsageProfilesAdmin,
)
from domains.email_service.models import (
    ConnectionStatus,
    SMTPConfiguration,
    TypesPriority,
    TypesProvider,
    UsageProfiles,
)


AUDIT_MODELS = (
    TypesProvider,
    ConnectionStatus,
    TypesPriority,
    SMTPConfiguration,
    UsageProfiles,
)

AUDIT_MODEL_NAMES = (
    'TypesProvider',
    'ConnectionStatus',
    'TypesPriority',
    'SMTPConfiguration',
    'UsageProfiles',
)

ADMIN_CASES = (
    (
        TypesProviderAdmin,
        TypesProvider,
        ['Principal', 'Auditoria'],
        ('provider', 'is_active'),
    ),
    (
        ConnectionStatusAdmin,
        ConnectionStatus,
        ['Principal', 'Auditoria'],
        ('status', 'description', 'is_active'),
    ),
    (
        TypesPriorityAdmin,
        TypesPriority,
        ['Principal', 'Auditoria'],
        ('priority', 'is_active'),
    ),
    (
        SMTPConfigurationAdmin,
        SMTPConfiguration,
        [
            'Principal',
            'Configuração API',
            'Limites',
            'Testes e Monitoramento',
            'Auditoria',
        ],
        None,
    ),
    (
        UsageProfilesAdmin,
        UsageProfiles,
        ['Principal', 'Auditoria'],
        ('purpose', 'is_active'),
    ),
)

ADMIN_MODEL_NAMES = (
    'TypesProvider',
    'ConnectionStatus',
    'TypesPriority',
    'SMTPConfiguration',
    'UsageProfiles',
)


def _request(user):
    request = HttpRequest()
    request.user = user
    return request


def _create_instance(model_name, suffix='1', is_default=False):
    if model_name == 'TypesProvider':
        return TypesProvider.objects.create(provider=f'SMTP {suffix}')

    if model_name == 'ConnectionStatus':
        return ConnectionStatus.objects.create(
            status=f'Status {suffix}',
            description=f'Descrição {suffix}',
        )

    if model_name == 'TypesPriority':
        return TypesPriority.objects.create(priority=f'Prioridade {suffix}')

    if model_name == 'SMTPConfiguration':
        provider = TypesProvider.objects.create(provider=f'Provedor {suffix}')
        return SMTPConfiguration.objects.create(
            description=f'SMTP {suffix}',
            provider_code=f'smtp_{suffix}',
            provider_type=provider,
            smtp_host='smtp.example.com',
            smtp_port=587,
            is_default=is_default,
        )

    if model_name == 'UsageProfiles':
        return UsageProfiles.objects.create(
            purpose=f'Perfil de uso {suffix}',
        )

    raise AssertionError(f'Modelo não suportado: {model_name}')


def _new_instance(model_name):
    if model_name == 'TypesProvider':
        return TypesProvider(provider='Novo Provedor')

    if model_name == 'ConnectionStatus':
        return ConnectionStatus(status='Novo Status')

    if model_name == 'TypesPriority':
        return TypesPriority(priority='Nova Prioridade')

    if model_name == 'SMTPConfiguration':
        provider = TypesProvider.objects.create(provider='Provedor SMTP')
        return SMTPConfiguration(
            description='Nova Configuração SMTP',
            provider_code='novo_smtp',
            provider_type=provider,
            smtp_host='smtp.example.com',
            smtp_port=587,
        )

    if model_name == 'UsageProfiles':
        return UsageProfiles(purpose='Novo Perfil de Uso')

    raise AssertionError(f'Modelo não suportado: {model_name}')


def _update_attrs(model_name):
    return {
        'TypesProvider': {'provider': 'Provedor Atualizado'},
        'ConnectionStatus': {'status': 'Status Atualizado'},
        'TypesPriority': {'priority': 'Prioridade Atualizada'},
        'SMTPConfiguration': {'smtp_host': 'smtp-updated.example.com'},
        'UsageProfiles': {'purpose': 'Perfil Atualizado'},
    }[model_name]


def _admin_post_data(model_name):
    if model_name == 'TypesProvider':
        return {'provider': 'Provedor via Admin', 'is_active': 'on'}

    if model_name == 'ConnectionStatus':
        return {
            'status': 'Status via Admin',
            'description': 'Descrição via Admin',
            'is_active': 'on',
        }

    if model_name == 'TypesPriority':
        return {'priority': 'Prioridade via Admin', 'is_active': 'on'}

    if model_name == 'SMTPConfiguration':
        provider = TypesProvider.objects.create(
            provider='Provedor SMTP Admin',
        )
        return {
            'description': 'SMTP via Admin',
            'provider_code': 'smtp_admin',
            'provider_type': provider.pk,
            'smtp_host': 'smtp-admin.example.com',
            'smtp_port': '587',
            'use_tls': 'True',
            'use_ssl': 'False',
            'smtp_authentication': 'True',
            'api_supported': 'False',
            'is_active': 'on',
            'validation_attempts': '0',
            'connection_timeout': '30',
        }

    if model_name == 'UsageProfiles':
        return {'purpose': 'Perfil via Admin', 'is_active': 'on'}

    raise AssertionError(f'Modelo não suportado: {model_name}')


def _created_object(model_name):
    if model_name == 'TypesProvider':
        return TypesProvider.objects.get(provider='Provedor via Admin')

    if model_name == 'ConnectionStatus':
        return ConnectionStatus.objects.get(status='Status via Admin')

    if model_name == 'TypesPriority':
        return TypesPriority.objects.get(priority='Prioridade via Admin')

    if model_name == 'SMTPConfiguration':
        return SMTPConfiguration.objects.get(description='SMTP via Admin')

    if model_name == 'UsageProfiles':
        return UsageProfiles.objects.get(purpose='Perfil via Admin')

    raise AssertionError(f'Modelo não suportado: {model_name}')


@pytest.mark.django_db
@pytest.mark.parametrize('model', AUDIT_MODELS)
def test_audit_foreign_keys_follow_project_policy(model):
    user_model = model._meta.apps.get_model('auth', 'User')

    for field_name, verbose_name in (
        ('created_by', 'Usuário que criou o registro'),
        ('updated_by', 'Usuário de atualização'),
    ):
        field = model._meta.get_field(field_name)
        assert isinstance(field, models.ForeignKey)
        assert field.remote_field.model == user_model
        assert field.remote_field.on_delete is models.SET_NULL
        assert field.null is True
        assert field.blank is True
        assert field.editable is False
        assert str(field.verbose_name) == verbose_name
        assert field.remote_field.related_name.startswith(
            'created_email_service_' if field_name == 'created_by'
            else 'updated_email_service_',
        )


@pytest.mark.parametrize('model', AUDIT_MODELS)
def test_audit_fields_are_not_duplicated(model):
    field_names = [field.name for field in model._meta.fields]
    for field_name in AUDIT_FIELDS:
        assert field_names.count(field_name) == 1


@pytest.mark.parametrize('model', AUDIT_MODELS)
def test_timestamps_remain_direct_and_automatic(model):
    local_fields = {field.name: field for field in model._meta.local_fields}
    created_at = local_fields['created_at']
    updated_at = local_fields['updated_at']
    assert isinstance(created_at, models.DateTimeField)
    assert isinstance(updated_at, models.DateTimeField)
    assert created_at.auto_now_add is True
    assert updated_at.auto_now is True


@pytest.mark.django_db
@pytest.mark.parametrize('model_name', AUDIT_MODEL_NAMES)
def test_timestamps_keep_automatic_behavior(model_name):
    instance = _create_instance(model_name)
    original_created_at = instance.created_at
    original_updated_at = instance.updated_at
    assert original_created_at is not None
    assert original_updated_at is not None

    for field_name, value in _update_attrs(model_name).items():
        setattr(instance, field_name, value)
    instance.save()
    instance.refresh_from_db()

    assert instance.created_at == original_created_at
    assert instance.updated_at >= original_updated_at


@pytest.mark.parametrize(
    'admin_cls,model,expected_tabs,principal_fields',
    ADMIN_CASES,
)
def test_admin_tabs_and_auditoria_fields(
    admin_cls, model, expected_tabs, principal_fields,
):
    model_admin = admin_cls(model, AdminSite())
    assert isinstance(model_admin, EmailServiceAuditAdminMixin)
    assert [name for name, _ in model_admin.fieldsets] == expected_tabs
    fieldsets = dict(model_admin.fieldsets)

    assert fieldsets['Auditoria']['fields'] == AUDIT_FIELDS
    assert 'created_by' in model_admin.readonly_fields
    assert 'updated_by' in model_admin.readonly_fields
    assert 'created_at' in model_admin.readonly_fields
    assert 'updated_at' in model_admin.readonly_fields

    if principal_fields is not None:
        assert fieldsets['Principal']['fields'] == principal_fields

    for field_name in AUDIT_FIELDS:
        for name, options in model_admin.fieldsets:
            if name != 'Auditoria':
                assert field_name not in options['fields']


def test_smtp_and_usage_preserve_timestamps_in_auditoria():
    smtp_admin = SMTPConfigurationAdmin(SMTPConfiguration, AdminSite())
    smtp_fieldsets = dict(smtp_admin.fieldsets)
    assert smtp_fieldsets['Auditoria']['fields'] == AUDIT_FIELDS
    assert smtp_fieldsets['Auditoria'].get('classes') == ('collapse',)
    assert smtp_admin.readonly_fields == AUDIT_FIELDS + (
        'last_connection_tested_at',
    )

    usage_admin = UsageProfilesAdmin(UsageProfiles, AdminSite())
    usage_fieldsets = dict(usage_admin.fieldsets)
    assert usage_fieldsets['Auditoria']['fields'] == AUDIT_FIELDS
    assert usage_fieldsets['Auditoria'].get('classes') is None
    assert usage_admin.readonly_fields == AUDIT_FIELDS


@pytest.mark.django_db
@pytest.mark.parametrize(
    'admin_cls,model,expected_tabs,principal_fields',
    ADMIN_CASES,
)
def test_admin_forms_exclude_audit_fields(
    admin_cls, model, expected_tabs, principal_fields, django_user_model,
):
    user = django_user_model.objects.create_user(
        username='form_user', password='teste123',
    )
    request = RequestFactory().get('/admin/')
    request.user = user
    model_admin = admin_cls(model, AdminSite())
    form_cls = model_admin.get_form(request)

    for field_name in AUDIT_FIELDS:
        assert field_name not in form_cls.base_fields


@pytest.mark.django_db
@pytest.mark.parametrize(
    'admin_cls,model_name',
    (
        (TypesProviderAdmin, 'TypesProvider'),
        (ConnectionStatusAdmin, 'ConnectionStatus'),
        (TypesPriorityAdmin, 'TypesPriority'),
        (SMTPConfigurationAdmin, 'SMTPConfiguration'),
        (UsageProfilesAdmin, 'UsageProfiles'),
    ),
)
def test_admin_save_model_sets_and_preserves_authorship(
    admin_cls, model_name, django_user_model,
):
    creator = django_user_model.objects.create_user(
        username=f'creator_{model_name.lower()}', password='teste123',
    )
    editor = django_user_model.objects.create_user(
        username=f'editor_{model_name.lower()}', password='teste123',
    )
    model = next(
        model_cls
        for model_cls in AUDIT_MODELS
        if model_cls.__name__ == model_name
    )
    model_admin = admin_cls(model, AdminSite())
    obj = _new_instance(model_name)

    model_admin.save_model(_request(creator), obj, None, False)
    obj.refresh_from_db()
    assert obj.created_by == creator
    assert obj.updated_by == creator

    model_admin.save_model(_request(editor), obj, None, True)
    obj.refresh_from_db()
    assert obj.created_by == creator
    assert obj.updated_by == editor


@pytest.mark.django_db
@pytest.mark.parametrize('model_name', ADMIN_MODEL_NAMES)
def test_admin_create_ignores_client_audit_values(
    model_name, django_user_model,
):
    model_slug = model_name.lower()
    user = django_user_model.objects.create_user(
        username=f'admin_{model_slug}', password='teste123',
        is_staff=True, is_superuser=True,
    )
    stranger = django_user_model.objects.create_user(
        username=f'stranger_{model_slug}', password='teste123',
    )
    data = _admin_post_data(model_name)
    data.update({
        'created_by': stranger.pk,
        'updated_by': stranger.pk,
        'created_at': '2020-01-01 00:00:00',
        'updated_at': '2020-01-01 00:00:00',
    })

    client = Client(HTTP_HOST='localhost')
    client.force_login(user)
    response = client.post(
        reverse(f'admin:email_service_{model_slug}_add'),
        data,
    )

    assert response.status_code == 302
    obj = _created_object(model_name)
    assert obj.created_by == user
    assert obj.updated_by == user
    assert obj.created_by != stranger
    assert obj.updated_by != stranger
    assert obj.created_at.year > 2020
    assert obj.updated_at.year > 2020


@pytest.mark.django_db
@pytest.mark.parametrize('admin_cls,model_name', (
    (TypesProviderAdmin, 'TypesProvider'),
    (ConnectionStatusAdmin, 'ConnectionStatus'),
    (TypesPriorityAdmin, 'TypesPriority'),
    (SMTPConfigurationAdmin, 'SMTPConfiguration'),
    (UsageProfilesAdmin, 'UsageProfiles'),
))
def test_admin_change_view_renders_audit_fields_as_readonly(
    admin_cls, model_name, django_user_model,
):
    model_slug = model_name.lower()
    viewer = django_user_model.objects.create_user(
        username=f'viewer_{model_slug}', password='teste123',
        is_staff=True, is_superuser=True,
    )
    creator = django_user_model.objects.create_user(
        username=f'creator_{model_slug}', password='teste123',
    )
    editor = django_user_model.objects.create_user(
        username=f'editor_{model_slug}', password='teste123',
    )
    obj = _create_instance(model_name, suffix=f'view_{model_slug}')
    obj.created_by = creator
    obj.updated_by = editor
    obj.save()

    client = Client(HTTP_HOST='localhost')
    client.force_login(viewer)
    url_name = f'admin:email_service_{model_slug}_change'
    response = client.get(reverse(url_name, args=[obj.pk]))

    assert response.status_code == 200
    html = response.content.decode()
    assert 'Auditoria' in html
    assert 'Usuário que criou o registro' in html
    assert 'Usuário de atualização' in html
    if model_name == 'UsageProfiles':
        assert 'Data de Criação' in html
        assert 'Data de Atualização' in html
    else:
        assert 'Criado em' in html
        assert 'Atualizado em' in html
    for field_name in AUDIT_FIELDS:
        assert f'name="{field_name}"' not in html

    obj.refresh_from_db()
    assert obj.created_by == creator
    assert obj.updated_by == editor


@pytest.mark.django_db
@pytest.mark.parametrize('model_name', ADMIN_MODEL_NAMES)
def test_admin_change_ignores_client_audit_values(
    model_name, django_user_model,
):
    model_slug = model_name.lower()
    creator = django_user_model.objects.create_user(
        username=f'change_creator_{model_slug}', password='teste123',
    )
    editor = django_user_model.objects.create_user(
        username=f'change_editor_{model_slug}', password='teste123',
        is_staff=True, is_superuser=True,
    )
    stranger = django_user_model.objects.create_user(
        username=f'change_stranger_{model_slug}', password='teste123',
    )
    obj = _create_instance(model_name, suffix=f'change_{model_slug}')
    obj.created_by = creator
    obj.updated_by = creator
    obj.save()
    obj.refresh_from_db()
    original_created_at = obj.created_at

    data = _admin_post_data(model_name)
    data.update({
        'created_by': stranger.pk,
        'updated_by': stranger.pk,
        'created_at': '2020-01-01 00:00:00',
        'updated_at': '2020-01-01 00:00:00',
    })

    client = Client(HTTP_HOST='localhost')
    client.force_login(editor)
    response = client.post(
        reverse(f'admin:email_service_{model_slug}_change', args=[obj.pk]),
        data,
    )

    assert response.status_code == 302
    obj.refresh_from_db()
    assert obj.created_by == creator
    assert obj.updated_by == editor
    assert obj.created_by != stranger
    assert obj.updated_by != stranger
    assert obj.created_at == original_created_at
    assert obj.updated_at.year > 2020


@pytest.mark.django_db
def test_smtp_admin_preserves_default_configuration_behavior(
    django_user_model,
):
    creator = django_user_model.objects.create_user(
        username='smtp_creator', password='teste123',
    )
    editor = django_user_model.objects.create_user(
        username='smtp_editor', password='teste123',
    )
    provider = TypesProvider.objects.create(provider='SMTP')
    first = SMTPConfiguration.objects.create(
        description='SMTP Principal',
        provider_code='smtp_principal',
        provider_type=provider,
        smtp_host='smtp.example.com',
        smtp_port=587,
        is_default=True,
    )
    first.created_by = creator
    first.updated_by = creator
    first.save()
    second = SMTPConfiguration.objects.create(
        description='SMTP Secundário',
        provider_code='smtp_secundario',
        provider_type=provider,
        smtp_host='smtp2.example.com',
        smtp_port=587,
        is_default=False,
    )
    second.created_by = creator
    second.updated_by = creator
    second.save()

    model_admin = SMTPConfigurationAdmin(SMTPConfiguration, AdminSite())
    second.is_default = True
    model_admin.save_model(_request(editor), second, None, True)

    first.refresh_from_db()
    second.refresh_from_db()
    assert second.is_default is True
    assert first.is_default is False
    assert second.created_by == creator
    assert second.updated_by == editor
    assert first.created_by == creator
    assert first.updated_by == creator


@pytest.mark.django_db
def test_usage_profile_actions_update_updated_by_without_changing_timestamps(
    django_user_model,
):
    creator = django_user_model.objects.create_user(
        username='usage_creator', password='teste123',
    )
    editor = django_user_model.objects.create_user(
        username='usage_editor', password='teste123',
    )
    profile = UsageProfiles.objects.create(
        purpose='Perfil para ações',
        is_active=False,
    )
    profile.created_by = creator
    profile.updated_by = creator
    profile.save()
    profile.refresh_from_db()
    original_updated_at = profile.updated_at

    model_admin = UsageProfilesAdmin(UsageProfiles, AdminSite())
    queryset = UsageProfiles.objects.filter(pk=profile.pk)
    model_admin.activate_profiles(_request(editor), queryset)

    profile.refresh_from_db()
    assert profile.is_active is True
    assert profile.created_by == creator
    assert profile.updated_by == editor
    assert profile.updated_at == original_updated_at

    model_admin.deactivate_profiles(_request(editor), queryset)
    profile.refresh_from_db()
    assert profile.is_active is False
    assert profile.created_by == creator
    assert profile.updated_by == editor
    assert profile.updated_at == original_updated_at
