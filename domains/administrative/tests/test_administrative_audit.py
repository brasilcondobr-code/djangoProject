from datetime import date

import pytest
from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.db import models
from django.http import HttpRequest
from django.utils import timezone

from domains.administrative.admin import (
    AUDIT_FIELDS,
    BankAccountAdmin,
    BankAdmin,
    CircularAdmin,
    DocumentsAdmin,
    InfractionAdmin,
    MeterAdmin,
    PatrimonyAdmin,
    TaskAdmin,
    VirtualMeetingAdmin,
)
from domains.administrative.forms import (
    BankAccountForm,
    BankForm,
    CircularForm,
    DocumentsForm,
    PatrimonyForm,
    TaskForm,
    VirtualMeetingForm,
)
from domains.administrative.forms.infraction_form import InfractionsForm
from domains.administrative.forms.meter_form import MetersForm
from domains.administrative.models import (
    Bank,
    BankAccount,
    Circular,
    Documents,
    Infraction,
    Patrimony,
    Task,
    VirtualMeeting,
)
from domains.administrative.models.meters import Meters
from domains.administrative.services.tasks_service import TaskService
from domains.administrative.services.virtual_meeting_service import VirtualMeetingService
from domains.parameters.models import (
    AssetCategory,
    AssetStateCondition,
    AssetStatus,
    AssetType,
    MeterType,
)


AUDIT_MODELS = (
    Bank,
    BankAccount,
    Circular,
    Documents,
    Infraction,
    Meters,
    Patrimony,
)

ADMIN_CASES = (
    (BankAdmin, Bank),
    (BankAccountAdmin, BankAccount),
    (CircularAdmin, Circular),
    (DocumentsAdmin, Documents),
    (InfractionAdmin, Infraction),
    (MeterAdmin, Meters),
    (PatrimonyAdmin, Patrimony),
    (TaskAdmin, Task),
    (VirtualMeetingAdmin, VirtualMeeting),
)


def _request(user):
    request = HttpRequest()
    request.user = user
    return request


@pytest.mark.django_db
class TestAdministrativeAuditFields:

    @pytest.mark.parametrize('model', AUDIT_MODELS)
    def test_audit_user_fields_use_set_null_and_are_not_editable(self, model):
        user_model = get_user_model()
        for field_name in ('created_by', 'updated_by'):
            field = model._meta.get_field(field_name)
            assert field.null is True
            assert field.blank is True
            assert field.editable is False
            assert field.remote_field.model == user_model
            assert field.remote_field.on_delete is models.SET_NULL

    @pytest.mark.parametrize(
        'model,created_field,related_created',
        (
            (Task, 'created_by_user', 'created_tasks'),
            (VirtualMeeting, 'created_by_user', 'created_virtual_meetings'),
        ),
    )
    def test_existing_creator_fields_are_reused_and_protected(
        self, model, created_field, related_created,
    ):
        creator = model._meta.get_field(created_field)
        assert creator.null is True
        assert creator.editable is False
        assert creator.remote_field.on_delete is models.SET_NULL
        assert creator.remote_field.related_name == related_created

        updated = model._meta.get_field('updated_by')
        assert updated.null is True
        assert updated.editable is False
        assert updated.remote_field.on_delete is models.SET_NULL

    @pytest.mark.parametrize(
        'model',
        (
            Bank,
            BankAccount,
            Circular,
            Documents,
            Infraction,
            Meters,
            Patrimony,
            Task,
            VirtualMeeting,
        ),
    )
    def test_timestamps_remain_automatic_and_non_editable(self, model):
        created_at = model._meta.get_field('created_at')
        updated_at = model._meta.get_field('updated_at')
        assert created_at.auto_now_add is True
        assert created_at.editable is False
        assert updated_at.auto_now is True
        assert updated_at.editable is False

    def test_virtualmeeting_creator_is_readonly_and_labeled_criado_por(
        self, _meeting, _user,
    ):
        editor = get_user_model().objects.create_user(
            username='editor_display', password='teste123',
        )
        _meeting.created_by_user = _user
        _meeting.save(update_fields=['created_by_user'])
        admin = VirtualMeetingAdmin(VirtualMeeting, AdminSite())
        assert 'created_by_user' in admin.readonly_fields
        assert 'created_by_user' in dict(admin.fieldsets)['Auditoria']['fields']
        assert str(VirtualMeeting._meta.get_field('created_by_user').verbose_name) == 'Criado por'
        request = _request(editor)
        form_cls = admin.get_form(request, obj=_meeting)
        assert 'created_by_user' not in form_cls.base_fields

    def test_patrimony_responsible_person_keeps_functional_meaning(self):
        responsible = Patrimony._meta.get_field('responsible_person')
        created_by = Patrimony._meta.get_field('created_by')
        assert str(responsible.verbose_name) == 'Responsável'
        assert str(created_by.verbose_name) == 'Usuário que criou o registro'
        assert responsible.remote_field.model.__name__ == 'Collaborator'

    @pytest.mark.parametrize(
        'admin_cls,model,expected_tabs',
        (
            (BankAdmin, Bank, ['Principal', 'Gerente', 'Auditoria']),
            (BankAccountAdmin, BankAccount, ['Principal', 'Auditoria']),
            (
                CircularAdmin,
                Circular,
                ['Principal', 'Configurações', 'Auditoria'],
            ),
            (DocumentsAdmin, Documents, ['Principal', 'Auditoria']),
            (
                InfractionAdmin,
                Infraction,
                ['Principal', 'Configurações', 'Auditoria'],
            ),
            (MeterAdmin, Meters, ['Principal', 'Auditoria']),
            (
                PatrimonyAdmin,
                Patrimony,
                [
                    'Principal',
                    'Aquisições',
                    'Manutenções',
                    'Documentos',
                    'Auditoria',
                ],
            ),
            (TaskAdmin, Task, ['Principal', 'Auditoria']),
            (
                VirtualMeetingAdmin,
                VirtualMeeting,
                [
                    'Principal',
                    'Edital de Convocação',
                    'Participantes',
                    'Configurações',
                    'Auditoria',
                ],
            ),
        ),
    )
    def test_admin_tab_order(self, admin_cls, model, expected_tabs):
        admin = admin_cls(model, AdminSite())
        assert [name for name, _ in admin.fieldsets] == expected_tabs

    @pytest.mark.parametrize(
        'admin_cls,model',
        (
            (BankAdmin, Bank),
            (BankAccountAdmin, BankAccount),
            (CircularAdmin, Circular),
            (DocumentsAdmin, Documents),
            (InfractionAdmin, Infraction),
            (MeterAdmin, Meters),
            (PatrimonyAdmin, Patrimony),
        ),
    )
    def test_audit_fields_are_present_on_auditoria_tab(self, admin_cls, model):
        admin = admin_cls(model, AdminSite())
        fieldsets = dict(admin.fieldsets)
        for field_name in AUDIT_FIELDS:
            assert field_name in fieldsets['Auditoria']['fields']
            assert field_name in admin.readonly_fields

    def test_bank_auditoria_has_all_audit_fields_in_order(self):
        admin = BankAdmin(Bank, AdminSite())
        fieldsets = dict(admin.fieldsets)
        assert fieldsets['Auditoria']['fields'] == AUDIT_FIELDS

    def test_patrimony_active_is_right_after_quantity_in_principal(self):
        admin = PatrimonyAdmin(Patrimony, AdminSite())
        fieldsets = dict(admin.fieldsets)
        principal = fieldsets['Principal']['fields']
        assert principal.index('is_active') == principal.index('quantity') + 1
        assert 'is_active' not in fieldsets['Auditoria']['fields']
        assert 'responsible_person' in fieldsets['Auditoria']['fields']

    def test_task_auditoria_has_audit_fields_and_principal_does_not(self):
        admin = TaskAdmin(Task, AdminSite())
        fieldsets = dict(admin.fieldsets)
        assert fieldsets['Auditoria']['fields'] == (
            'created_by_user', 'updated_by', 'created_at', 'updated_at',
        )
        assert 'created_by_user' not in fieldsets['Principal']['fields']
        assert 'created_at' not in fieldsets['Principal']['fields']
        assert 'updated_at' not in fieldsets['Principal']['fields']

    def test_virtualmeeting_auditoria_has_creator_and_updated_by(self):
        admin = VirtualMeetingAdmin(VirtualMeeting, AdminSite())
        fieldsets = dict(admin.fieldsets)
        assert fieldsets['Auditoria']['fields'] == (
            'created_by_user', 'updated_by', 'created_at', 'updated_at',
        )
        assert 'created_by_user' in admin.readonly_fields
        assert str(VirtualMeeting._meta.get_field('created_by_user').verbose_name) == 'Criado por'

    @pytest.mark.parametrize(
        'form_cls',
        (
            BankForm,
            BankAccountForm,
            CircularForm,
            DocumentsForm,
            InfractionsForm,
            MetersForm,
            PatrimonyForm,
            TaskForm,
            VirtualMeetingForm,
        ),
    )
    def test_forms_do_not_expose_audit_fields(self, form_cls):
        form = form_cls()
        for field_name in (
            'created_by',
            'updated_by',
            'created_by_user',
        ):
            assert field_name not in form.fields

    @pytest.mark.parametrize('admin_cls,model', ADMIN_CASES)
    def test_admin_forms_exclude_audit_fields(self, admin_cls, model, _user):
        from django.contrib.auth.models import User

        _user.is_staff = True
        _user.is_superuser = True
        _user.save()
        admin = admin_cls(model, AdminSite())
        request = _request(_user)
        form_cls = admin.get_form(request)
        for field_name in (
            'created_by',
            'updated_by',
            'created_by_user',
        ):
            assert field_name not in form_cls.base_fields


@pytest.mark.django_db
class TestAdministrativeAuditSaveModel:

    def _assert_lifecycle(self, admin, obj, creator, editor, creator_field='created_by'):
        admin.save_model(_request(creator), obj, None, False)
        obj.refresh_from_db()
        assert getattr(obj, creator_field) == creator
        assert obj.updated_by == creator

        admin.save_model(_request(editor), obj, None, True)
        obj.refresh_from_db()
        assert getattr(obj, creator_field) == creator
        assert obj.updated_by == editor

    @pytest.fixture
    def editor(self):
        return get_user_model().objects.create_user(
            username='editor_auditoria', password='teste123',
        )

    def test_bank_admin_lifecycle(self, _user, editor):
        admin = BankAdmin(Bank, AdminSite())
        obj = Bank(compe=999, bank_name='Banco Auditoria')
        self._assert_lifecycle(admin, obj, _user, editor)

    def test_bank_account_admin_lifecycle(
        self, _user, editor, _bank, _condo, _acc_type,
    ):
        admin = BankAccountAdmin(BankAccount, AdminSite())
        obj = BankAccount(
            bank=_bank,
            condominium=_condo,
            account_type=_acc_type,
            initial_balance_date='2024-01-01',
            account_name='Conta Auditoria',
            agency='9999',
            account_number='99999',
            account_digit='9',
        )
        self._assert_lifecycle(admin, obj, _user, editor)

    def test_circular_admin_lifecycle(self, _user, editor):
        admin = CircularAdmin(Circular, AdminSite())
        obj = Circular(
            release_date='2026-08-01',
            title='Circular Auditoria',
            circular_content='Conteúdo de auditoria',
        )
        self._assert_lifecycle(admin, obj, _user, editor)

    def test_documents_admin_lifecycle(self, _user, editor, _condo):
        admin = DocumentsAdmin(Documents, AdminSite())
        obj = Documents(
            condominium=_condo,
            title='Documento Auditoria',
            registration_date='2026-08-01',
        )
        self._assert_lifecycle(admin, obj, _user, editor)

    def test_infraction_admin_lifecycle(self, _user, editor):
        admin = InfractionAdmin(Infraction, AdminSite())
        obj = Infraction(title='Infração Auditoria')
        self._assert_lifecycle(admin, obj, _user, editor)

    def test_meters_admin_lifecycle(self, _user, editor, _condo_unit):
        meter_type = MeterType.objects.create(description='Água Auditoria')
        admin = MeterAdmin(Meters, AdminSite())
        obj = Meters(
            condominium=_condo_unit,
            meterType=meter_type,
            composition='08/2026',
        )
        self._assert_lifecycle(admin, obj, _user, editor)

    def test_patrimony_admin_lifecycle(self, _user, editor, _condo):
        asset_type = AssetType.objects.create(description='Equipamento')
        asset_category = AssetCategory.objects.create(description='Segurança')
        asset_status = AssetStatus.objects.create(description='Ativo')
        state_condition = AssetStateCondition.objects.create(description='Novo')
        admin = PatrimonyAdmin(Patrimony, AdminSite())
        obj = Patrimony(
            condominium=_condo,
            release_date='2026-08-01',
            name='Patrimônio Auditoria',
            asset_type=asset_type,
            asset_category=asset_category,
            asset_status=asset_status,
            state_condition=state_condition,
            quantity=1,
            acquisition_date='2026-01-15',
        )
        self._assert_lifecycle(admin, obj, _user, editor)

    def test_task_admin_lifecycle(self, _user, editor, _condo):
        admin = TaskAdmin(Task, AdminSite())
        obj = Task(
            condominium=_condo,
            title='Tarefa Auditoria',
            release_date=date(2026, 8, 1),
            estimated_completion_date=date(2026, 9, 1),
            description='Descrição da tarefa',
        )
        self._assert_lifecycle(
            admin, obj, _user, editor, creator_field='created_by_user',
        )

    def test_virtual_meeting_admin_lifecycle(
        self, _user, editor, _condo, _assembly_status,
    ):
        now = timezone.now()
        admin = VirtualMeetingAdmin(VirtualMeeting, AdminSite())
        obj = VirtualMeeting(
            condominium=_condo,
            title='Assembleia Auditoria',
            president='João',
            secretary='Maria',
            meeting_status=_assembly_status,
            meeting_date_time_start=now + timezone.timedelta(days=1),
            meeting_date_time_end=now + timezone.timedelta(days=2),
            meeting_date_time_voting_begins=now + timezone.timedelta(days=1, hours=1),
            meeting_date_time_voting_end=now + timezone.timedelta(days=1, hours=2),
            meeting_date_time_send_mail=now + timezone.timedelta(days=1),
            notice_meeting_date_time=now - timezone.timedelta(days=1),
        )
        self._assert_lifecycle(
            admin, obj, _user, editor, creator_field='created_by_user',
        )


@pytest.mark.django_db
class TestAdministrativeAuditServices:

    def test_task_service_assigns_creator_and_updates_editor(self, _condo, _user):
        editor = get_user_model().objects.create_user(
            username='editor_task', password='teste123', is_superuser=True,
        )
        task = TaskService.create_task(_user, {
            'condominium': _condo,
            'title': 'Tarefa com auditoria',
            'release_date': date(2026, 8, 1),
            'estimated_completion_date': date(2026, 9, 1),
            'description': 'Descrição',
            'created_by_user': editor,
            'updated_by': editor,
        })
        assert task.created_by_user == _user
        assert task.updated_by == _user

        TaskService.update_task(editor, task, {
            'title': 'Tarefa atualizada',
            'created_by_user': editor,
            'updated_by': editor,
        })
        task.refresh_from_db()
        assert task.title == 'Tarefa atualizada'
        assert task.created_by_user == _user
        assert task.updated_by == editor

    def test_virtual_meeting_service_assigns_audit_when_user_is_given(
        self, _meeting, _user,
    ):
        editor = get_user_model().objects.create_user(
            username='editor_meeting', password='teste123',
        )
        now = timezone.now()
        data = {
            'condominium': _meeting.condominium,
            'title': 'Assembleia com auditoria',
            'president': 'João',
            'secretary': 'Maria',
            'meeting_date_time_start': now + timezone.timedelta(days=1),
            'meeting_date_time_end': now + timezone.timedelta(days=2),
            'meeting_date_time_voting_begins': now + timezone.timedelta(days=1, hours=1),
            'meeting_date_time_voting_end': now + timezone.timedelta(days=1, hours=2),
            'meeting_date_time_send_mail': now + timezone.timedelta(days=1),
            'notice_meeting_date_time': now - timezone.timedelta(days=1),
        }
        created = VirtualMeetingService.create_virtual_meeting(data, user=_user)
        assert created.created_by_user == _user
        assert created.updated_by == _user

        updated = VirtualMeetingService.update_virtual_meeting(
            created,
            {'title': 'Assembleia atualizada', 'created_by_user': editor},
            user=editor,
        )
        assert updated.title == 'Assembleia atualizada'
        assert updated.created_by_user == _user
        assert updated.updated_by == editor
