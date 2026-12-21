import os

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.contrib.staticfiles import finders
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.templatetags.static import static
from django.urls import path
from django.utils import timezone
from django.utils.formats import date_format, number_format
from django.utils.html import format_html, format_html_join

from domains.financial.exceptions import (
    AccountsPayableError,
    AccountsReceivableError,
)
from domains.financial.repositories import FinancialRepository
from domains.residents.models import Resident

from .forms import (
    AccountsPayableForm,
    AccountsPayablePaymentForm,
    AccountsPayablePaymentFormSet,
    AccountsPayablePaymentInlineForm,
    AccountsReceivableForm,
    AccountsReceivableReceiptForm,
    AccountsReceivableReceiptFormSet,
    AccountsReceivableReceiptInlineForm,
    CashForm,
    CollectionForm,
    NewReleaseBillingForm,
    NewReleaseForm,
)
from .labels import paymaster_label
from .models import (
    Agreement, PaymentSlip, Cash, Collection, Shopping,
    Loan, NewRelease, Apportionment, BankTransfer,
    AccountsPayable, AccountsPayablePayment,
    AccountsReceivable, AccountsReceivableReceipt,
)
from .services import (
    AccountsPayableService,
    AccountsReceivableService,
    CashService,
    CollectionService,
    NewReleaseService,
)


def _attachments_links(attachments):
    """Renderiza anexos persistidos como links para o modo somente leitura."""
    links = [
        attachment
        for attachment in attachments
        if getattr(attachment, "file", None)
    ]
    if not links:
        return "-"
    return format_html_join(
        "",
        '<div><a href="{}" target="_blank" rel="noopener">{}</a></div>',
        (
            (
                attachment.file.url,
                attachment.file.name.rsplit("/", 1)[-1],
            )
            for attachment in links
        ),
    )


def _static_with_mtime(path):
    """URL estática com ``?v=<mtime>`` para invalidar o cache do navegador.

    Em desenvolvimento o Django serve arquivos estáticos sem hash. O mtime
    força o navegador a buscar a versão nova sempre que o arquivo mudar. Em
    produção, ``static()`` continua aplicando o hash do ManifestStaticFilesStorage.
    """
    url = static(path)
    try:
        absolute_path = finders.find(path)
        if absolute_path:
            url = f"{url}?v={int(os.path.getmtime(absolute_path))}"
    except (OSError, ValueError):
        pass
    return url


@admin.register(Agreement)
class AgreementAdmin(admin.ModelAdmin):
    pass

@admin.register(PaymentSlip)
class PaymentSlipAdmin(admin.ModelAdmin):
    pass

@admin.register(Shopping)
class ShoppingAdmin(admin.ModelAdmin):
    pass

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    pass


class ScopeMonthFilter(admin.SimpleListFilter):
    """Filtro de Competência exibido no formato ``MM-AAAA``."""

    title = "Competência"
    parameter_name = "scope"

    def lookups(self, request, model_admin):
        scopes = (
            model_admin.get_queryset(request)
            .exclude(scope__isnull=True)
            .values_list("scope", flat=True)
            .distinct()
            .order_by("-scope")
        )
        seen = set()
        lookups = []
        for scope in scopes:
            label = scope.strftime("%m-%Y")
            if label in seen:
                continue
            seen.add(label)
            lookups.append((label, label))
        return tuple(lookups)

    def queryset(self, request, queryset):
        value = self.value()
        if not value:
            return queryset
        try:
            month, year = value.split("-")
            return queryset.filter(
                scope__year=int(year),
                scope__month=int(month),
            )
        except (AttributeError, TypeError, ValueError):
            return queryset


@admin.register(Cash)
class CashAdmin(admin.ModelAdmin):
    """Administração do módulo 03. Caixa.

    Lançamentos são criados, consultados e excluídos. A edição é bloqueada
    para preservar o histórico do Livro Caixa. A auditoria é somente leitura
    e preenchida pelo servidor.
    """

    form = CashForm
    list_display = (
        "id",
        "cashAccount",
        "release_type_display",
        "transactionDate",
        "scope_display",
        "documentNumber",
        "value_display",
        "is_active",
    )
    list_display_links = ("id", "cashAccount")
    list_filter = (
        "releaseType",
        ScopeMonthFilter,
        "is_active",
        "cashAccount__condominium",
    )
    search_fields = (
        "cashAccount__cash_account",
        "cashAccount__condominium__name",
        "documentNumber",
        "notes",
    )
    autocomplete_fields = ("cashAccount",)
    readonly_fields = (
        "created_by",
        "updated_by",
        "created_at",
        "updated_at",
    )
    list_select_related = (
        "cashAccount",
        "cashAccount__condominium",
        "created_by",
        "updated_by",
    )
    list_per_page = 25
    ordering = ("-transactionDate", "-id")
    actions = ("excluir_lancamentos",)
    save_on_top = True
    jazzmin_section_order = ("Principal", "Auditoria")

    fieldsets = (
        (
            "Principal",
            {
                "fields": (
                    "cashAccount",
                    "releaseType",
                    "transactionDate",
                    "scope",
                    "documentNumber",
                    "value",
                    "notes",
                ),
            },
        ),
        (
            "Auditoria",
            {
                "fields": (
                    "is_active",
                    "created_by",
                    "updated_by",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    @property
    def media(self):
        extra = "" if settings.DEBUG else ".min"
        return super().media + forms.Media(
            css={"all": ("css/cash_admin.css",)},
            js=(
                f"admin/js/vendor/jquery/jquery{extra}.js",
                "js/jquery.mask.min.js",
                "admin/js/jquery.init.js",
                _static_with_mtime("js/cash_admin.js"),
            ),
        )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "cashAccount",
            "cashAccount__condominium",
            "created_by",
            "updated_by",
        )

    def has_change_permission(self, request, obj=None):
        if obj is not None:
            return False
        return super().has_change_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        if obj is not None:
            return [field.name for field in self.model._meta.fields]
        return super().get_readonly_fields(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    def save_model(self, request, obj, form, change):
        CashService.save_instance(
            obj,
            user=request.user,
            is_new=not change,
        )

    def delete_model(self, request, obj):
        CashService.delete_instance(obj, user=request.user)

    @admin.action(
        description="Excluir lançamentos selecionados",
        permissions=("delete",),
    )
    def excluir_lancamentos(self, request, queryset):
        results = CashService.delete_many(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "excluído(s)")

    def _report_results(self, request, results, success_label):
        successes = [
            result["id"] for result in results if result["success"]
        ]
        failures = [
            result for result in results if not result["success"]
        ]

        if successes:
            ids = ", ".join(str(pk) for pk in successes)
            self.message_user(
                request,
                f"{len(successes)} registro(s) {success_label}: "
                f"IDs {ids}.",
                messages.SUCCESS,
            )

        for failure in failures:
            self.message_user(
                request,
                f"ID {failure['id']}: {failure['reason']}",
                messages.WARNING,
            )

    @admin.display(description="Tipo", ordering="releaseType")
    def release_type_display(self, obj):
        return obj.get_releaseType_display()

    @admin.display(description="Competência", ordering="scope")
    def scope_display(self, obj):
        if not obj.scope:
            return "-"
        return date_format(obj.scope, "F/Y").capitalize()

    @admin.display(description="Valor", ordering="value")
    def value_display(self, obj):
        if obj.value is None:
            return "-"
        return number_format(obj.value, 2, force_grouping=True)


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    """Administração do módulo 04. Cobranças.

    A edição é permitida somente em ``A vencer`` e com a cobrança ativa. O
    saldo, o total, o status e a auditoria são somente leitura. As ações em
    lote revalidam cada item no servidor e reportam ID e motivo.
    """

    form = CollectionForm
    list_display = (
        "id",
        "condominium",
        "billingDate",
        "title",
        "scope_display",
        "dueDate",
        "total_display",
        "balance_display",
        "status_display",
        "is_active",
    )
    list_display_links = ("id",)
    list_filter = (
        "status",
        ScopeMonthFilter,
        "is_active",
        "condominium__condominium",
    )
    search_fields = (
        "title",
        "condominium__unit_number",
        "condominium__tower",
        "condominium__condominium__name",
        "financialOperations__description",
        "chartOfAccounts__account_code",
        "chartOfAccounts__account_name",
        "cashAccount__cash_account",
        "cashAccount__condominium__name",
    )
    autocomplete_fields = (
        "condominium",
        "financialOperations",
        "chartOfAccounts",
        "cashAccount",
    )
    readonly_fields = (
        "billingDate",
        "discountAmount",
        "fineAmount",
        "interestAmount",
        "chargesAmount",
        "totalAmount",
        "balance",
        "status_display",
        "errorStatus",
        "composition_table",
        "created_by",
        "updated_by",
        "created_at",
        "updated_at",
    )
    list_select_related = (
        "condominium",
        "condominium__condominium",
        "financialOperations",
        "chartOfAccounts",
        "cashAccount",
        "created_by",
        "updated_by",
    )
    list_per_page = 25
    ordering = ("-billingDate", "-id")
    actions = (
        "atualizar_cobranca",
        "excluir_cobrancas",
    )
    save_on_top = True

    # Jazzmin: a aba Auditoria deve ser a última.
    jazzmin_section_order = (
        "Principal",
        "Composição",
        "Auditoria",
    )

    fieldsets = (
        (
            "Principal",
            {
                "fields": (
                    "condominium",
                    "billingDate",
                    "title",
                    "scope",
                    "originalValue",
                    "discountPercent",
                    "discountDeadline",
                    "discountAmount",
                    "penaltyPercent",
                    "fineAmount",
                    "feesPercent",
                    "interestAmount",
                    "chargesPercent",
                    "chargesAmount",
                    "dueDate",
                    "financialOperations",
                    "chartOfAccounts",
                    "cashAccount",
                    "totalAmount",
                    "balance",
                ),
            },
        ),
        (
            "Composição",
            {
                "fields": ("composition_table",),
            },
        ),
        (
            "Auditoria",
            {
                "fields": (
                    "is_active",
                    "status_display",
                    "errorStatus",
                    "created_by",
                    "updated_by",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    @property
    def media(self):
        extra = "" if settings.DEBUG else ".min"
        return super().media + forms.Media(
            js=(
                f"admin/js/vendor/jquery/jquery{extra}.js",
                "js/jquery.mask.min.js",
                "admin/js/jquery.init.js",
                _static_with_mtime("js/collection_admin.js"),
            ),
        )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "condominium",
            "condominium__condominium",
            "financialOperations",
            "chartOfAccounts",
            "cashAccount",
            "created_by",
            "updated_by",
        )

    def has_change_permission(self, request, obj=None):
        if obj is not None and not CollectionService.can_edit(obj):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None:
            if not CollectionService.can_delete(obj):
                return False
            if obj.new_releases.exists():
                return False
            if obj.accountsReceivable_id:
                return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    def save_model(self, request, obj, form, change):
        CollectionService.save_instance(
            obj,
            user=request.user,
            is_new=not change,
        )

    def delete_model(self, request, obj):
        CollectionService.delete_instance(obj, user=request.user)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            if not CollectionService.can_delete(obj):
                raise PermissionDenied(
                    "Não é permitido excluir cobranças que não estejam em "
                    "'A vencer'."
                )
            if obj.new_releases.exists():
                raise PermissionDenied(
                    "Não é permitido excluir cobranças com lançamentos "
                    "vinculados."
                )
            if obj.accountsReceivable_id:
                raise PermissionDenied(
                    "Não é permitido excluir cobranças vinculadas a uma "
                    "conta a receber."
                )
        super().delete_queryset(request, queryset)

    @admin.action(
        description="Atualizar Cobrança",
        permissions=("change",),
    )
    def atualizar_cobranca(self, request, queryset):
        results = CollectionService.update_collections(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "atualizada(s)")

    @admin.action(
        description="Excluir cobranças selecionadas",
        permissions=("delete",),
    )
    def excluir_cobrancas(self, request, queryset):
        results = CollectionService.delete_many(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "excluída(s)")

    def _report_results(self, request, results, success_label):
        successes = [
            result["id"] for result in results if result["success"]
        ]
        failures = [
            result for result in results if not result["success"]
        ]

        if successes:
            ids = ", ".join(str(pk) for pk in successes)
            self.message_user(
                request,
                f"{len(successes)} registro(s) {success_label}: "
                f"IDs {ids}.",
                messages.SUCCESS,
            )

        for failure in failures:
            self.message_user(
                request,
                f"ID {failure['id']}: {failure['reason']}",
                messages.WARNING,
            )

    @admin.display(description="Competência", ordering="scope")
    def scope_display(self, obj):
        if not obj.scope:
            return "-"
        return date_format(obj.scope, "F/Y").capitalize()

    @admin.display(description="Valor total", ordering="totalAmount")
    def total_display(self, obj):
        if obj.totalAmount is None:
            return "-"
        return number_format(obj.totalAmount, 2, force_grouping=True)

    @admin.display(description="Saldo", ordering="balance")
    def balance_display(self, obj):
        return number_format(obj.balance, 2, force_grouping=True)

    @admin.display(description="Status", ordering="status")
    def status_display(self, obj=None):
        if obj is None:
            return Collection.Status.TO_BE_WON.label
        return obj.get_status_display()

    @admin.display(description="Lançamentos vinculados")
    def composition_table(self, obj=None):
        if obj is None or not obj.pk:
            return "-"

        releases = FinancialRepository.get_collection_new_releases(obj.pk)
        if not releases:
            return format_html(
                '<p class="text-muted mb-0">{}</p>',
                "Nenhum lançamento vinculado.",
            )

        body = format_html_join(
            "",
            (
                "<tr><td>{}</td>"
                '<td><span class="text-truncate d-inline-block" '
                'style="max-width: 220px" title="{}">{}</span></td>'
                "<td>{}</td><td>{}</td>"
                '<td><span class="text-truncate d-inline-block" '
                'style="max-width: 220px" title="{}">{}</span></td>'
                "<td>{}</td><td>{}</td></tr>"
            ),
            (
                (
                    release.pk,
                    release.condominium,
                    release.condominium,
                    date_format(release.launchDate, "d/m/Y"),
                    release.scope.strftime("%m/%Y") if release.scope else "-",
                    release.title,
                    release.title,
                    release.get_launchType_display(),
                    (
                        number_format(
                            release.value, 2, force_grouping=True
                        )
                        if release.value is not None
                        else "-"
                    ),
                )
                for release in releases
            ),
        )

        return format_html(
            '<div class="table-responsive"><table class="table table-sm '
            'table-striped align-middle mb-0"><thead><tr>'
            "<th>ID</th><th>Condomínio/Unidade</th><th>Data</th>"
            "<th>Competência</th><th>Título</th><th>Tipo</th><th>Valor</th>"
            "</tr></thead><tbody>{}</tbody></table></div>",
            body,
        )


class AccountsPayablePaymentInline(admin.TabularInline):
    """Pagamentos da conta a pagar, recalculados no ``save_formset``."""

    model = AccountsPayablePayment
    form = AccountsPayablePaymentInlineForm
    formset = AccountsPayablePaymentFormSet
    extra = 1
    can_delete = False
    fields = (
        "financialTransaction",
        "creditDate",
        "amountCredit",
        "fileCredit",
    )
    verbose_name = "Pagamento"
    verbose_name_plural = "Pagamento"

    @admin.display(description="Arquivo do Documento")
    def fileCredit(self, obj):
        """Exibe os anexos do pagamento no modo somente leitura.

        Em edição o formulário declara o campo ``fileCredit`` e ele tem
        precedência; no modo de visualização o Admin torna todos os campos
        somente leitura e este método apresenta os arquivos persistidos.
        """
        return _attachments_links(obj.attachments.all())

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        return fields

    def has_add_permission(self, request, obj=None):
        if obj is not None and not AccountsPayableService.can_settle(obj):
            return False
        return super().has_add_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        if obj is not None and not AccountsPayableService.can_settle(obj):
            return [field.name for field in self.model._meta.fields]
        return super().get_readonly_fields(request, obj)


@admin.register(AccountsPayable)
class AccountsPayableAdmin(admin.ModelAdmin):
    """Administração do módulo 12. Contas a Pagar.

    A edição é permitida somente em ``A vencer`` e com a conta ativa. O
    saldo, o total, o status e a auditoria são somente leitura. As ações em
    lote revalidam cada item no servidor e reportam ID e motivo.
    """

    form = AccountsPayableForm
    inlines = (AccountsPayablePaymentInline,)
    list_display = (
        "id",
        "condominium",
        "paymaster",
        "title",
        "recordDate",
        "scope_display",
        "dueDate",
        "total_display",
        "balance_display",
        "status_display",
        "is_active",
    )
    list_display_links = ("id",)
    list_filter = (
        "status",
        ScopeMonthFilter,
        "is_active",
        "condominium",
        "paymaster",
    )
    search_fields = (
        "title",
        "documentNumber",
        "paymaster__name",
        "paymaster__cpf_cnpj",
        "condominium__name",
        "condominium__cnpj",
        "chartOfAccounts__account_code",
        "chartOfAccounts__account_name",
        "financialOperations__description",
    )
    autocomplete_fields = (
        "condominium",
        "paymaster",
        "financialOperations",
        "chartOfAccounts",
        "cashAccount",
    )
    readonly_fields = (
        "recordDate",
        "discountAmount",
        "fineAmount",
        "interestAmount",
        "chargesAmount",
        "totalAmount",
        "balance",
        "status_display",
        "errorStatus",
        "created_by",
        "updated_by",
        "created_at",
        "updated_at",
    )
    list_select_related = (
        "condominium",
        "paymaster",
        "financialOperations",
        "chartOfAccounts",
        "cashAccount",
        "created_by",
        "updated_by",
    )
    list_per_page = 25
    ordering = ("-dueDate", "-id")
    actions = (
        "atualizar_contas_pagar",
        "efetuar_pagamento",
        "excluir_contas_pagar",
    )
    save_on_top = True

    # Jazzmin: a aba Auditoria deve ser a última, depois do inline Pagamento.
    jazzmin_section_order = (
        "Principal",
        "Pagamento",
        "Auditoria",
    )

    fieldsets = (
        (
            "Principal",
            {
                "fields": (
                    "condominium",
                    "paymaster",
                    "financialOperations",
                    "title",
                    "recordDate",
                    "dueDate",
                    "scope",
                    "documentNumber",
                    "originalValue",
                    "discountPercent",
                    "discountAmount",
                    "penaltyPercent",
                    "fineAmount",
                    "feesPercent",
                    "interestAmount",
                    "chargesPercent",
                    "chargesAmount",
                    "totalAmount",
                    "balance",
                    "file",
                    "chartOfAccounts",
                    "cashAccount",
                ),
            },
        ),
        (
            "Auditoria",
            {
                "fields": (
                    "is_active",
                    "status_display",
                    "errorStatus",
                    "created_by",
                    "updated_by",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    @property
    def media(self):
        extra = "" if settings.DEBUG else ".min"
        return super().media + forms.Media(
            js=(
                f"admin/js/vendor/jquery/jquery{extra}.js",
                f"admin/js/vendor/select2/select2.full{extra}.js",
                "js/jquery.mask.min.js",
                "admin/js/jquery.init.js",
                _static_with_mtime("js/accounts_payable_admin.js"),
            ),
        )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "condominium",
            "paymaster",
            "financialOperations",
            "chartOfAccounts",
            "cashAccount",
            "created_by",
            "updated_by",
        )

    def has_change_permission(self, request, obj=None):
        if obj is not None and not AccountsPayableService.can_edit(obj):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None:
            if not AccountsPayableService.can_delete(obj):
                return False
            if obj.payments.exists():
                return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    def save_model(self, request, obj, form, change):
        AccountsPayableService.save_instance(
            obj,
            user=request.user,
            is_new=not change,
        )
        form.persist_attachments(obj, request.user)

    def delete_model(self, request, obj):
        AccountsPayableService.delete_instance(obj, user=request.user)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            if not AccountsPayableService.can_delete(obj):
                raise PermissionDenied(
                    "Não é permitido excluir contas a pagar que não estejam "
                    "em 'A vencer'."
                )
            if obj.payments.exists():
                raise PermissionDenied(
                    "Não é permitido excluir contas a pagar com pagamentos "
                    "vinculados."
                )
        super().delete_queryset(request, queryset)

    def save_formset(self, request, form, formset, change):
        new_forms = [
            inline_form
            for inline_form in formset.forms
            if inline_form.cleaned_data and not inline_form.instance.pk
        ]
        instances = formset.save(commit=False)
        for instance in formset.deleted_objects:
            instance.delete()
        for instance in instances:
            if isinstance(instance, AccountsPayablePayment):
                if instance.pk is None:
                    instance.created_by = request.user
                instance.updated_by = request.user
            instance.save()
        formset.save_m2m()

        for inline_form in new_forms:
            inline_form.persist_attachments(
                inline_form.instance,
                request.user,
            )

        if form.instance.pk:
            AccountsPayableService.recalculate(
                form.instance,
                user=request.user,
            )

    @admin.action(
        description="Atualizar Contas a Pagar",
        permissions=("change",),
    )
    def atualizar_contas_pagar(self, request, queryset):
        results = AccountsPayableService.update_accounts_payable(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "atualizada(s)")

    @admin.action(
        description="Excluir contas a pagar selecionadas",
        permissions=("delete",),
    )
    def excluir_contas_pagar(self, request, queryset):
        results = AccountsPayableService.delete_many(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "excluída(s)")

    @admin.action(
        description="Efetuar Pagamento",
        permissions=("change",),
    )
    def efetuar_pagamento(self, request, queryset):
        selected_ids = request.POST.getlist("_selected_action") or [
            str(pk) for pk in queryset.values_list("pk", flat=True)
        ]
        accounts_payables = AccountsPayable.objects.filter(
            pk__in=selected_ids
        ).select_related(
            "condominium",
            "paymaster",
        ).order_by("id")

        if "apply" in request.POST:
            form = AccountsPayablePaymentForm(
                request.POST,
                request.FILES,
                accounts_payables=accounts_payables,
            )
            if form.is_valid():
                data = form.cleaned_data
                try:
                    AccountsPayableService.register_payment(
                        data["accountsPayable"],
                        data["financialTransaction"],
                        data["creditDate"],
                        data["amountCredit"],
                        files=data["fileCredit"],
                        user=request.user,
                    )
                except AccountsPayableError as exc:
                    self.message_user(
                        request,
                        str(exc),
                        messages.ERROR,
                    )
                else:
                    self.message_user(
                        request,
                        "Pagamento registrado para a conta a pagar "
                        f"#{data['accountsPayable'].pk}.",
                        messages.SUCCESS,
                    )
                    return redirect(
                        "admin:financial_accountspayable_changelist"
                    )
        else:
            form = AccountsPayablePaymentForm(
                accounts_payables=accounts_payables,
                initial={"creditDate": timezone.localdate()},
            )

        context = {
            **self.admin_site.each_context(request),
            "title": "Efetuar pagamento",
            "form": form,
            "selected_ids": selected_ids,
            "opts": self.model._meta,
            "action": "efetuar_pagamento",
        }
        return TemplateResponse(
            request,
            "admin/financial/accounts_payable_payment.html",
            context,
        )

    def _report_results(self, request, results, success_label):
        successes = [
            result["id"] for result in results if result["success"]
        ]
        failures = [
            result for result in results if not result["success"]
        ]

        if successes:
            ids = ", ".join(str(pk) for pk in successes)
            self.message_user(
                request,
                f"{len(successes)} registro(s) {success_label}: "
                f"IDs {ids}.",
                messages.SUCCESS,
            )

        for failure in failures:
            self.message_user(
                request,
                f"ID {failure['id']}: {failure['reason']}",
                messages.WARNING,
            )

    @admin.display(description="Competência", ordering="scope")
    def scope_display(self, obj):
        if not obj.scope:
            return "-"
        return date_format(obj.scope, "F/Y").capitalize()

    @admin.display(description="Valor total", ordering="totalAmount")
    def total_display(self, obj):
        if obj.totalAmount is None:
            return "-"
        return number_format(obj.totalAmount, 2, force_grouping=True)

    @admin.display(description="Saldo", ordering="balance")
    def balance_display(self, obj):
        return number_format(obj.balance, 2, force_grouping=True)

    @admin.display(description="Status", ordering="status")
    def status_display(self, obj=None):
        if obj is None:
            return AccountsPayable.Status.TO_BE_WON.label
        return obj.get_status_display()

    @admin.display(description="Anexos")
    def file(self, obj):
        """Exibe os anexos da conta a pagar no modo somente leitura.

        Em edição o formulário declara o campo ``file`` (upload múltiplo) e
        ele tem precedência; no modo de visualização o Admin torna todos os
        campos somente leitura e este método apresenta os arquivos
        persistidos.
        """
        return _attachments_links(obj.attachments.all())


@admin.register(NewRelease)
class NewReleaseAdmin(admin.ModelAdmin):
    """Administração do módulo 07. Lançamentos.

    Edição e exclusão são permitidas somente em ``Lançamento``. ``Cobrança``
    fica bloqueada inclusive contra POST manipulado e ações em lote. A ação
    ``Gerar Cobrança`` abre um formulário com os dados da cobrança, seleciona
    a competência atual, cria a cobrança por unidade, vincula os lançamentos
    e só então muda o status para ``Cobrança``, reportando cada item.
    """

    form = NewReleaseForm
    list_display = (
        "id",
        "condominium",
        "paymaster",
        "title",
        "scope_display",
        "launchDate",
        "chartOfAccounts",
        "fund",
        "launch_type_display",
        "value_display",
        "status_display",
        "is_active",
    )
    list_display_links = ("id", "title")
    list_filter = (
        "status",
        ScopeMonthFilter,
        "launchType",
        "is_active",
        "condominium__condominium",
        "fund",
        "chartOfAccounts",
    )
    search_fields = (
        "title",
        "paymaster__name",
        "condominium__unit_number",
        "condominium__tower",
        "condominium__condominium__name",
        "chartOfAccounts__account_code",
        "chartOfAccounts__account_name",
        "fund__description",
    )
    autocomplete_fields = ("condominium", "chartOfAccounts", "fund")
    readonly_fields = (
        "status_display",
        "created_by",
        "updated_by",
        "created_at",
        "updated_at",
    )
    list_select_related = (
        "condominium",
        "condominium__condominium",
        "paymaster",
        "chartOfAccounts",
        "fund",
        "created_by",
        "updated_by",
    )
    list_per_page = 25
    ordering = ("-launchDate", "-id")
    actions = ("gerar_cobranca", "excluir_lancamentos")
    save_on_top = True

    fieldsets = (
        (
            "Principal",
            {
                "fields": (
                    "condominium",
                    "paymaster",
                    "launchDate",
                    "scope",
                    "title",
                    "chartOfAccounts",
                    "fund",
                    "launchType",
                    "value",
                    "notes",
                ),
            },
        ),
        (
            "Auditoria",
            {
                "fields": (
                    "is_active",
                    "status_display",
                    "created_by",
                    "updated_by",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    @property
    def media(self):
        # A versão é calculada a cada requisição para invalidar o cache do
        # navegador assim que o arquivo JS mudar, sem exigir reinício do servidor.
        extra = "" if settings.DEBUG else ".min"
        return super().media + forms.Media(
            css={"all": ("css/newrelease_admin.css",)},
            js=(
                f"admin/js/vendor/jquery/jquery{extra}.js",
                f"admin/js/vendor/select2/select2.full{extra}.js",
                "js/jquery.mask.min.js",
                "admin/js/jquery.init.js",
                _static_with_mtime("js/newrelease_admin.js"),
            ),
        )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "condominium",
            "condominium__condominium",
            "paymaster",
            "chartOfAccounts",
            "fund",
            "created_by",
            "updated_by",
        )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "residents-by-unit/",
                self.admin_site.admin_view(self.residents_by_unit),
                name="financial_newrelease_residents_by_unit",
            ),
        ]
        return custom_urls + urls

    def residents_by_unit(self, request):
        """Endpoint AJAX usado pelo select dependente de pagador."""
        allowed = (
            self.has_view_permission(request)
            or self.has_add_permission(request)
            or self.has_change_permission(request)
        )
        if not allowed:
            raise PermissionDenied

        unit_id = request.GET.get("unit_id")
        if not unit_id:
            return JsonResponse(
                {
                    "results": [],
                    "message": "Unidade não informada.",
                },
                status=400,
            )

        try:
            unit_id = int(unit_id)
        except (TypeError, ValueError):
            return JsonResponse(
                {
                    "results": [],
                    "message": "Unidade inválida.",
                },
                status=400,
            )

        residents = (
            Resident.objects.filter(unit_id=unit_id, is_active=True)
            .select_related("unit", "unit__condominium", "type_of_resident")
            .order_by("name")
        )
        results = [
            {"id": resident.pk, "text": paymaster_label(resident)}
            for resident in residents
        ]
        return JsonResponse({"results": results})

    def has_change_permission(self, request, obj=None):
        if (
            obj is not None
            and obj.status != NewRelease.Status.LANCAMENTO
        ):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if (
            obj is not None
            and obj.status != NewRelease.Status.LANCAMENTO
        ):
            return False
        return super().has_delete_permission(request, obj)

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        if (
            obj is not None
            and obj.status != NewRelease.Status.LANCAMENTO
        ):
            readonly = ["status_display"] + [
                field.name for field in self.model._meta.fields
            ]
        return readonly

    def get_actions(self, request):
        actions = super().get_actions(request)
        # O delete_selected padrão não revalida has_delete_permission por
        # objeto. A exclusão em lote é feita pela ação abaixo, com savepoint
        # por item e relatório individual.
        actions.pop("delete_selected", None)
        return actions

    def save_model(self, request, obj, form, change):
        NewReleaseService.save_instance(
            obj,
            user=request.user,
            is_new=not change,
        )

    def delete_model(self, request, obj):
        NewReleaseService.delete_instance(obj, user=request.user)

    def delete_queryset(self, request, queryset):
        blocked = list(
            queryset.exclude(status=NewRelease.Status.LANCAMENTO)
            .values_list("pk", flat=True)
        )
        if blocked:
            raise PermissionDenied(
                "Não é permitido excluir lançamentos em Cobrança: "
                + ", ".join(str(pk) for pk in blocked)
            )
        super().delete_queryset(request, queryset)

    @admin.action(
        description="Gerar Cobrança",
        permissions=("change",),
    )
    def gerar_cobranca(self, request, queryset):
        selected_ids = request.POST.getlist("_selected_action") or [
            str(pk) for pk in queryset.values_list("pk", flat=True)
        ]
        valid_ids = []
        for raw_id in selected_ids:
            try:
                valid_ids.append(int(raw_id))
            except (TypeError, ValueError):
                continue
        releases = list(
            NewRelease.objects.filter(pk__in=valid_ids)
            .select_related(
                "condominium",
                "condominium__condominium",
                "chartOfAccounts",
            )
            .order_by(
                "condominium_id",
                "scope",
                "launchType",
                "launchDate",
                "pk",
            )
        )

        if "apply" in request.POST:
            form = NewReleaseBillingForm(request.POST, releases=releases)
            if form.is_valid():
                data = form.cleaned_data
                results = NewReleaseService.generate_billing(
                    selected_ids,
                    user=request.user,
                    title=data.get("title") or "",
                    discount_percent=data.get("discountPercent"),
                    discount_amount=data.get("discountAmount"),
                    penalty_percent=data.get("penaltyPercent"),
                    fees_percent=data.get("feesPercent"),
                    charges_percent=data.get("chargesPercent"),
                    due_date=data.get("dueDate"),
                    discount_deadline=data.get("discountDeadline"),
                    financial_operation=data.get("financialOperations"),
                    cash_account=data.get("cashAccount"),
                    chart_of_accounts=data.get("chartOfAccounts"),
                )
                self._report_results(request, results, "cobrança gerada")
                return redirect(
                    "admin:financial_newrelease_changelist"
                )
        else:
            form = NewReleaseBillingForm(releases=releases)

        context = {
            **self.admin_site.each_context(request),
            "title": "Gerar cobrança",
            "form": form,
            "selected_ids": selected_ids,
            "releases": releases,
            "original_total": (
                str(form.original_total)
                if form.original_total is not None
                else ""
            ),
            "today": timezone.localdate().isoformat(),
            "opts": self.model._meta,
            "action": "gerar_cobranca",
        }
        return TemplateResponse(
            request,
            "admin/financial/newrelease_billing.html",
            context,
        )

    @admin.action(
        description="Excluir lançamentos selecionados",
        permissions=("delete",),
    )
    def excluir_lancamentos(self, request, queryset):
        results = NewReleaseService.delete_many(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "excluído(s)")

    def _report_results(self, request, results, success_label):
        successes = [
            result["id"] for result in results if result["success"]
        ]
        failures = [
            result for result in results if not result["success"]
        ]

        if successes:
            ids = ", ".join(str(pk) for pk in successes)
            self.message_user(
                request,
                f"{len(successes)} registro(s) {success_label}: "
                f"IDs {ids}.",
                messages.SUCCESS,
            )

        for failure in failures:
            self.message_user(
                request,
                f"ID {failure['id']}: {failure['reason']}",
                messages.WARNING,
            )

    @admin.display(description="Competência", ordering="scope")
    def scope_display(self, obj):
        if not obj.scope:
            return "-"
        return date_format(obj.scope, "F/Y").capitalize()

    @admin.display(description="Tipo", ordering="launchType")
    def launch_type_display(self, obj):
        return obj.get_launchType_display()

    @admin.display(description="Valor", ordering="value")
    def value_display(self, obj):
        if obj.value is None:
            return "-"
        return number_format(obj.value, 2, force_grouping=True)

    @admin.display(description="Status", ordering="status")
    def status_display(self, obj=None):
        if obj is None:
            return NewRelease.Status.LANCAMENTO.label
        return obj.get_status_display()

@admin.register(Apportionment)
class ApportionmentAdmin(admin.ModelAdmin):
    pass

@admin.register(BankTransfer)
class BankTransferAdmin(admin.ModelAdmin):
    pass


class AccountsReceivableReceiptInline(admin.TabularInline):
    """Recebimentos da conta a receber, recalculados no ``save_formset``."""

    model = AccountsReceivableReceipt
    form = AccountsReceivableReceiptInlineForm
    formset = AccountsReceivableReceiptFormSet
    extra = 1
    can_delete = False
    fields = (
        "financialTransaction",
        "creditDate",
        "amountCredit",
        "fileCredit",
    )
    verbose_name = "Recebimento"
    verbose_name_plural = "Recebimento"

    @admin.display(description="Arquivo do Documento")
    def fileCredit(self, obj):
        """Exibe os anexos do recebimento no modo somente leitura."""
        return _attachments_links(obj.attachments.all())

    def has_add_permission(self, request, obj=None):
        if obj is not None and not AccountsReceivableService.can_settle(obj):
            return False
        return super().has_add_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        if obj is not None and not AccountsReceivableService.can_settle(obj):
            return [field.name for field in self.model._meta.fields]
        return super().get_readonly_fields(request, obj)


@admin.register(AccountsReceivable)
class AccountsReceivableAdmin(admin.ModelAdmin):
    """Administração do módulo 13. Contas a Receber.

    A edição é permitida somente em ``A vencer`` e com a conta ativa. O
    saldo, o total, o status e a auditoria são somente leitura. As ações em
    lote revalidam cada item no servidor e reportam ID e motivo.
    """

    form = AccountsReceivableForm
    inlines = (AccountsReceivableReceiptInline,)
    list_display = (
        "id",
        "condominium",
        "paymaster",
        "title",
        "receivedDate",
        "scope_display",
        "dueDate",
        "total_display",
        "balance_display",
        "status_display",
        "is_active",
    )
    list_display_links = ("id",)
    list_filter = (
        "status",
        ScopeMonthFilter,
        "is_active",
        "condominium",
        "paymaster",
    )
    search_fields = (
        "title",
        "documentNumber",
        "paymaster__name",
        "paymaster__cpf_cnpj",
        "condominium__name",
        "condominium__cnpj",
        "chartOfAccounts__account_code",
        "chartOfAccounts__account_name",
        "financialOperations__description",
    )
    autocomplete_fields = (
        "condominium",
        "paymaster",
        "financialOperations",
        "chartOfAccounts",
        "cashAccount",
    )
    readonly_fields = (
        "receivedDate",
        "discountAmount",
        "fineAmount",
        "interestAmount",
        "chargesAmount",
        "totalAmount",
        "balance",
        "status_display",
        "errorStatus",
        "composition_table",
        "created_by",
        "updated_by",
        "created_at",
        "updated_at",
    )
    list_select_related = (
        "condominium",
        "paymaster",
        "financialOperations",
        "chartOfAccounts",
        "cashAccount",
        "created_by",
        "updated_by",
    )
    list_per_page = 25
    ordering = ("-dueDate", "-id")
    actions = (
        "atualizar_contas_receber",
        "efetuar_recebimento",
        "excluir_contas_receber",
    )
    save_on_top = True

    # Jazzmin: a aba Composição vem depois de Principal e Auditoria é a última.
    jazzmin_section_order = (
        "Principal",
        "Composição",
        "Recebimento",
        "Auditoria",
    )

    fieldsets = (
        (
            "Principal",
            {
                "fields": (
                    "condominium",
                    "paymaster",
                    "financialOperations",
                    "title",
                    "receivedDate",
                    "dueDate",
                    "scope",
                    "documentNumber",
                    "originalValue",
                    "discountPercent",
                    "discountAmount",
                    "penaltyPercent",
                    "fineAmount",
                    "feesPercent",
                    "interestAmount",
                    "chargesPercent",
                    "chargesAmount",
                    "totalAmount",
                    "balance",
                    "file",
                    "chartOfAccounts",
                    "cashAccount",
                ),
            },
        ),
        (
            "Composição",
            {
                "fields": (
                    "receivableCollection",
                    "composition_table",
                ),
            },
        ),
        (
            "Auditoria",
            {
                "fields": (
                    "is_active",
                    "status_display",
                    "errorStatus",
                    "created_by",
                    "updated_by",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    @property
    def media(self):
        extra = "" if settings.DEBUG else ".min"
        return super().media + forms.Media(
            js=(
                f"admin/js/vendor/jquery/jquery{extra}.js",
                f"admin/js/vendor/select2/select2.full{extra}.js",
                "js/jquery.mask.min.js",
                "admin/js/jquery.init.js",
                _static_with_mtime("js/accounts_receivable_admin.js"),
            ),
        )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "condominium",
            "paymaster",
            "financialOperations",
            "chartOfAccounts",
            "cashAccount",
            "created_by",
            "updated_by",
        )

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if (
            obj is not None
            and not self.has_change_permission(request, obj)
        ):
            return tuple(
                (
                    name,
                    {
                        **options,
                        "fields": tuple(
                            field
                            for field in options.get("fields", ())
                            if field != "receivableCollection"
                        ),
                    },
                )
                for name, options in fieldsets
            )
        return fieldsets

    def has_change_permission(self, request, obj=None):
        if obj is not None and not AccountsReceivableService.can_edit(obj):
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        if obj is not None:
            if not AccountsReceivableService.can_delete(obj):
                return False
            if obj.receipts.exists():
                return False
            if obj.collections.exists():
                return False
        return super().has_delete_permission(request, obj)

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    def save_model(self, request, obj, form, change):
        AccountsReceivableService.save_instance(
            obj,
            user=request.user,
            is_new=not change,
        )
        AccountsReceivableService.sync_collections(
            obj,
            form.cleaned_data.get("receivableCollection") or [],
            user=request.user,
            is_new=not change,
        )
        form.persist_attachments(obj, request.user)

    def delete_model(self, request, obj):
        AccountsReceivableService.delete_instance(obj, user=request.user)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            if not AccountsReceivableService.can_delete(obj):
                raise PermissionDenied(
                    "Não é permitido excluir contas a receber que não "
                    "estejam em 'A vencer'."
                )
            if obj.receipts.exists():
                raise PermissionDenied(
                    "Não é permitido excluir contas a receber com "
                    "recebimentos vinculados."
                )
            if obj.collections.exists():
                raise PermissionDenied(
                    "Não é permitido excluir contas a receber com "
                    "cobranças vinculadas."
                )
        super().delete_queryset(request, queryset)

    def save_formset(self, request, form, formset, change):
        new_forms = [
            inline_form
            for inline_form in formset.forms
            if inline_form.cleaned_data and not inline_form.instance.pk
        ]
        instances = formset.save(commit=False)
        for instance in formset.deleted_objects:
            instance.delete()
        for instance in instances:
            if isinstance(instance, AccountsReceivableReceipt):
                if instance.pk is None:
                    instance.created_by = request.user
                instance.updated_by = request.user
            instance.save()
        formset.save_m2m()

        for inline_form in new_forms:
            inline_form.persist_attachments(
                inline_form.instance,
                request.user,
            )

        if form.instance.pk:
            AccountsReceivableService.recalculate(
                form.instance,
                user=request.user,
            )

    @admin.action(
        description="Atualizar Contas a Receber",
        permissions=("change",),
    )
    def atualizar_contas_receber(self, request, queryset):
        results = AccountsReceivableService.update_accounts_receivable(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "atualizada(s)")

    @admin.action(
        description="Excluir contas a receber selecionadas",
        permissions=("delete",),
    )
    def excluir_contas_receber(self, request, queryset):
        results = AccountsReceivableService.delete_many(
            list(queryset.values_list("pk", flat=True)),
            user=request.user,
        )
        self._report_results(request, results, "excluída(s)")

    @admin.action(
        description="Efetuar Recebimento",
        permissions=("change",),
    )
    def efetuar_recebimento(self, request, queryset):
        selected_ids = request.POST.getlist("_selected_action") or [
            str(pk) for pk in queryset.values_list("pk", flat=True)
        ]
        accounts_receivables = AccountsReceivable.objects.filter(
            pk__in=selected_ids
        ).select_related(
            "condominium",
            "paymaster",
        ).order_by("id")

        if "apply" in request.POST:
            form = AccountsReceivableReceiptForm(
                request.POST,
                request.FILES,
                accounts_receivables=accounts_receivables,
            )
            if form.is_valid():
                data = form.cleaned_data
                try:
                    AccountsReceivableService.register_receipt(
                        data["accountsReceivable"],
                        data["financialTransaction"],
                        data["creditDate"],
                        data["amountCredit"],
                        files=data["fileCredit"],
                        user=request.user,
                    )
                except AccountsReceivableError as exc:
                    self.message_user(
                        request,
                        str(exc),
                        messages.ERROR,
                    )
                else:
                    self.message_user(
                        request,
                        "Recebimento registrado para a conta a receber "
                        f"#{data['accountsReceivable'].pk}.",
                        messages.SUCCESS,
                    )
                    return redirect(
                        "admin:financial_accountsreceivable_changelist"
                    )
        else:
            form = AccountsReceivableReceiptForm(
                accounts_receivables=accounts_receivables,
                initial={"creditDate": timezone.localdate()},
            )

        context = {
            **self.admin_site.each_context(request),
            "title": "Efetuar recebimento",
            "form": form,
            "selected_ids": selected_ids,
            "opts": self.model._meta,
            "action": "efetuar_recebimento",
        }
        return TemplateResponse(
            request,
            "admin/financial/accounts_receivable_payment.html",
            context,
        )

    def _report_results(self, request, results, success_label):
        successes = [
            result["id"] for result in results if result["success"]
        ]
        failures = [
            result for result in results if not result["success"]
        ]

        if successes:
            ids = ", ".join(str(pk) for pk in successes)
            self.message_user(
                request,
                f"{len(successes)} registro(s) {success_label}: "
                f"IDs {ids}.",
                messages.SUCCESS,
            )

        for failure in failures:
            self.message_user(
                request,
                f"ID {failure['id']}: {failure['reason']}",
                messages.WARNING,
            )

    @admin.display(description="Competência", ordering="scope")
    def scope_display(self, obj):
        if not obj.scope:
            return "-"
        return date_format(obj.scope, "F/Y").capitalize()

    @admin.display(description="Valor total", ordering="totalAmount")
    def total_display(self, obj):
        if obj.totalAmount is None:
            return "-"
        return number_format(obj.totalAmount, 2, force_grouping=True)

    @admin.display(description="Saldo", ordering="balance")
    def balance_display(self, obj):
        return number_format(obj.balance, 2, force_grouping=True)

    @admin.display(description="Status", ordering="status")
    def status_display(self, obj=None):
        if obj is None:
            return AccountsReceivable.Status.TO_BE_WON.label
        return obj.get_status_display()

    @admin.display(description="Anexos")
    def file(self, obj):
        """Exibe os anexos da conta a receber no modo somente leitura."""
        return _attachments_links(obj.attachments.all())

    @admin.display(description="Cobranças vinculadas")
    def composition_table(self, obj=None):
        if obj is None or not obj.pk:
            return "-"

        collections = FinancialRepository.get_accounts_receivable_collections(
            obj.pk
        )
        if not collections:
            return format_html(
                '<p class="text-muted mb-0">{}</p>',
                "Nenhuma cobrança vinculada.",
            )

        body = format_html_join(
            "",
            (
                "<tr><td>{}</td>"
                '<td><span class="text-truncate d-inline-block" '
                'style="max-width: 220px" title="{}" aria-label="{}">'
                "{}</span></td>"
                "<td>{}</td><td>{}</td>"
                '<td><span class="text-truncate d-inline-block" '
                'style="max-width: 220px" title="{}" aria-label="{}">'
                "{}</span></td>"
                "<td>{}</td></tr>"
            ),
            (
                (
                    collection.pk,
                    collection.condominium,
                    collection.condominium,
                    collection.condominium,
                    (
                        date_format(collection.billingDate, "d/m/Y")
                        if collection.billingDate
                        else "-"
                    ),
                    (
                        date_format(collection.scope, "F/Y").capitalize()
                        if collection.scope
                        else "-"
                    ),
                    collection.title,
                    collection.title,
                    collection.title,
                    (
                        number_format(
                            collection.totalAmount,
                            2,
                            force_grouping=True,
                        )
                        if collection.totalAmount is not None
                        else "-"
                    ),
                )
                for collection in collections
            ),
        )

        return format_html(
            '<div class="table-responsive"><table class="table table-sm '
            'table-striped align-middle mb-0" id="receivableCollection">'
            '<caption class="visually-hidden">Composição de cobranças da '
            "conta a receber</caption><thead><tr>"
            "<th>ID</th><th>Condomínio/Unidade</th>"
            "<th>Data da cobrança</th><th>Competência</th><th>Título</th>"
            "<th>Valor</th>"
            "</tr></thead><tbody>{}</tbody></table></div>",
            body,
        )
