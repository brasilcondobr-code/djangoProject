from django.contrib import admin

from domains.condominium.forms import CondominiumFormAdmin
from domains.condominium.models import Condominium, Collaborator, TypesCollaborator
from domains.condominium.services import CondominiumService, CollaboratorService
from shared.admin import BaseModelAdmin


AUDIT_FIELDS = ('created_by', 'updated_by', 'created_at', 'updated_at')


class CondominiumAuditAdminMixin:
    readonly_fields = AUDIT_FIELDS

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Condominium)
class CondominiumAdmin(CondominiumAuditAdminMixin, BaseModelAdmin):
    form = CondominiumFormAdmin
    list_display = ('code', 'name', 'cnpj', 'state_registration', 'municipal_registration', 'type_condominium', 'address', 'is_active')
    search_fields = ('name', 'code', 'cnpj')
    list_filter = ('code', 'is_active')
    jazzmin_section_order = ('Principal', 'Auditoria')
    fieldsets = (
        ('Principal', {
            'fields': (
                'code',
                'name',
                'cnpj',
                'state_registration',
                'municipal_registration',
                'type_condominium',
                'struction_condominium',
                'address',
                'file',
                'is_active',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-condominium-condominium.js',
        )


@admin.register(TypesCollaborator)
class TypesCollaboratorsAdmin(CondominiumAuditAdminMixin, BaseModelAdmin):
    list_display = ('name', 'is_active')
    search_fields = ('name',)
    list_filter = ('is_active',)
    fieldsets = (
        ('Principal', {
            'fields': ('name', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(Collaborator)
class CollaboratorsAdmin(CondominiumAuditAdminMixin, BaseModelAdmin):
    list_display = ('name', 'email', 'phone_number', 'type_collaborator', 'condominium', 'photo', 'is_active')
    search_fields = ('condominium__name', 'name', 'email')
    list_filter = ('condominium', 'is_active')
    readonly_fields = AUDIT_FIELDS + ('api_status', 'retorno_api', 'date_time_appointment')

    fieldsets = (
        (None, {
            'fields': (
                'condominium',
                'name',
                'cpf',
                'rg',
                'email',
                'phone_number',
                'type_collaborator',
                'is_active',
                'photo',
                'observations',
            )
        }),
        ('Receita Federal', {
            'fields': ('situation', 'regular', 'death', 'api_status', 'retorno_api', 'date_time_appointment'),
        }),
        ('Antecedentes', {
            'fields': ('certificate_presentation_date', 'certificate_validity', 'observations_certificate', 'certificate_file'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-condominium-collaborators.js',
        )
