import pytest
from django.contrib.admin.sites import AdminSite
from domains.administrative.models.task import Task
from domains.administrative.admin import TaskAdmin
from domains.administrative.forms.tasks_form import TaskForm


@pytest.mark.django_db
class TestTaskAdmin:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.admin = TaskAdmin(Task, self.site)

    def test_admin_registered(self):
        assert self.admin is not None

    def test_admin_form(self):
        assert self.admin.form == TaskForm

    def test_admin_list_display(self):
        expected = (
            'condominium', 'title', 'responsible_user', 'status',
            'release_date', 'estimated_completion_date',
            'is_active', 'created_at', 'updated_at',
        )
        assert self.admin.list_display == expected

    def test_admin_list_filter(self):
        expected = ('is_active', 'status', 'condominium')
        assert self.admin.list_filter == expected

    def test_admin_search_fields(self):
        expected = (
            'title', 'condominium__name',
            'responsible_user__username', 'responsible_user__email',
        )
        assert self.admin.search_fields == expected

    def test_admin_readonly_fields(self):
        expected = ('created_by_user', 'updated_by', 'created_at', 'updated_at')
        assert self.admin.readonly_fields == expected

    def test_admin_fieldsets_has_principal_and_auditoria(self):
        fieldsets = self.admin.fieldsets
        assert len(fieldsets) == 2
        assert [title for title, _ in fieldsets] == ['Principal', 'Auditoria']

    def test_admin_jazzmin_section_order_places_auditoria_last(self):
        assert self.admin.jazzmin_section_order == (
            'Principal',
            'Históricos da Tarefa',
            'Auditoria',
        )

    def test_admin_auditoria_tab_is_after_task_history(self, _condo, _user):
        from datetime import date
        from django.test import Client
        from jazzmin.templatetags.jazzmin import get_sections

        task = Task.objects.create(
            condominium=_condo,
            title='Tarefa ordem das abas',
            release_date=date(2026, 8, 1),
            estimated_completion_date=date(2026, 9, 1),
            description='Descrição da tarefa',
        )
        _user.is_staff = True
        _user.is_superuser = True
        _user.save()
        client = Client(HTTP_HOST='localhost')
        client.force_login(_user)
        resp = client.get(f'/admin/administrative/task/{task.pk}/change/')
        assert resp.status_code == 200
        sections = get_sections(
            resp.context['adminform'],
            resp.context['inline_admin_formsets'],
        )
        assert [section.name for section in sections] == [
            'Principal',
            'Históricos da Tarefa',
            'Auditoria',
        ]

    def test_admin_fields_in_principal(self):
        fieldsets = dict(self.admin.fieldsets)
        fields = fieldsets['Principal']['fields']
        assert 'condominium' in fields
        assert 'created_by_user' not in fields
        assert 'responsible_user' in fields
        assert 'title' in fields
        assert 'release_date' in fields
        assert 'estimated_completion_date' in fields
        assert 'completion_date' in fields
        assert 'description' in fields
        assert 'is_active' in fields
        assert 'status' in fields

    def test_admin_auditoria_fields(self):
        fieldsets = dict(self.admin.fieldsets)
        fields = fieldsets['Auditoria']['fields']
        assert fields == (
            'created_by_user', 'updated_by', 'created_at', 'updated_at',
        )
