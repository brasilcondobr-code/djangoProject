import csv
from django.contrib import admin, messages
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect
from domains.residents.models import Documents, Visitor, RealEstateAgency, Emergency, Vehicle, Animal, CondominiumUnit, Resident
from domains.residents.forms import CondominiumUnitFormAdmin, RealEstateAgencyFormAdmin, ResidentFormAdmin, VehicleFormAdmin, VisitorFormAdmin

class ExportCSVMixin:
    def init(self, model, *args, **kwargs):
        self.model = model
        super().__init__(*args, **kwargs)
        
    def export_as_csv(self, request, queryset):
        model_name = self.model._meta.model_name
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename={model_name}.csv'
        writer = csv.writer(response)

        writer.writerow([field.name for field in self.model._meta.fields])
        for obj in queryset:
            writer.writerow([getattr(obj, field.name) for field in self.model._meta.fields])

        return response

    export_as_csv.short_description = "Exportar para CSV"
    actions = ['export_as_csv']


AUDIT_FIELDS = ('created_by', 'updated_by', 'created_at', 'updated_at')


class ResidentsAuditAdminMixin:
    readonly_fields = AUDIT_FIELDS

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Visitor)
class VisitorAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    form = VisitorFormAdmin
    list_display = ('name', 'condo_unit', 'photo', 'is_active')
    search_fields = ('condo_unit__unit_number', 'name')
    list_filter = ('condo_unit', 'is_active')
    readonly_fields = AUDIT_FIELDS + ('api_status', 'retorno_api', 'date_time_appointment')
    list_per_page = 25
    ordering = ['-created_at']
    
    fieldsets = (
        (None, {
            'fields': ('condo_unit', 'name', 'cpf', 'rg', 'phone', 'purpose', 'photo', 'is_active'),
        }),
        ('Receita Federal', {
            'fields': ('situation', 'regular', 'death', 'api_status', 'retorno_api', 'date_time_appointment'),
        }),
        ('Antecedentes', {
            'fields': ('certificate_presentation_date', 'certificate_validity', 'observations_certificate', 'certificate_file'),
        }),
        ('Restrições', {
            'fields': ('types_visitor_restriction', 'restrictionVisitor_presentation_date', 'restrictionVisitor_validity_date', 'restrictionVisitor_observations', 'restrictionVisitor_file'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('condo_unit')
    
    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-resident-visitor.js',
        )


@admin.register(RealEstateAgency)
class RealEstateAgencyAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    form = RealEstateAgencyFormAdmin
    list_display = ('name', 'phone', 'contact_person', 'condo_unit', 'is_active')
    search_fields = ('condo_unit__unit_number', 'name', 'contact_person')
    readonly_fields = AUDIT_FIELDS
    list_per_page = 25
    ordering = ['-created_at']
    jazzmin_section_order = ('Principal', 'Auditoria')
    fieldsets = (
        ('Principal', {
            'fields': (
                'condo_unit',
                'name',
                'trade_name',
                'cnpj',
                'phone',
                'email',
                'website',
                'address',
                'contact_person',
                'is_active',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('condo_unit')
    
    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-resident-realestateagency.js',
        )


@admin.register(Emergency)
class EmergencyAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    list_display = ('type', 'description', 'condo_unit', 'is_active')
    search_fields = ('condo_unit__unit_number', 'type', 'description')
    list_filter = ('condo_unit', 'type', 'is_active')
    readonly_fields = AUDIT_FIELDS
    list_per_page = 25
    ordering = ['-created_at']
    jazzmin_section_order = ('Principal', 'Auditoria')
    fieldsets = (
        ('Principal', {
            'fields': ('condo_unit', 'type', 'description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('condo_unit')


@admin.register(Vehicle)
class VehicleAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    form = VehicleFormAdmin
    list_display = ('license_plate', 'vehicle_type', 'brand', 'model', 'color', 'condo_unit', 'photo', 'is_active')
    search_fields = ('condo_unit__unit_number', 'license_plate')
    list_filter = ('condo_unit', 'vehicle_type', 'is_active')
    readonly_fields = AUDIT_FIELDS
    list_per_page = 25
    ordering = ['-created_at']
    jazzmin_section_order = ('Principal', 'Auditoria')
    fieldsets = (
        ('Principal', {
            'fields': (
                'condo_unit',
                'vehicle_type',
                'license_plate',
                'brand',
                'model',
                'color',
                'year',
                'garage_space',
                'photo',
                'is_active',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('condo_unit')
    
    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-resident-vehicle.js',
        )


@admin.register(Animal)
class AnimalAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    list_display = ('name', 'species', 'condo_unit', 'photo', 'is_active')
    search_fields = ('condo_unit__unit_number', 'name', 'species')
    list_filter = ('condo_unit', 'species', 'is_active')
    readonly_fields = AUDIT_FIELDS
    list_per_page = 25
    ordering = ['-created_at']
    jazzmin_section_order = ('Principal', 'Auditoria')
    fieldsets = (
        ('Principal', {
            'fields': (
                'condo_unit',
                'name',
                'species',
                'breed',
                'age',
                'color',
                'gender',
                'photo',
                'notes',
                'is_active',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('condo_unit')
    
    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-resident-animal.js',
        )


@admin.register(CondominiumUnit)
class CondominiumUnitAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    form = CondominiumUnitFormAdmin
    list_display = ('identification', 'tower', 'unit_number', 'floor', 'condominium')
    search_fields = ('unit_number', 'condominium__name')
    list_filter = ('tower', 'floor')
    readonly_fields = AUDIT_FIELDS
    list_per_page = 25
    ordering = ['unit_number']
    jazzmin_section_order = ('Principal', 'Auditoria')
    fieldsets = (
        ('Principal', {
            'fields': (
                'condominium',
                'tower',
                'unit_number',
                'floor',
                'identification',
                'unit_type',
                'bedrooms',
                'bathrooms',
                'suites',
                'garage_spaces',
                'area_total',
                'status',
                'for_sale',
                'for_rent',
                'sale_price',
                'rent_price',
                'notes',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('condominium')
    
    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-resident-condominium-unit.js',
        )


@admin.register(Resident)
class ResidentAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    form = ResidentFormAdmin
    list_display = ('name', 'type_of_resident', 'phone', 'email', 'unit', 'photo', 'is_active')
    search_fields = ('unit__unit_number', 'name', 'email')
    list_filter = ('type_of_resident', 'is_active')
    readonly_fields = AUDIT_FIELDS + ('api_status', 'retorno_api', 'date_time_appointment')
    list_per_page = 25
    ordering = ['-created_at']
    jazzmin_section_order = ('Principal', 'Receita Federal', 'Antecedentes', 'Auditoria')
    
    fieldsets = (
        ('Principal', {
            'fields': ('unit', 'type_of_resident', 'name', 'email', 'phone', 'cpf', 'rg', 'sex', 'date_of_birth', 'profission', 'photo', 'is_primary', 'payer', 'is_resident', 'is_active'),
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

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except IntegrityError as exc:
            error_text = str(exc)
            payer_error_markers = (
                'uniq_resident_payer_per_unit',
                'UNIQUE constraint failed: residents_resident.unit',
            )
            if not any(marker in error_text for marker in payer_error_markers):
                raise
            self.message_user(
                request,
                'Não é possível registrar mais de um pagador por condomínio/unidade.',
                messages.ERROR,
            )
            return HttpResponseRedirect(request.get_full_path())

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('unit')

    
    class Media:
        js = (
            'admin/js/vendor/jquery/jquery.js',
            'admin/js/jquery.init.js',
            'js/utils.js',
            'js/custom-resident-resident.js',
        )


@admin.register(Documents)
class DocumentsAdmin(ResidentsAuditAdminMixin, ExportCSVMixin, admin.ModelAdmin):
    list_display = ('title','document_type', 'file', 'condo_unit', 'is_active')
    search_fields = ('condo_unit__unit_number', 'document_type', 'title')
    list_filter = ('document_type', 'is_active')
    readonly_fields = AUDIT_FIELDS
    list_per_page = 25
    ordering = ['-created_at']
    jazzmin_section_order = ('Principal', 'Auditoria')
    fieldsets = (
        ('Principal', {
            'fields': (
                'condo_unit',
                'title',
                'document_type',
                'file',
                'description',
                'is_active',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('condo_unit')
