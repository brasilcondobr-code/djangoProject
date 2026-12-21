from django.contrib import admin

from .models import (
    Addresses, States, TypesCondominium, StructionCondominium,
    TypesVisitorRestrictions, ResidentType, DocumentType, InfractionsType,
    MeterType, AssetType, AssetCategory, AssetStatus, AssetStateCondition,
    AssetBrand, AssetMaintenanceFrequency, BankAccountType,
    Chartofaccountstype, Accountingclasstypes, ChartofaccountsMaingroup,
    ChartofaccountsSubgroup, ChartofaccountsStatus, VotingType,
    AssemblyStatus, TopicOption, ConciergeServiceCategory, CategoryPhone,
    TypesOfRental,
    TypesOfMaintenanceReservations,
    FundFinancial,
    FinancialTransaction,
)
from .forms import AddressesForm, StatesForm, TypesVisitorRestrictionsForm, ResidentTypeForm, DocumentTypeForm, InfractionsTypeForm, VotingTypeForm, AssemblyStatusForm, TopicOptionForm, ConciergeServiceCategoryForm, CategoryPhoneForm, TypesOfRentalForm, TypesOfMaintenanceReservationsForm, FundFinancialForm, FinancialTransactionForm

AUDIT_FIELDS = ('created_by', 'updated_by', 'created_at', 'updated_at')


class ParameterAuditAdminMixin:
    readonly_fields = AUDIT_FIELDS

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(TypesCondominium)
class TypesCondominiumAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'is_active')
    search_fields = ('name',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('name', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    class Meta:
        verbose_name = "1. Tipo de Condomínio"
        verbose_name_plural = "1. Tipos de Condomínios"
        ordering = ["name", "is_active", "created_at"]
        unique_together = ['name']
        db_table = 'condominium_typescondominium'


@admin.register(StructionCondominium)
class StructionCondominiumAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('name', 'is_active')
    search_fields = ('name',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('name', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    class Meta:
        verbose_name = "2. Estrutura do Condomínio"
        verbose_name_plural = "2. Estruturas dos Condomínios"
        ordering = ["name", "is_active", "created_at"]
        unique_together = ['name']
        db_table = 'condominium_structioncondominium'


@admin.register(States)
class StatesAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = StatesForm
    list_display = ('name', 'abbreviation', 'capital', 'region')
    search_fields = ('name', 'abbreviation', 'capital', 'region')
    list_filter = ('name', 'abbreviation')
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('name', 'abbreviation', 'capital', 'region'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    class Meta:
        verbose_name = "3. Estado"
        verbose_name_plural = "3. Estados"
        ordering = ["abbreviation", "name", "region"]
        unique_together = ['name', 'abbreviation']
        db_table = 'condominium_states'

    class Media:
        js = (
            'js/custom-parameters-states.js',
            )


@admin.register(Addresses)
class AddressesAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = AddressesForm
    list_display = ('street', 'number', 'neighborhood', 'city', 'state', 'is_active')
    search_fields = ('street', 'city', 'state')
    list_filter = ('state', 'city', 'is_active')
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': (
                'zip_code',
                'street',
                'number',
                'complement',
                'neighborhood',
                'city',
                'state',
                'country',
                'is_active',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    class Meta:
        verbose_name = "4. Endereço"
        verbose_name_plural = "4. Endereços"
        ordering = ["street", "number", "city", "state", "is_active", "created_at"]
        unique_together = ['street', 'number', 'neighborhood', 'city', 'state', 'zip_code']

    class Media:
        js = (
            'js/custom-parameters-address.js',
            )


@admin.register(TypesVisitorRestrictions)
class TypesVisitorRestrictionsAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = TypesVisitorRestrictionsForm
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )

    class Meta:
        verbose_name = "5. Tipo de Restrição para Visitante"
        verbose_name_plural = "5. Tipos de Restrição para Visitantes"
        ordering = ["description"]
        unique_together = ['description']
        db_table = 'personalities_typesvisitorrestrictions'

    class Media:
        js = (
            'js/custom-parameters-types-visitor-restrictions.js',
            )


@admin.register(ResidentType)
class ResidentTypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = ResidentTypeForm
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(DocumentType)
class DocumentTypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = DocumentTypeForm
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(InfractionsType)
class InfractionsTypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = InfractionsTypeForm
    list_display = ('description', 'infraction_type', 'is_active')
    search_fields = ('description',)
    list_filter = ('infraction_type', 'is_active',)
    ordering = ('description',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'infraction_type', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(MeterType)
class MeterTypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(AssetType)
class AssetTypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(AssetCategory)
class AssetCategoryAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(AssetStatus)
class AssetStatusAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(AssetStateCondition)
class AssetStateConditionAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(AssetBrand)
class AssetBrandAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(AssetMaintenanceFrequency)
class AssetMaintenanceFrequencyAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(BankAccountType)
class BankAccountTypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(Chartofaccountstype)
class ChartofaccountstypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('code', 'description', 'nature', 'is_active')
    search_fields = ('code', 'description')
    list_filter = ('nature', 'is_active')
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('code', 'description', 'nature', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(Accountingclasstypes)
class AccountingclasstypesAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('code', 'description', 'account_type', 'is_active')
    search_fields = ('code', 'description', 'account_type__description')
    list_filter = ('account_type', 'is_active')
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('code', 'description', 'account_type', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(ChartofaccountsMaingroup)
class ChartofaccountsMaingroupAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('code', 'description', 'account_class', 'is_active')
    search_fields = ('code', 'description', 'account_class__description')
    list_filter = ('account_class', 'is_active')
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('code', 'account_class', 'description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(ChartofaccountsSubgroup)
class ChartofaccountsSubgroupAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('code', 'description', 'main_group', 'is_active')
    search_fields = ('code', 'description', 'main_group__description')
    list_filter = ('main_group', 'is_active')
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('code', 'main_group', 'description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(ChartofaccountsStatus)
class ChartofaccountsStatusAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    list_display = ('description', 'is_active')
    search_fields = ('description',)
    list_filter = ('is_active',)
    list_per_page = 25
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(VotingType)
class VotingTypeAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = VotingTypeForm
    list_display = ('description', 'is_active', 'created_at', 'updated_at')
    list_display_links = ('description',)
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    empty_value_display = '-'

    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'classes': ('collapse',),
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(AssemblyStatus)
class AssemblyStatusAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = AssemblyStatusForm
    list_display = (
        'description', 'is_pending', 'is_running', 'is_complete',
        'is_active', 'created_at', 'updated_at',
    )
    list_display_links = ('description',)
    search_fields = ('description',)
    list_filter = ('is_pending', 'is_running', 'is_complete', 'is_active')
    ordering = ('description',)
    list_per_page = 25
    empty_value_display = '-'
    fieldsets = (
        ('Dados principais', {
            'fields': (
                'description',
                'is_pending',
                'is_running',
                'is_complete',
                'is_active',
            ),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(TopicOption)
class TopicOptionAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = TopicOptionForm
    list_display = ('description', 'is_active', 'created_at', 'updated_at')
    list_display_links = ('description',)
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    empty_value_display = '-'
    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(ConciergeServiceCategory)
class ConciergeServiceCategoryAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = ConciergeServiceCategoryForm
    list_display = ('description', 'is_active', 'created_at', 'updated_at')
    list_display_links = ('description',)
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    empty_value_display = '-'

    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'classes': ('collapse',),
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(CategoryPhone)
class CategoryPhoneAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = CategoryPhoneForm
    list_display = ('name', 'is_active')
    list_display_links = ('name',)
    search_fields = ('name',)
    list_filter = ('is_active',)
    ordering = ('name',)
    list_per_page = 25
    empty_value_display = '-'

    fieldsets = (
        ('Dados principais', {
            'fields': ('name', 'is_active'),
        }),
        ('Auditoria', {
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(TypesOfRental)
class TypesOfRentalAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = TypesOfRentalForm
    list_display = ('description', 'is_active', 'created_at', 'updated_at')
    list_display_links = ('description',)
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    empty_value_display = '-'

    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Limites', {
            'fields': ('numberOfAppointments', 'numberOfReservations'),
        }),
        ('Auditoria', {
            'classes': ('collapse',),
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(TypesOfMaintenanceReservations)
class TypesOfMaintenanceReservationsAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = TypesOfMaintenanceReservationsForm
    list_display = ('description', 'is_active', 'created_at', 'updated_at')
    list_display_links = ('description',)
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    empty_value_display = '-'

    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'classes': ('collapse',),
            'fields': AUDIT_FIELDS,
        }),
    )


@admin.register(FundFinancial)
class FundFinancialAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = FundFinancialForm
    list_display = (
        'description', 'condominium', 'is_active', 'created_at', 'updated_at',
    )
    list_display_links = ('description',)
    search_fields = (
        'description',
        'condominium__name',
        'condominium__code',
        'condominium__cnpj',
    )
    list_filter = ('condominium', 'is_active')
    ordering = ('description',)
    autocomplete_fields = ('condominium',)
    list_select_related = ('condominium',)
    list_per_page = 25
    empty_value_display = '-'

    fieldsets = (
        ('Dados principais', {
            'fields': ('condominium', 'description', 'is_active'),
        }),
        ('Auditoria', {
            'classes': ('collapse',),
            'fields': AUDIT_FIELDS,
        }),
    )

    class Media:
        css = {
            'all': ('css/fund_financial_admin.css',),
        }


@admin.register(FinancialTransaction)
class FinancialTransactionAdmin(ParameterAuditAdminMixin, admin.ModelAdmin):
    form = FinancialTransactionForm
    list_display = ('description', 'is_active', 'created_at', 'updated_at')
    list_display_links = ('description',)
    search_fields = ('description',)
    list_filter = ('is_active',)
    ordering = ('description',)
    list_per_page = 25
    empty_value_display = '-'

    fieldsets = (
        ('Dados principais', {
            'fields': ('description', 'is_active'),
        }),
        ('Auditoria', {
            'classes': ('collapse',),
            'fields': AUDIT_FIELDS,
        }),
    )
