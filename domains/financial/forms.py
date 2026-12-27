import re
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from django import forms
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.formats import number_format
from django.utils.html import format_html, format_html_join

from domains.administrative.models import CashAccount, ChartOfAccount
from domains.financial.exceptions import (
    AccountsPayableValidationError,
    AccountsReceivableError,
    AccountsReceivableValidationError,
    CashValidationError,
    CollectionValidationError,
    NewReleaseValidationError,
)
from domains.financial.labels import paymaster_label
from domains.financial.models import (
    AccountsPayable,
    AccountsPayableAttachment,
    AccountsPayablePayment,
    AccountsPayablePaymentAttachment,
    AccountsReceivable,
    AccountsReceivableAttachment,
    AccountsReceivableReceipt,
    AccountsReceivableReceiptAttachment,
    Cash,
    Collection,
    NewRelease,
)
from domains.financial.repositories import FinancialRepository
from domains.financial.services.accounts_payable_service import (
    AccountsPayableService,
)
from domains.financial.services.accounts_receivable_service import (
    AccountsReceivableService,
)
from domains.financial.services.cash_service import CashService
from domains.financial.services.collection_service import CollectionService
from domains.financial.services.newrelease_service import NewReleaseService
from domains.financial.validators import (
    ALLOWED_ACCOUNTS_PAYABLE_FILE_EXTENSIONS,
    ALLOWED_ACCOUNTS_RECEIVABLE_FILE_EXTENSIONS,
    validate_accounts_payable_file_extension,
    validate_accounts_receivable_file_extension,
    validate_accounts_receivable_file_size,
)
from domains.parameters.models import FinancialTransaction
from domains.parameters.models.fund_financial import FundFinancial
from domains.residents.models import Resident


ACCOUNTS_PAYABLE_FILE_ACCEPT = ",".join(
    sorted(ALLOWED_ACCOUNTS_PAYABLE_FILE_EXTENSIONS)
)
ACCOUNTS_PAYABLE_FILE_HELP = (
    "Formatos aceitos: .doc, .docx, .pdf, .odt, .txt e .rtf. "
    "É possível selecionar mais de um arquivo."
)


class MultipleFileInput(forms.ClearableFileInput):
    """Input de arquivo que permite selecionar vários arquivos."""

    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """Campo de formulário que valida e devolve uma lista de arquivos."""

    def __init__(self, *args, **kwargs):
        attrs = kwargs.pop("attrs", None) or {}
        attrs.setdefault("multiple", "multiple")
        attrs.setdefault("accept", ACCOUNTS_PAYABLE_FILE_ACCEPT)
        kwargs.setdefault("widget", MultipleFileInput(attrs=attrs))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if data in self.empty_values:
            if self.required:
                raise DjangoValidationError(
                    self.error_messages["required"],
                    code="required",
                )
            return []

        files = data if isinstance(data, (list, tuple)) else [data]
        return [super().clean(file, initial) for file in files]


def validate_accounts_payable_files(files):
    """Valida a extensão de cada arquivo enviado."""
    errors = []
    for file in files:
        try:
            validate_accounts_payable_file_extension(file)
        except DjangoValidationError as exc:
            errors.extend(exc.messages)
    if errors:
        raise forms.ValidationError(errors)


def attachments_help_text(attachments, label="Anexos"):
    """Monta a lista de anexos já persistidos para exibir no formulário."""
    attachments = list(attachments)
    if not attachments:
        return ACCOUNTS_PAYABLE_FILE_HELP

    links = format_html_join(
        "",
        '<li><a href="{}" target="_blank" rel="noopener">{}</a></li>',
        (
            (attachment.file.url, attachment.file.name.rsplit("/", 1)[-1])
            for attachment in attachments
        ),
    )
    return format_html(
        '{}<div class="mt-1"><strong>{} já anexados:</strong>'
        "<ul class=\"mb-0\">{}</ul></div>",
        ACCOUNTS_PAYABLE_FILE_HELP,
        label,
        links,
    )


class ISODateInput(forms.DateInput):
    """DateInput HTML5 (type=date) com valor no formato AAAA-MM-DD."""

    input_type = "date"

    def __init__(self, attrs=None, format=None):
        super().__init__(attrs=attrs, format=format or "%Y-%m-%d")


class NewReleaseForm(forms.ModelForm):
    """Formulário do módulo 07. Lançamentos."""

    scope = forms.CharField(
        label="Competência",
        max_length=7,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-scope",
                "placeholder": "MM-AAAA",
                "inputmode": "numeric",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o mês e o ano no formato MM-AAAA.",
    )

    value = forms.CharField(
        label="Valor",
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text=(
            "Informe o valor sem o símbolo R$. Débito aparece como positivo "
            "e crédito como negativo."
        ),
    )

    class Meta:
        model = NewRelease
        fields = (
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
            "is_active",
        )
        widgets = {
            "paymaster": forms.Select(attrs={"class": "form-control"}),
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": "255",
                    "placeholder": "Taxa condominial de: MM-AAAA",
                }
            ),
            "launchDate": ISODateInput(attrs={"class": "form-control"}),
            "launchType": forms.RadioSelect(),
            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Observações adicionais",
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
        labels = {
            "condominium": "Condomínio/Unidade",
            "paymaster": "Pagador",
            "title": "Título",
            "scope": "Competência",
            "launchDate": "Data do lançamento",
            "chartOfAccounts": "Plano de contas",
            "fund": "Fundo",
            "launchType": "Tipo de lançamento",
            "value": "Valor",
            "notes": "Observações",
            "is_active": "Ativo",
        }
        help_texts = {
            "condominium": "Selecione a unidade condominial do lançamento.",
            "paymaster": "Selecione um morador da unidade escolhida.",
            "title": "Informe um título identificador para o lançamento.",
            "launchDate": "Informe a data efetiva do lançamento.",
            "chartOfAccounts": (
                "Selecione um plano de contas do condomínio da unidade."
            ),
            "fund": "Selecione um fundo do condomínio da unidade.",
            "launchType": (
                "Débito é armazenado como positivo e crédito como negativo."
            ),
            "notes": "Observações adicionais (opcional).",
            "is_active": "Indica se o lançamento está ativo.",
        }
        error_messages = {
            "condominium": {
                "required": "Selecione a unidade do lançamento.",
                "invalid_choice": "Selecione uma unidade válida.",
            },
            "paymaster": {
                "required": "Selecione o pagador do lançamento.",
                "invalid_choice": "Selecione um pagador válido.",
            },
            "title": {
                "required": "Informe o título do lançamento.",
            },
            "launchDate": {
                "required": "Informe a data do lançamento.",
                "invalid": "Informe uma data válida.",
            },
            "chartOfAccounts": {
                "required": "Selecione o plano de contas.",
                "invalid_choice": "Selecione um plano de contas válido.",
            },
            "fund": {
                "required": "Selecione o fundo.",
                "invalid_choice": "Selecione um fundo válido.",
            },
            "launchType": {
                "required": "Selecione o tipo de lançamento.",
                "invalid_choice": "Selecione um tipo de lançamento válido.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        unit_id = None
        if self.is_bound:
            unit_id = self.data.get("condominium")
        if not unit_id and self.instance and self.instance.pk:
            unit_id = self.instance.condominium_id

        selected_paymaster = None
        if self.is_bound:
            selected_paymaster = self.data.get("paymaster")
        elif self.instance and self.instance.pk:
            selected_paymaster = self.instance.paymaster_id

        if unit_id:
            paymaster_filter = Q(unit_id=unit_id, is_active=True)
            if selected_paymaster:
                paymaster_filter |= Q(pk=selected_paymaster)
            paymaster_qs = Resident.objects.filter(paymaster_filter)
        elif selected_paymaster:
            paymaster_qs = Resident.objects.filter(pk=selected_paymaster)
        else:
            paymaster_qs = Resident.objects.none()

        if "paymaster" in self.fields:
            paymaster_field = self.fields["paymaster"]
            paymaster_field.queryset = paymaster_qs.select_related(
                "unit",
                "unit__condominium",
                "type_of_resident",
            ).order_by("name")
            paymaster_field.label_from_instance = paymaster_label
            # No Admin, o widget de FK é envolvido por
            # RelatedFieldWidgetWrapper. O atributo precisa ser gravado no
            # widget interno, pois o wrapper não repassa atributos adicionais
            # para o <select> renderizado.
            paymaster_widget = paymaster_field.widget
            while hasattr(paymaster_widget, "widget"):
                paymaster_widget = paymaster_widget.widget
            paymaster_widget.attrs["data-residents-url"] = reverse_lazy(
                "admin:financial_newrelease_residents_by_unit"
            )

        if "chartOfAccounts" in self.fields:
            self.fields["chartOfAccounts"].queryset = (
                ChartOfAccount.objects.select_related("condominium").all()
            )
        if "fund" in self.fields:
            self.fields["fund"].queryset = (
                FundFinancial.objects.select_related("condominium").all()
            )

        if not self.is_bound:
            today = timezone.localdate()
            if not self.initial.get("launchDate"):
                self.initial["launchDate"] = today
            initial_scope = self.initial.get("scope")
            if isinstance(initial_scope, date):
                self.initial["scope"] = initial_scope.strftime("%m-%Y")
            elif not initial_scope:
                self.initial["scope"] = today.strftime("%m-%Y")

            # Em um novo lançamento o Título já vem preenchido com o mesmo
            # texto sugerido no placeholder: "Taxa condominial de: MM-AAAA".
            # Em edição, o título existente é preservado.
            if (
                not (self.instance and self.instance.pk)
                and not self.initial.get("title")
            ):
                self.initial["title"] = (
                    f"Taxa condominial de: {self.initial['scope']}"
                )

        if (
            not self.is_bound
            and self.instance
            and self.instance.pk
            and self.instance.value is not None
        ):
            self.initial["value"] = number_format(
                self.instance.value,
                2,
                force_grouping=True,
            )

    def clean_title(self):
        title = (self.cleaned_data.get("title") or "").strip()
        if not title:
            raise forms.ValidationError("Informe o título do lançamento.")
        return title

    def clean_scope(self):
        raw = (self.cleaned_data.get("scope") or "").strip()
        if not re.fullmatch(r"\d{2}-\d{4}", raw):
            raise forms.ValidationError(
                "Informe a competência no formato MM-AAAA."
            )
        try:
            parsed = datetime.strptime(raw, "%m-%Y").date()
        except ValueError as exc:
            raise forms.ValidationError(
                "Informe uma competência válida no formato MM-AAAA."
            ) from exc
        return parsed.replace(day=1)

    def clean_value(self):
        try:
            magnitude = NewReleaseService.parse_value(
                self.cleaned_data.get("value")
            )
        except NewReleaseValidationError as exc:
            raise forms.ValidationError(str(exc))

        if magnitude is None:
            return None

        try:
            return NewReleaseService.apply_sign(
                magnitude,
                self.cleaned_data.get("launchType"),
            )
        except NewReleaseValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean(self):
        cleaned_data = super().clean()
        unit = cleaned_data.get("condominium")
        paymaster = cleaned_data.get("paymaster")
        chart_of_accounts = cleaned_data.get("chartOfAccounts")
        fund = cleaned_data.get("fund")

        if unit and paymaster and paymaster.unit_id != unit.pk:
            self.add_error(
                "paymaster",
                "O pagador deve pertencer à unidade selecionada.",
            )

        if (
            unit
            and chart_of_accounts
            and chart_of_accounts.condominium_id != unit.condominium_id
        ):
            self.add_error(
                "chartOfAccounts",
                "O plano de contas deve pertencer ao condomínio da unidade "
                "selecionada.",
            )

        if (
            unit
            and fund
            and fund.condominium_id != unit.condominium_id
        ):
            self.add_error(
                "fund",
                "O fundo deve pertencer ao condomínio da unidade selecionada.",
            )

        return cleaned_data


class NewReleaseBillingForm(forms.Form):
    """Formulário da ação Gerar Cobrança (página intermediária).

    O título e o valor do desconto pertencem à ação e são validados no
    servidor. Os demais valores derivados são apenas de prévia, ficam
    desabilitados e nunca são usados como fonte de verdade. O serviço
    recalcula percentuais, valores, total, saldo e status no servidor.
    """

    TITLE_MAX_LENGTH = 255
    PREVIEW_FIELDS = (
        "fineAmount",
        "interestAmount",
        "chargesAmount",
        "totalAmount",
    )

    title = forms.CharField(
        label="Título",
        required=True,
        max_length=TITLE_MAX_LENGTH,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "maxlength": str(TITLE_MAX_LENGTH),
                "placeholder": "Ex.: Taxa condominial",
            }
        ),
        help_text="Informe o título que será utilizado na cobrança gerada.",
        error_messages={
            "required": "Informe o título da cobrança.",
            "max_length": "O título deve ter no máximo 255 caracteres.",
        },
    )
    originalValue = forms.CharField(
        label="Valor original (soma dos lançamentos)",
        required=False,
        disabled=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "data-billing-preview": "originalValue",
            }
        ),
    )
    discountPercent = forms.CharField(
        label="% Desconto",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100. Vazio equivale a 0,00.",
    )
    discountAmount = forms.CharField(
        label="Valor do desconto",
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text=(
            "Opcional. Se informado, prevalece sobre o percentual de "
            "desconto."
        ),
    )
    penaltyPercent = forms.CharField(
        label="% Multa",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100. Vazio equivale a 0,00.",
    )
    fineAmount = forms.CharField(
        label="Valor da multa",
        required=False,
        disabled=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "data-billing-preview": "fineAmount",
            }
        ),
        help_text="Calculado automaticamente pelo servidor.",
    )
    feesPercent = forms.CharField(
        label="% Juros/Mês",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text=(
            "Percentual mensal entre 0 e 100, aplicado após o vencimento em "
            "juros simples proporcionais a 30 dias. Vazio equivale a 0,00."
        ),
    )
    interestAmount = forms.CharField(
        label="Valor dos juros",
        required=False,
        disabled=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "data-billing-preview": "interestAmount",
            }
        ),
        help_text="Calculado automaticamente pelo servidor.",
    )
    chargesPercent = forms.CharField(
        label="% Encargos",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100. Vazio equivale a 0,00.",
    )
    chargesAmount = forms.CharField(
        label="Valor dos encargos",
        required=False,
        disabled=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "data-billing-preview": "chargesAmount",
            }
        ),
        help_text="Calculado automaticamente pelo servidor.",
    )
    totalAmount = forms.CharField(
        label="Valor total",
        required=False,
        disabled=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "data-billing-preview": "totalAmount",
            }
        ),
        help_text="Calculado automaticamente pelo servidor.",
    )
    dueDate = forms.DateField(
        label="Data de vencimento",
        required=False,
        widget=ISODateInput(attrs={"class": "form-control"}),
        help_text=(
            "Se não informada, será usada a maior data de lançamento do "
            "grupo."
        ),
        error_messages={
            "invalid": "Informe uma data de vencimento válida.",
        },
    )
    discountDeadline = forms.DateField(
        label="Data limite para desconto",
        required=False,
        widget=ISODateInput(attrs={"class": "form-control"}),
        help_text=(
            "Se não informada, será usada a data de vencimento. O desconto "
            "é sempre aplicado conforme regra de domínio."
        ),
        error_messages={
            "invalid": "Informe uma data limite para desconto válida.",
        },
    )
    financialOperations = forms.ModelChoiceField(
        label="Operação financeira",
        queryset=FinancialTransaction.objects.none(),
        required=False,
        empty_label="---------",
        widget=forms.Select(attrs={"class": "form-control"}),
        help_text=(
            "Se não informada, será usada a primeira operação financeira "
            "ativa."
        ),
        error_messages={
            "invalid_choice": "Selecione uma operação financeira válida.",
        },
    )
    chartOfAccounts = forms.ModelChoiceField(
        label="Plano de contas",
        queryset=ChartOfAccount.objects.none(),
        required=False,
        empty_label="---------",
        widget=forms.Select(attrs={"class": "form-control"}),
        help_text=(
            "Se não informado, será usado o plano de contas dos lançamentos "
            "do grupo."
        ),
        error_messages={
            "invalid_choice": "Selecione um plano de contas válido.",
        },
    )
    cashAccount = forms.ModelChoiceField(
        label="Conta de caixa",
        queryset=CashAccount.objects.none(),
        required=False,
        empty_label="---------",
        widget=forms.Select(attrs={"class": "form-control"}),
        help_text=(
            "Selecione uma conta caixa ativa do condomínio, se aplicável."
        ),
        error_messages={
            "invalid_choice": "Selecione uma conta de caixa válida.",
        },
    )

    def __init__(self, *args, releases=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.releases = list(releases or [])
        self.fields["financialOperations"].queryset = (
            FinancialTransaction.objects.filter(is_active=True).order_by(
                "description", "id"
            )
        )
        self.fields["chartOfAccounts"].queryset = (
            ChartOfAccount.objects.select_related("condominium").all()
        )
        self.fields["cashAccount"].queryset = (
            CashAccount.objects.filter(is_active=True)
            .select_related("condominium")
            .all()
        )
        self.original_total = self._selected_total()
        if not self.is_bound:
            self._set_initial_values()
        self._set_preview_initial()

    def _selected_total(self):
        if not self.releases:
            return None
        total = sum(
            (
                Decimal(release.value)
                for release in self.releases
                if release.value is not None
            ),
            Decimal("0.00"),
        )
        return total.quantize(
            CollectionService.QUANT,
            rounding=ROUND_HALF_UP,
        )

    def _set_initial_values(self):
        def set_default(field_name, value):
            if value in (None, ""):
                return
            if self.initial.get(field_name) in (None, ""):
                self.initial[field_name] = value

        dates = [
            release.launchDate
            for release in self.releases
            if release.launchDate
        ]
        if dates:
            due_date = max(dates)
            set_default("dueDate", due_date)
            set_default("discountDeadline", due_date)

        operation = (
            FinancialTransaction.objects.filter(is_active=True)
            .order_by("id")
            .first()
        )
        if operation is not None:
            set_default("financialOperations", operation.pk)

        chart_ids = {
            release.chartOfAccounts_id
            for release in self.releases
            if release.chartOfAccounts_id
        }
        if len(chart_ids) == 1:
            set_default("chartOfAccounts", next(iter(chart_ids)))

    def _set_preview_initial(self):
        source = self.data if self.is_bound else self.initial
        percents = {}
        percent_labels = {
            "discountPercent": "% desconto",
            "penaltyPercent": "% multa",
            "feesPercent": "% juros/mês",
            "chargesPercent": "% encargos",
        }
        for field_name, label in percent_labels.items():
            try:
                percents[field_name] = CollectionService.parse_percent(
                    source.get(field_name),
                    label=label,
                )
            except CollectionValidationError:
                percents[field_name] = None

        raw_due_date = source.get("dueDate")
        if isinstance(raw_due_date, datetime):
            due_date = raw_due_date.date()
        elif isinstance(raw_due_date, date):
            due_date = raw_due_date
        elif isinstance(raw_due_date, str) and raw_due_date.strip():
            raw_due_date = raw_due_date.strip()
            try:
                due_date = date.fromisoformat(raw_due_date)
            except ValueError:
                try:
                    due_date = datetime.strptime(
                        raw_due_date, "%d/%m/%Y"
                    ).date()
                except ValueError:
                    due_date = None
        else:
            due_date = None

        raw_discount_amount = source.get("discountAmount")
        try:
            discount_amount = CollectionService.parse_discount_amount(
                raw_discount_amount
            )
        except CollectionValidationError:
            discount_amount = None
            discount_amount_invalid = True
        else:
            discount_amount_invalid = (
                discount_amount is not None
                and self.original_total is not None
                and discount_amount > self.original_total
            )

        if self.original_total is None or self.original_total <= 0:
            self.fields["originalValue"].initial = ""
            for field_name in self.PREVIEW_FIELDS:
                self.fields[field_name].initial = ""
            return

        self.fields["originalValue"].initial = number_format(
            self.original_total,
            2,
            force_grouping=True,
        )
        if discount_amount_invalid:
            for field_name in self.PREVIEW_FIELDS:
                self.fields[field_name].initial = ""
            return

        try:
            amounts = CollectionService.calculate_amounts(
                self.original_total,
                discount_percent=percents["discountPercent"],
                penalty_percent=percents["penaltyPercent"],
                fees_percent=percents["feesPercent"],
                charges_percent=percents["chargesPercent"],
                due_date=due_date,
                discount_amount=discount_amount,
            )
        except CollectionValidationError:
            for field_name in self.PREVIEW_FIELDS:
                self.fields[field_name].initial = ""
            return
        for field_name in self.PREVIEW_FIELDS:
            value = amounts.get(field_name)
            if value is None:
                value = CollectionService.ZERO
            self.fields[field_name].initial = number_format(
                value,
                2,
                force_grouping=True,
            )

    def _clean_percent(self, field_name, label):
        try:
            return CollectionService.parse_percent(
                self.cleaned_data.get(field_name),
                label=label,
            )
        except CollectionValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_title(self):
        return (self.cleaned_data.get("title") or "").strip()

    def clean_discountAmount(self):
        try:
            value = CollectionService.parse_discount_amount(
                self.cleaned_data.get("discountAmount")
            )
        except CollectionValidationError as exc:
            raise forms.ValidationError(str(exc))

        if (
            value is not None
            and self.original_total is not None
            and value > self.original_total
        ):
            raise forms.ValidationError(
                "O valor do desconto não pode ser maior que o valor "
                "original."
            )
        return value

    def clean_discountPercent(self):
        return self._clean_percent("discountPercent", "% desconto")

    def clean_penaltyPercent(self):
        return self._clean_percent("penaltyPercent", "% multa")

    def clean_feesPercent(self):
        return self._clean_percent("feesPercent", "% juros/mês")

    def clean_chargesPercent(self):
        return self._clean_percent("chargesPercent", "% encargos")


class CashForm(forms.ModelForm):
    """Formulário do módulo 03. Caixa."""

    scope = forms.CharField(
        label="Competência",
        max_length=7,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-scope",
                "placeholder": "MM-AAAA",
                "inputmode": "numeric",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o mês e o ano no formato MM-AAAA.",
    )

    value = forms.CharField(
        label="Valor",
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text=(
            "Informe o valor sem o símbolo R$. Entrada aparece como positivo "
            "e saída como negativo."
        ),
    )

    class Meta:
        model = Cash
        fields = (
            "cashAccount",
            "releaseType",
            "transactionDate",
            "scope",
            "documentNumber",
            "value",
            "notes",
            "is_active",
        )
        widgets = {
            "releaseType": forms.RadioSelect(),
            "transactionDate": ISODateInput(attrs={"class": "form-control"}),
            "documentNumber": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": "100",
                    "placeholder": "Opcional",
                }
            ),
            "notes": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Observações adicionais",
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
        labels = {
            "cashAccount": "Conta de Caixa",
            "releaseType": "Tipo de lançamento",
            "transactionDate": "Data de movimentação",
            "scope": "Competência",
            "documentNumber": "Número do documento",
            "value": "Valor",
            "notes": "Observações",
            "is_active": "Ativo",
        }
        help_texts = {
            "cashAccount": "Selecione a conta caixa do lançamento.",
            "releaseType": (
                "Entrada é armazenada como positiva e saída como negativa."
            ),
            "transactionDate": "Informe a data efetiva da movimentação.",
            "documentNumber": "Número do documento (opcional).",
            "notes": "Observações adicionais (opcional).",
            "is_active": "Indica se o lançamento está ativo.",
        }
        error_messages = {
            "cashAccount": {
                "required": "Selecione a conta de caixa.",
                "invalid_choice": "Selecione uma conta de caixa válida.",
            },
            "releaseType": {
                "required": "Selecione o tipo de lançamento.",
                "invalid_choice": "Selecione um tipo de lançamento válido.",
            },
            "transactionDate": {
                "required": "Informe a data de movimentação.",
                "invalid": "Informe uma data válida.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # No Admin, a visualização de um registro sem permissão de alteração
        # cria um formulário somente leitura com os campos excluídos. Por isso
        # os ajustes abaixo só são aplicados quando o campo existe.
        if "releaseType" in self.fields:
            # Remove a opção vazia que o Django adiciona por padrão a campos
            # com choices sem default. O tipo de lançamento é obrigatório.
            self.fields["releaseType"].choices = Cash.ReleaseType.choices

        if "cashAccount" in self.fields:
            account_qs = CashAccount.objects.select_related("condominium")
            if (
                self.instance
                and self.instance.pk
                and self.instance.cashAccount_id
            ):
                account_qs = account_qs.filter(
                    Q(is_active=True) | Q(pk=self.instance.cashAccount_id)
                )
            else:
                account_qs = account_qs.filter(is_active=True)
            self.fields["cashAccount"].queryset = account_qs.order_by(
                "condominium__name",
                "cash_account",
            )

        if not self.is_bound:
            today = timezone.localdate()
            if not self.initial.get("transactionDate"):
                self.initial["transactionDate"] = today
            initial_scope = self.initial.get("scope")
            if isinstance(initial_scope, date):
                self.initial["scope"] = initial_scope.strftime("%m-%Y")
            elif not initial_scope:
                self.initial["scope"] = today.strftime("%m-%Y")
            if not self.initial.get("releaseType"):
                self.initial["releaseType"] = Cash.ReleaseType.INFLOW

        if (
            not self.is_bound
            and self.instance
            and self.instance.pk
            and self.instance.value is not None
        ):
            self.initial["value"] = number_format(
                self.instance.value,
                2,
                force_grouping=True,
            )

    def clean_cashAccount(self):
        account = self.cleaned_data.get("cashAccount")
        if account is not None and not account.is_active:
            raise forms.ValidationError(
                "A conta de caixa selecionada está inativa."
            )
        return account

    def clean_scope(self):
        raw = (self.cleaned_data.get("scope") or "").strip()
        if not re.fullmatch(r"\d{2}-\d{4}", raw):
            raise forms.ValidationError(
                "Informe a competência no formato MM-AAAA."
            )
        try:
            parsed = datetime.strptime(raw, "%m-%Y").date()
        except ValueError as exc:
            raise forms.ValidationError(
                "Informe uma competência válida no formato MM-AAAA."
            ) from exc
        return parsed.replace(day=1)

    def clean_value(self):
        try:
            magnitude = CashService.parse_value(
                self.cleaned_data.get("value")
            )
        except CashValidationError as exc:
            raise forms.ValidationError(str(exc))

        if magnitude is None:
            raise forms.ValidationError("Informe o valor do lançamento.")

        try:
            return CashService.apply_sign(
                magnitude,
                self.cleaned_data.get("releaseType"),
            )
        except CashValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_documentNumber(self):
        return (self.cleaned_data.get("documentNumber") or "").strip()

    def clean_notes(self):
        return (self.cleaned_data.get("notes") or "").strip()


class CollectionForm(forms.ModelForm):
    """Formulário do módulo 04. Cobranças."""

    scope = forms.CharField(
        label="Competência",
        max_length=7,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-scope",
                "placeholder": "MM-AAAA",
                "inputmode": "numeric",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o mês e o ano no formato MM-AAAA.",
    )

    originalValue = forms.CharField(
        label="Valor original",
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o valor sem o símbolo R$.",
    )

    discountPercent = forms.CharField(
        label="% Desconto",
        required=False,
        max_length=6,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    penaltyPercent = forms.CharField(
        label="% Multa",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    feesPercent = forms.CharField(
        label="% Juros/Mês",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text=(
            "Percentual mensal aplicado após o vencimento, em juros simples "
            "proporcionais a um mês comercial de 30 dias."
        ),
    )

    chargesPercent = forms.CharField(
        label="% Encargos",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    class Meta:
        model = Collection
        fields = (
            "condominium",
            "title",
            "scope",
            "originalValue",
            "discountPercent",
            "discountDeadline",
            "penaltyPercent",
            "feesPercent",
            "chargesPercent",
            "dueDate",
            "financialOperations",
            "chartOfAccounts",
            "cashAccount",
            "is_active",
        )
        widgets = {
            "condominium": forms.Select(attrs={"class": "form-control"}),
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": "255",
                    "placeholder": "Ex.: Taxa condominial",
                }
            ),
            "discountDeadline": ISODateInput(attrs={"class": "form-control"}),
            "dueDate": ISODateInput(attrs={"class": "form-control"}),
            "financialOperations": forms.Select(
                attrs={"class": "form-control"}
            ),
            "chartOfAccounts": forms.Select(
                attrs={"class": "form-control"}
            ),
            "cashAccount": forms.Select(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
        labels = {
            "condominium": "Condomínio/Unidade",
            "title": "Título",
            "discountDeadline": "Data limite para desconto",
            "dueDate": "Data de vencimento",
            "financialOperations": "Operações Financeiras",
            "chartOfAccounts": "Plano de Contas",
            "cashAccount": "Conta de Caixa",
            "is_active": "Ativo",
        }
        help_texts = {
            "condominium": "Selecione a unidade condominial da cobrança.",
            "discountDeadline": (
                "Informe a data limite para aplicação do desconto."
            ),
            "dueDate": "Informe a data de vencimento da cobrança.",
            "financialOperations": (
                "Selecione a operação financeira da cobrança."
            ),
            "chartOfAccounts": (
                "Selecione o plano de contas da cobrança."
            ),
            "cashAccount": (
                "Selecione a conta caixa do condomínio, se aplicável."
            ),
            "is_active": "Indica se a cobrança está ativa.",
        }
        error_messages = {
            "condominium": {
                "required": "Selecione a unidade da cobrança.",
                "invalid_choice": "Selecione uma unidade válida.",
            },
            "title": {
                "required": "Informe o título.",
                "max_length": "O título deve ter no máximo 255 caracteres.",
            },
            "discountDeadline": {
                "required": "Informe a data limite para desconto.",
                "invalid": "Informe uma data válida.",
            },
            "dueDate": {
                "required": "Informe a data de vencimento.",
                "invalid": "Informe uma data válida.",
            },
            "financialOperations": {
                "required": "Selecione a operação financeira.",
                "invalid_choice": "Selecione uma operação financeira válida.",
            },
            "chartOfAccounts": {
                "required": "Selecione o plano de contas.",
                "invalid_choice": "Selecione um plano de contas válido.",
            },
            "cashAccount": {
                "invalid_choice": "Selecione uma conta de caixa válida.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if "cashAccount" in self.fields:
            self.fields["cashAccount"].queryset = (
                CashAccount.objects.select_related("condominium").all()
            )

        today = timezone.localdate()
        if (
            self.instance
            and not self.instance.pk
            and not self.instance.billingDate
        ):
            # Exibe a data atual no formulário de inclusão. O valor
            # definitivo continua sendo gravado pelo servidor no save.
            self.instance.billingDate = today

        if self.is_bound:
            return

        if self.instance and self.instance.pk:
            if self.instance.scope:
                self.initial["scope"] = self.instance.scope.strftime("%m-%Y")
            for field in (
                "originalValue",
                "discountPercent",
                "penaltyPercent",
                "feesPercent",
                "chargesPercent",
            ):
                value = getattr(self.instance, field, None)
                if value is not None:
                    self.initial[field] = number_format(
                        value, 2, force_grouping=True
                    )
        else:
            self.initial["scope"] = today.strftime("%m-%Y")

    def clean_scope(self):
        raw = (self.cleaned_data.get("scope") or "").strip()
        if not re.fullmatch(r"\d{2}-\d{4}", raw):
            raise forms.ValidationError(
                "Informe a competência no formato MM-AAAA."
            )
        try:
            parsed = datetime.strptime(raw, "%m-%Y").date()
        except ValueError as exc:
            raise forms.ValidationError(
                "Informe uma competência válida no formato MM-AAAA."
            ) from exc
        return parsed.replace(day=1)

    def _clean_money(self, field, label):
        try:
            return CollectionService.parse_money(
                self.cleaned_data.get(field),
                label=label,
            )
        except CollectionValidationError as exc:
            raise forms.ValidationError(str(exc))

    def _clean_percent(self, field, label):
        try:
            return CollectionService.parse_percent(
                self.cleaned_data.get(field),
                label=label,
            )
        except CollectionValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_originalValue(self):
        return self._clean_money("originalValue", "valor original")

    def clean_discountPercent(self):
        return self._clean_percent("discountPercent", "% desconto")

    def clean_penaltyPercent(self):
        return self._clean_percent("penaltyPercent", "% multa")

    def clean_feesPercent(self):
        return self._clean_percent("feesPercent", "% juros/mês")

    def clean_chargesPercent(self):
        return self._clean_percent("chargesPercent", "% encargos")

    def clean(self):
        cleaned_data = super().clean()
        unit = cleaned_data.get("condominium")
        scope = cleaned_data.get("scope")
        due_date = cleaned_data.get("dueDate")
        chart_of_accounts = cleaned_data.get("chartOfAccounts")
        cash_account = cleaned_data.get("cashAccount")

        if (
            unit
            and chart_of_accounts
            and chart_of_accounts.condominium_id
            != unit.condominium_id
        ):
            self.add_error(
                "chartOfAccounts",
                "O plano de contas deve pertencer ao condomínio da unidade "
                "selecionada.",
            )

        if (
            unit
            and cash_account
            and cash_account.condominium_id != unit.condominium_id
        ):
            self.add_error(
                "cashAccount",
                "A conta de caixa deve pertencer ao condomínio da unidade "
                "selecionada.",
            )

        if cash_account and not cash_account.is_active:
            self.add_error(
                "cashAccount",
                "Selecione uma conta de caixa ativa.",
            )

        billing_date = (
            self.instance.billingDate
            if self.instance and self.instance.pk
            else timezone.localdate()
        )

        if unit and scope and due_date and billing_date:
            duplicates = Collection.objects.filter(
                condominium=unit,
                billingDate=billing_date,
                scope=scope,
                dueDate=due_date,
            )
            if self.instance and self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error(
                    None,
                    "Já existe uma cobrança para esta unidade, data de "
                    "cobrança, competência e vencimento.",
                )

        self._refresh_calculated_values(cleaned_data)

        return cleaned_data

    def _refresh_calculated_values(self, cleaned_data):
        """Mantém total e saldo coerentes na apresentação do formulário.

        O valor definitivo é recalculado pelo ``CollectionService`` no
        momento da gravação; aqui apenas evitamos que a tela reexibida após
        um erro mostre total e saldo divergentes.
        """
        original = cleaned_data.get("originalValue")
        if original is None:
            return

        value_fields = (
            "originalValue",
            "discountPercent",
            "penaltyPercent",
            "feesPercent",
            "chargesPercent",
        )
        if any(field in self.errors for field in value_fields):
            return

        amounts = CollectionService.calculate_amounts(
            original,
            discount_percent=cleaned_data.get("discountPercent"),
            penalty_percent=cleaned_data.get("penaltyPercent"),
            fees_percent=cleaned_data.get("feesPercent"),
            charges_percent=cleaned_data.get("chargesPercent"),
            due_date=cleaned_data.get("dueDate"),
        )

        for field, value in amounts.items():
            setattr(self.instance, field, value)

        self.instance.balance = CollectionService.calculate_balance(
            amounts["totalAmount"],
            0,
        )


class AccountsPayableForm(forms.ModelForm):
    """Formulário do módulo 12. Contas a Pagar."""

    scope = forms.CharField(
        label="Competência",
        max_length=7,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-scope",
                "placeholder": "MM-AAAA",
                "inputmode": "numeric",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o mês e o ano no formato MM-AAAA.",
    )

    originalValue = forms.CharField(
        label="Valor original",
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o valor sem o símbolo R$.",
    )

    discountPercent = forms.CharField(
        label="% Desconto",
        required=False,
        max_length=6,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    penaltyPercent = forms.CharField(
        label="% Multa",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    feesPercent = forms.CharField(
        label="% Juros",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    chargesPercent = forms.CharField(
        label="% Encargos",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    file = MultipleFileField(
        label="Anexos",
        required=False,
        help_text=ACCOUNTS_PAYABLE_FILE_HELP,
    )

    class Meta:
        model = AccountsPayable
        fields = (
            "condominium",
            "paymaster",
            "financialOperations",
            "title",
            "dueDate",
            "scope",
            "documentNumber",
            "originalValue",
            "discountPercent",
            "penaltyPercent",
            "feesPercent",
            "chargesPercent",
            "chartOfAccounts",
            "cashAccount",
            "is_active",
            "file",
        )
        widgets = {
            "condominium": forms.Select(attrs={"class": "form-control"}),
            "paymaster": forms.Select(attrs={"class": "form-control"}),
            "financialOperations": forms.Select(
                attrs={"class": "form-control"}
            ),
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": "255",
                    "placeholder": "Ex.: Energia elétrica",
                }
            ),
            "dueDate": ISODateInput(attrs={"class": "form-control"}),
            "documentNumber": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": "50",
                    "placeholder": "Ex.: NF 1234",
                }
            ),
            "chartOfAccounts": forms.Select(
                attrs={"class": "form-control"}
            ),
            "cashAccount": forms.Select(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
        labels = {
            "condominium": "Condomínio",
            "paymaster": "Entidade pagadora",
            "financialOperations": "Operação financeira",
            "title": "Título",
            "dueDate": "Data de vencimento",
            "scope": "Competência",
            "documentNumber": "Número do documento",
            "chartOfAccounts": "Plano de contas",
            "cashAccount": "Conta de caixa",
            "is_active": "Ativo",
        }
        help_texts = {
            "condominium": "Selecione o condomínio da conta a pagar.",
            "paymaster": "Selecione a entidade responsável pelo pagamento.",
            "financialOperations": (
                "Selecione a operação financeira da conta a pagar."
            ),
            "dueDate": "Informe a data de vencimento da conta.",
            "documentNumber": "Informe o número do documento, se houver.",
            "chartOfAccounts": (
                "Selecione o plano de contas do condomínio."
            ),
            "cashAccount": (
                "Selecione a conta caixa do condomínio, se aplicável."
            ),
            "is_active": "Indica se a conta a pagar está ativa.",
        }
        error_messages = {
            "condominium": {
                "required": "Selecione o condomínio.",
                "invalid_choice": "Selecione um condomínio válido.",
            },
            "paymaster": {
                "required": "Selecione a entidade pagadora.",
                "invalid_choice": "Selecione uma entidade pagadora válida.",
            },
            "financialOperations": {
                "required": "Selecione a operação financeira.",
                "invalid_choice": "Selecione uma operação financeira válida.",
            },
            "title": {
                "required": "Informe o título.",
                "max_length": "O título deve ter no máximo 255 caracteres.",
            },
            "dueDate": {
                "required": "Informe a data de vencimento.",
                "invalid": "Informe uma data válida.",
            },
            "chartOfAccounts": {
                "required": "Selecione o plano de contas.",
                "invalid_choice": "Selecione um plano de contas válido.",
            },
            "documentNumber": {
                "max_length": (
                    "O número do documento deve ter no máximo 50 "
                    "caracteres."
                ),
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        today = timezone.localdate()
        if (
            self.instance
            and not self.instance.pk
            and not self.instance.recordDate
        ):
            # Exibe a data atual no formulário de inclusão. O valor
            # definitivo continua sendo gravado pelo servidor no save.
            self.instance.recordDate = today

        if self.instance and self.instance.pk:
            self.fields["file"].help_text = attachments_help_text(
                self.instance.attachments.all()
            )
            if not AccountsPayableService.can_edit(self.instance):
                self.fields["file"].disabled = True

        if self.is_bound:
            return

        if self.instance and self.instance.pk:
            if self.instance.scope:
                self.initial["scope"] = self.instance.scope.strftime("%m-%Y")
            for field in (
                "originalValue",
                "discountPercent",
                "penaltyPercent",
                "feesPercent",
                "chargesPercent",
            ):
                value = getattr(self.instance, field, None)
                if value is not None:
                    self.initial[field] = number_format(
                        value, 2, force_grouping=True
                    )
        else:
            self.initial["scope"] = today.strftime("%m-%Y")
            if not self.initial.get("dueDate"):
                self.initial["dueDate"] = today

    def clean_scope(self):
        raw = (self.cleaned_data.get("scope") or "").strip()
        if not re.fullmatch(r"\d{2}-\d{4}", raw):
            raise forms.ValidationError(
                "Informe a competência no formato MM-AAAA."
            )
        try:
            parsed = datetime.strptime(raw, "%m-%Y").date()
        except ValueError as exc:
            raise forms.ValidationError(
                "Informe uma competência válida no formato MM-AAAA."
            ) from exc
        return parsed.replace(day=1)

    def clean_title(self):
        return (self.cleaned_data.get("title") or "").strip()

    def clean_documentNumber(self):
        return (self.cleaned_data.get("documentNumber") or "").strip()

    def clean_file(self):
        files = self.cleaned_data.get("file") or []
        validate_accounts_payable_files(files)
        return files

    def _clean_money(self, field, label):
        try:
            return AccountsPayableService.parse_money(
                self.cleaned_data.get(field),
                label=label,
            )
        except AccountsPayableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def _clean_percent(self, field, label):
        try:
            return AccountsPayableService.parse_percent(
                self.cleaned_data.get(field),
                label=label,
            )
        except AccountsPayableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_originalValue(self):
        return self._clean_money("originalValue", "valor original")

    def clean_discountPercent(self):
        return self._clean_percent("discountPercent", "% desconto")

    def clean_penaltyPercent(self):
        return self._clean_percent("penaltyPercent", "% multa")

    def clean_feesPercent(self):
        return self._clean_percent("feesPercent", "% juros")

    def clean_chargesPercent(self):
        return self._clean_percent("chargesPercent", "% encargos")

    def clean(self):
        cleaned_data = super().clean()
        condominium = cleaned_data.get("condominium")
        paymaster = cleaned_data.get("paymaster")
        title = cleaned_data.get("title")
        scope = cleaned_data.get("scope")
        due_date = cleaned_data.get("dueDate")
        chart_of_accounts = cleaned_data.get("chartOfAccounts")
        cash_account = cleaned_data.get("cashAccount")

        if (
            condominium
            and chart_of_accounts
            and chart_of_accounts.condominium_id != condominium.pk
        ):
            self.add_error(
                "chartOfAccounts",
                "O plano de contas deve pertencer ao condomínio "
                "selecionado.",
            )

        if (
            condominium
            and cash_account
            and cash_account.condominium_id != condominium.pk
        ):
            self.add_error(
                "cashAccount",
                "A conta de caixa deve pertencer ao condomínio "
                "selecionado.",
            )

        if cash_account and not cash_account.is_active:
            self.add_error(
                "cashAccount",
                "Selecione uma conta de caixa ativa.",
            )

        if paymaster and not paymaster.is_active:
            self.add_error(
                "paymaster",
                "Selecione uma entidade pagadora ativa.",
            )

        files = cleaned_data.get("file") or []
        has_existing_attachments = bool(
            self.instance
            and self.instance.pk
            and self.instance.attachments.exists()
        )
        if not files and not has_existing_attachments:
            self.add_error(
                "file",
                "Anexe ao menos um arquivo.",
            )

        record_date = (
            self.instance.recordDate
            if self.instance and self.instance.pk
            else timezone.localdate()
        )

        if condominium and paymaster and title and scope and due_date:
            duplicates = AccountsPayable.objects.filter(
                condominium=condominium,
                paymaster=paymaster,
                title=title,
                recordDate=record_date,
                dueDate=due_date,
                scope=scope,
            )
            if self.instance and self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error(
                    None,
                    "Já existe uma conta a pagar com este condomínio, "
                    "entidade pagadora, título, data de registro, "
                    "vencimento e competência.",
                )

        self._refresh_calculated_values(cleaned_data)

        return cleaned_data

    def _refresh_calculated_values(self, cleaned_data):
        """Mantém total e saldo coerentes na apresentação do formulário.

        O valor definitivo é recalculado pelo ``AccountsPayableService`` no
        momento da gravação; aqui apenas evitamos que a tela reexibida após
        um erro mostre total e saldo divergentes.
        """
        original = cleaned_data.get("originalValue")
        if original is None:
            return

        value_fields = (
            "originalValue",
            "discountPercent",
            "penaltyPercent",
            "feesPercent",
            "chargesPercent",
        )
        if any(field in self.errors for field in value_fields):
            return

        amounts = AccountsPayableService.calculate_amounts(
            original,
            discount_percent=cleaned_data.get("discountPercent"),
            penalty_percent=cleaned_data.get("penaltyPercent"),
            fees_percent=cleaned_data.get("feesPercent"),
            charges_percent=cleaned_data.get("chargesPercent"),
        )

        for field, value in amounts.items():
            setattr(self.instance, field, value)

        paid = (
            AccountsPayableService.paid_total(self.instance.pk)
            if self.instance.pk
            else AccountsPayableService.ZERO
        )
        self.instance.balance = AccountsPayableService.calculate_balance(
            amounts["totalAmount"],
            paid,
        )

    def persist_attachments(self, accounts_payable, user=None):
        """Persiste os arquivos enviados no campo ``file``."""
        for uploaded in self.cleaned_data.get("file") or []:
            AccountsPayableAttachment.objects.create(
                accountsPayable=accounts_payable,
                file=uploaded,
                created_by=user,
            )

    def save(self, commit=True):
        instance = super().save(commit=commit)
        if commit:
            self.persist_attachments(instance)
        return instance


class AccountsPayablePaymentForm(forms.Form):
    """Formulário da ação Pagamento (página intermediária)."""

    accountsPayable = forms.ModelChoiceField(
        label="Conta a pagar",
        queryset=AccountsPayable.objects.none(),
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    financialTransaction = forms.ModelChoiceField(
        label="Operação financeira",
        queryset=FinancialTransaction.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    creditDate = forms.DateField(
        label="Data do pagamento",
        widget=ISODateInput(attrs={"class": "form-control"}),
    )
    amountCredit = forms.CharField(
        label="Valor do pagamento",
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
    )
    fileCredit = MultipleFileField(
        label="Arquivo do Documento",
        required=True,
        help_text=ACCOUNTS_PAYABLE_FILE_HELP,
    )

    def __init__(self, *args, accounts_payables=None, **kwargs):
        super().__init__(*args, **kwargs)
        if accounts_payables is not None:
            self.fields[
                "accountsPayable"
            ].queryset = accounts_payables
        if not self.is_bound and not self.initial.get("creditDate"):
            self.initial["creditDate"] = timezone.localdate()

    def clean_amountCredit(self):
        try:
            return AccountsPayableService.parse_money(
                self.cleaned_data.get("amountCredit"),
                label="valor do pagamento",
                required=True,
            )
        except AccountsPayableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_fileCredit(self):
        files = self.cleaned_data.get("fileCredit") or []
        validate_accounts_payable_files(files)
        return files

    def clean(self):
        cleaned_data = super().clean()
        accounts_payable = cleaned_data.get("accountsPayable")
        amount = cleaned_data.get("amountCredit")

        if accounts_payable is not None and amount is not None:
            available = AccountsPayableService.available_balance(
                accounts_payable
            )
            if amount > available:
                self.add_error(
                    "amountCredit",
                    "O valor do pagamento excede o saldo disponível de "
                    f"R$ {available:.2f}.",
                )

        return cleaned_data


class AccountsPayablePaymentInlineForm(forms.ModelForm):
    """Formulário do inline de pagamentos da conta a pagar."""

    amountCredit = forms.CharField(
        label="Valor do pagamento",
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
    )
    fileCredit = MultipleFileField(
        label="Arquivo do Documento",
        required=False,
        help_text=ACCOUNTS_PAYABLE_FILE_HELP,
    )

    class Meta:
        model = AccountsPayablePayment
        fields = ("financialTransaction", "creditDate", "amountCredit", "fileCredit")
        widgets = {
            "financialTransaction": forms.Select(
                attrs={"class": "form-control"}
            ),
            "creditDate": ISODateInput(attrs={"class": "form-control"}),
        }
        labels = {
            "financialTransaction": "Operação financeira",
            "creditDate": "Data do pagamento",
            "amountCredit": "Valor do pagamento",
            "fileCredit": "Arquivo do Documento",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        transactions = FinancialTransaction.objects.filter(is_active=True)
        if (
            self.instance
            and self.instance.pk
            and self.instance.financialTransaction_id
        ):
            transactions = FinancialTransaction.objects.filter(
                Q(is_active=True)
                | Q(pk=self.instance.financialTransaction_id)
            )
        # A tela pode ser renderizada em modo somente leitura, quando o Admin
        # remove campos do formulário via ``readonly_fields``. Por isso os
        # acessos abaixo precisam ser tolerantes a campos ausentes.
        if "financialTransaction" in self.fields:
            self.fields["financialTransaction"].queryset = transactions
            # Os campos só são exigidos quando a linha é preenchida.
            self.fields["financialTransaction"].required = False

        if self.instance and self.instance.pk:
            # Pagamentos são históricos: nunca são alterados pela tela.
            self.fields["fileCredit"].help_text = attachments_help_text(
                self.instance.attachments.all(),
                label="Arquivos",
            )
            for field in self.fields.values():
                field.disabled = True
            return

        if not self.is_bound:
            if not self.initial.get("creditDate"):
                self.initial["creditDate"] = timezone.localdate()
            if (
                self.instance
                and self.instance.amountCredit is not None
            ):
                self.initial["amountCredit"] = number_format(
                    self.instance.amountCredit,
                    2,
                    force_grouping=True,
                )

    def has_changed(self):
        """Considera vazia a linha sem operação e sem valor.

        A data do pagamento já vem preenchida com a data atual, então uma
        linha intocada não pode ser tratada como preenchida apenas por
        causa dela.
        """
        if self.instance and self.instance.pk:
            return False
        if not super().has_changed():
            return False

        files = getattr(self, "files", None)
        uploaded = (
            files.get(self.add_prefix("fileCredit")) if files else None
        )
        if isinstance(uploaded, (list, tuple)):
            has_file = any(uploaded)
        else:
            has_file = bool(uploaded)

        return bool(
            self.data.get(self.add_prefix("financialTransaction"))
            or self.data.get(self.add_prefix("amountCredit"))
            or has_file
        )

    def clean_amountCredit(self):
        try:
            return AccountsPayableService.parse_money(
                self.cleaned_data.get("amountCredit"),
                label="valor do pagamento",
                required=False,
            )
        except AccountsPayableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_fileCredit(self):
        files = self.cleaned_data.get("fileCredit") or []
        validate_accounts_payable_files(files)
        return files

    def clean(self):
        cleaned_data = super().clean()

        if self.instance and self.instance.pk:
            return cleaned_data

        operation = cleaned_data.get("financialTransaction")
        amount = cleaned_data.get("amountCredit")
        credit_date = cleaned_data.get("creditDate")
        files = cleaned_data.get("fileCredit") or []

        if operation is None and amount is None and not files:
            # Linha não preenchida: o pagamento será registrado pela ação
            # "Efetuar Pagamento" ou por uma nova linha.
            return cleaned_data

        if operation is None and "financialTransaction" not in self.errors:
            self.add_error(
                "financialTransaction",
                "Selecione a operação financeira do pagamento.",
            )
        if amount is None and "amountCredit" not in self.errors:
            self.add_error(
                "amountCredit",
                "Informe o valor do pagamento.",
            )
        if credit_date is None and "creditDate" not in self.errors:
            self.add_error(
                "creditDate",
                "Informe a data do pagamento.",
            )
        if not files and "fileCredit" not in self.errors:
            self.add_error(
                "fileCredit",
                "Anexe ao menos um arquivo do documento.",
            )

        return cleaned_data

    def persist_attachments(self, payment, user=None):
        """Persiste os arquivos enviados no campo ``fileCredit``."""
        for uploaded in self.cleaned_data.get("fileCredit") or []:
            AccountsPayablePaymentAttachment.objects.create(
                accountsPayablePayment=payment,
                file=uploaded,
                created_by=user,
            )


class AccountsPayablePaymentFormSet(forms.BaseInlineFormSet):
    """Valida a soma dos pagamentos contra o saldo antes de persistir."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return

        accounts_payable = self.instance
        if not accounts_payable:
            return

        total_payments = AccountsPayableService.ZERO
        for form in self.forms:
            if not form.cleaned_data:
                continue
            if form.cleaned_data.get("DELETE"):
                continue
            if form.instance.pk:
                continue
            amount = form.cleaned_data.get("amountCredit")
            if amount:
                total_payments += amount

        if total_payments <= 0:
            return

        total_amount = accounts_payable.totalAmount
        if accounts_payable.originalValue is not None:
            # O formulário principal pode ter alterado os valores; nesse
            # caso o total em memória ainda é o persistido. Recalcula para
            # validar os pagamentos contra o total efetivamente submetido.
            try:
                amounts = AccountsPayableService.calculate_amounts(
                    AccountsPayableService.parse_money(
                        accounts_payable.originalValue,
                        label="valor original",
                    ),
                    discount_percent=accounts_payable.discountPercent,
                    penalty_percent=accounts_payable.penaltyPercent,
                    fees_percent=accounts_payable.feesPercent,
                    charges_percent=accounts_payable.chargesPercent,
                )
            except AccountsPayableValidationError:
                return
            total_amount = amounts["totalAmount"]
        else:
            total_amount = None

        if total_amount is None:
            raise forms.ValidationError(
                "A conta a pagar não possui valor total para receber "
                "pagamentos."
            )

        payments_total = Decimal(
            FinancialRepository.get_accounts_payable_payments_total(
                accounts_payable.pk
            )
            or 0
        ) if accounts_payable.pk else AccountsPayableService.ZERO
        available = Decimal(total_amount) - payments_total

        if total_payments > available:
            raise forms.ValidationError(
                "A soma dos pagamentos excede o saldo disponível de "
                f"R$ {max(available, AccountsPayableService.ZERO):.2f}."
            )


ACCOUNTS_RECEIVABLE_FILE_ACCEPT = ",".join(
    sorted(ALLOWED_ACCOUNTS_RECEIVABLE_FILE_EXTENSIONS)
)
ACCOUNTS_RECEIVABLE_FILE_HELP = (
    "Formatos aceitos: .doc, .docx, .pdf, .odt, .txt e .rtf. "
    "É possível selecionar mais de um arquivo."
)


def validate_accounts_receivable_files(files):
    """Valida a extensão e o tamanho de cada arquivo enviado."""
    errors = []
    for file in files:
        try:
            validate_accounts_receivable_file_extension(file)
            validate_accounts_receivable_file_size(file)
        except DjangoValidationError as exc:
            errors.extend(exc.messages)
    if errors:
        raise forms.ValidationError(errors)


class ReceivableCollectionField(forms.ModelMultipleChoiceField):
    """Seleção múltipla e pesquisável de cobranças da conta a receber."""

    def label_from_instance(self, obj):
        billing_date = (
            obj.billingDate.strftime("%d/%m/%Y")
            if obj.billingDate
            else "-"
        )
        scope = obj.scope.strftime("%m/%Y") if obj.scope else "-"
        value = (
            number_format(obj.totalAmount, 2, force_grouping=True)
            if obj.totalAmount is not None
            else "-"
        )
        return (
            f"#{obj.pk} - {obj.condominium} - {billing_date} - {scope} - "
            f"{obj.title} - {value}"
        )


class AccountsReceivableForm(forms.ModelForm):
    """Formulário do módulo 13. Contas a Receber."""

    receivableCollection = ReceivableCollectionField(
        label="Cobranças",
        required=False,
        queryset=Collection.objects.none(),
        widget=forms.SelectMultiple(
            attrs={
                "class": "form-control",
                "data-placeholder": "Selecione as cobranças cadastradas",
            }
        ),
        help_text=(
            "Selecione as cobranças do mesmo condomínio que devem ser "
            "associadas à conta a receber."
        ),
        error_messages={
            "invalid_choice": "Selecione cobranças válidas.",
            "invalid_list": "Informe uma lista de cobranças válidas.",
        },
    )

    scope = forms.CharField(
        label="Competência",
        max_length=7,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-scope",
                "placeholder": "MM-AAAA",
                "inputmode": "numeric",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o mês e o ano no formato MM-AAAA.",
    )

    originalValue = forms.CharField(
        label="Valor original",
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Informe o valor sem o símbolo R$.",
    )

    discountPercent = forms.CharField(
        label="% Desconto",
        required=False,
        max_length=6,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    penaltyPercent = forms.CharField(
        label="% Multa",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    feesPercent = forms.CharField(
        label="% Juros",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    chargesPercent = forms.CharField(
        label="% Encargos",
        required=False,
        max_length=8,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-percent",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
        help_text="Percentual entre 0 e 100.",
    )

    file = MultipleFileField(
        label="Anexos",
        required=False,
        help_text=ACCOUNTS_RECEIVABLE_FILE_HELP,
    )

    class Meta:
        model = AccountsReceivable
        fields = (
            "condominium",
            "paymaster",
            "financialOperations",
            "title",
            "dueDate",
            "scope",
            "documentNumber",
            "originalValue",
            "discountPercent",
            "penaltyPercent",
            "feesPercent",
            "chargesPercent",
            "chartOfAccounts",
            "cashAccount",
            "is_active",
            "file",
        )
        widgets = {
            "condominium": forms.Select(attrs={"class": "form-control"}),
            "paymaster": forms.Select(attrs={"class": "form-control"}),
            "financialOperations": forms.Select(
                attrs={"class": "form-control"}
            ),
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": "255",
                    "placeholder": "Ex.: Aluguel de salão",
                }
            ),
            "dueDate": ISODateInput(attrs={"class": "form-control"}),
            "documentNumber": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "maxlength": "50",
                    "placeholder": "Ex.: REC 1234",
                }
            ),
            "chartOfAccounts": forms.Select(
                attrs={"class": "form-control"}
            ),
            "cashAccount": forms.Select(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
        labels = {
            "condominium": "Condomínio",
            "paymaster": "Entidade pagadora",
            "financialOperations": "Operação financeira",
            "title": "Título",
            "receivedDate": "Data de registro",
            "dueDate": "Data de vencimento",
            "scope": "Competência",
            "documentNumber": "Número do documento",
            "chartOfAccounts": "Plano de contas",
            "cashAccount": "Conta de caixa",
            "is_active": "Ativo",
        }
        help_texts = {
            "condominium": "Selecione o condomínio da conta a receber.",
            "paymaster": "Selecione a entidade pagadora.",
            "financialOperations": (
                "Selecione a operação financeira da conta a receber."
            ),
            "dueDate": "Informe a data de vencimento da conta.",
            "documentNumber": "Informe o número do documento, se houver.",
            "chartOfAccounts": (
                "Selecione o plano de contas do condomínio."
            ),
            "cashAccount": (
                "Selecione a conta caixa do condomínio, se aplicável."
            ),
            "is_active": "Indica se a conta a receber está ativa.",
        }
        error_messages = {
            "condominium": {
                "required": "Selecione o condomínio.",
                "invalid_choice": "Selecione um condomínio válido.",
            },
            "paymaster": {
                "required": "Selecione a entidade pagadora.",
                "invalid_choice": "Selecione uma entidade pagadora válida.",
            },
            "financialOperations": {
                "required": "Selecione a operação financeira.",
                "invalid_choice": "Selecione uma operação financeira válida.",
            },
            "title": {
                "required": "Informe o título.",
                "max_length": "O título deve ter no máximo 255 caracteres.",
            },
            "dueDate": {
                "required": "Informe a data de vencimento.",
                "invalid": "Informe uma data válida.",
            },
            "chartOfAccounts": {
                "required": "Selecione o plano de contas.",
                "invalid_choice": "Selecione um plano de contas válido.",
            },
            "documentNumber": {
                "max_length": (
                    "O número do documento deve ter no máximo 50 "
                    "caracteres."
                ),
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["receivableCollection"].queryset = (
            Collection.objects.select_related("condominium")
        )

        today = timezone.localdate()
        if self.instance and not self.instance.pk:
            # Exibe a data atual no formulário de inclusão. O valor
            # definitivo continua sendo gravado pelo servidor no save.
            self.instance.receivedDate = today

        if self.instance and self.instance.pk:
            self.fields["file"].help_text = attachments_help_text(
                self.instance.attachments.all()
            )
            if not AccountsReceivableService.can_edit(self.instance):
                self.fields["file"].disabled = True

        if self.is_bound:
            return

        if self.instance and self.instance.pk:
            if self.instance.scope:
                self.initial["scope"] = self.instance.scope.strftime("%m-%Y")
            self.initial["receivableCollection"] = list(
                self.instance.collections.values_list("pk", flat=True)
            )
            for field in (
                "originalValue",
                "discountPercent",
                "penaltyPercent",
                "feesPercent",
                "chargesPercent",
            ):
                value = getattr(self.instance, field, None)
                if value is not None:
                    self.initial[field] = number_format(
                        value, 2, force_grouping=True
                    )
        else:
            self.initial["scope"] = today.strftime("%m-%Y")
            if not self.initial.get("dueDate"):
                self.initial["dueDate"] = today

    def clean_scope(self):
        raw = (self.cleaned_data.get("scope") or "").strip()
        if not re.fullmatch(r"\d{2}-\d{4}", raw):
            raise forms.ValidationError(
                "Informe a competência no formato MM-AAAA."
            )
        try:
            parsed = datetime.strptime(raw, "%m-%Y").date()
        except ValueError as exc:
            raise forms.ValidationError(
                "Informe uma competência válida no formato MM-AAAA."
            ) from exc
        return parsed.replace(day=1)

    def clean_title(self):
        return (self.cleaned_data.get("title") or "").strip()

    def clean_documentNumber(self):
        return (self.cleaned_data.get("documentNumber") or "").strip()

    def clean_file(self):
        files = self.cleaned_data.get("file") or []
        validate_accounts_receivable_files(files)
        return files

    def _clean_money(self, field, label):
        try:
            return AccountsReceivableService.parse_money(
                self.cleaned_data.get(field),
                label=label,
            )
        except AccountsReceivableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def _clean_percent(self, field, label):
        try:
            return AccountsReceivableService.parse_percent(
                self.cleaned_data.get(field),
                label=label,
            )
        except AccountsReceivableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_originalValue(self):
        return self._clean_money("originalValue", "valor original")

    def clean_discountPercent(self):
        return self._clean_percent("discountPercent", "% desconto")

    def clean_penaltyPercent(self):
        return self._clean_percent("penaltyPercent", "% multa")

    def clean_feesPercent(self):
        return self._clean_percent("feesPercent", "% juros")

    def clean_chargesPercent(self):
        return self._clean_percent("chargesPercent", "% encargos")

    def clean(self):
        cleaned_data = super().clean()
        condominium = cleaned_data.get("condominium")
        paymaster = cleaned_data.get("paymaster")
        title = cleaned_data.get("title")
        scope = cleaned_data.get("scope")
        due_date = cleaned_data.get("dueDate")
        chart_of_accounts = cleaned_data.get("chartOfAccounts")
        cash_account = cleaned_data.get("cashAccount")

        if (
            condominium
            and chart_of_accounts
            and chart_of_accounts.condominium_id != condominium.pk
        ):
            self.add_error(
                "chartOfAccounts",
                "O plano de contas deve pertencer ao condomínio "
                "selecionado.",
            )

        if (
            condominium
            and cash_account
            and cash_account.condominium_id != condominium.pk
        ):
            self.add_error(
                "cashAccount",
                "A conta de caixa deve pertencer ao condomínio "
                "selecionado.",
            )

        if cash_account and not cash_account.is_active:
            self.add_error(
                "cashAccount",
                "Selecione uma conta de caixa ativa.",
            )

        if paymaster and not paymaster.is_active:
            self.add_error(
                "paymaster",
                "Selecione uma entidade pagadora ativa.",
            )

        record_date = (
            self.instance.receivedDate
            if self.instance and self.instance.pk
            else timezone.localdate()
        )

        if condominium and paymaster and title and scope and due_date:
            duplicates = AccountsReceivable.objects.filter(
                condominium=condominium,
                paymaster=paymaster,
                title=title,
                receivedDate=record_date,
                dueDate=due_date,
                scope=scope,
            )
            if self.instance and self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error(
                    None,
                    "Já existe uma conta a receber com este condomínio, "
                    "entidade pagadora, título, data de registro, "
                    "vencimento e competência.",
                )

        if "receivableCollection" not in self.errors:
            try:
                AccountsReceivableService.validate_collection_selection(
                    self.instance,
                    cleaned_data.get("receivableCollection") or [],
                    condominium=condominium,
                )
            except AccountsReceivableError as exc:
                self.add_error("receivableCollection", str(exc))

        self._refresh_calculated_values(cleaned_data)

        return cleaned_data

    def _refresh_calculated_values(self, cleaned_data):
        """Mantém total e saldo coerentes na apresentação do formulário."""
        original = cleaned_data.get("originalValue")
        if original is None:
            return

        value_fields = (
            "originalValue",
            "discountPercent",
            "penaltyPercent",
            "feesPercent",
            "chargesPercent",
        )
        if any(field in self.errors for field in value_fields):
            return

        amounts = AccountsReceivableService.calculate_amounts(
            original,
            discount_percent=cleaned_data.get("discountPercent"),
            penalty_percent=cleaned_data.get("penaltyPercent"),
            fees_percent=cleaned_data.get("feesPercent"),
            charges_percent=cleaned_data.get("chargesPercent"),
        )

        for field, value in amounts.items():
            setattr(self.instance, field, value)

        received = (
            AccountsReceivableService.received_total(self.instance.pk)
            if self.instance.pk
            else AccountsReceivableService.ZERO
        )
        self.instance.balance = (
            AccountsReceivableService.calculate_balance(
                amounts["totalAmount"],
                received,
            )
        )

    def persist_attachments(self, accounts_receivable, user=None):
        """Persiste os arquivos enviados no campo ``file``."""
        for uploaded in self.cleaned_data.get("file") or []:
            AccountsReceivableAttachment.objects.create(
                accountsReceivable=accounts_receivable,
                file=uploaded,
                created_by=user,
            )

    def save(self, commit=True):
        instance = super().save(commit=commit)
        if commit:
            self.persist_attachments(instance)
        return instance


class AccountsReceivableReceiptForm(forms.Form):
    """Formulário da ação Recebimento (página intermediária)."""

    accountsReceivable = forms.ModelChoiceField(
        label="Conta a receber",
        queryset=AccountsReceivable.objects.none(),
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    financialTransaction = forms.ModelChoiceField(
        label="Operação financeira",
        queryset=FinancialTransaction.objects.filter(is_active=True),
        widget=forms.Select(attrs={"class": "form-control"}),
    )
    creditDate = forms.DateField(
        label="Data do recebimento",
        widget=ISODateInput(attrs={"class": "form-control"}),
    )
    amountCredit = forms.CharField(
        label="Valor do recebimento",
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
    )
    fileCredit = MultipleFileField(
        label="Arquivo do Documento",
        required=False,
        help_text=ACCOUNTS_RECEIVABLE_FILE_HELP,
    )

    def __init__(self, *args, accounts_receivables=None, **kwargs):
        super().__init__(*args, **kwargs)
        if accounts_receivables is not None:
            self.fields[
                "accountsReceivable"
            ].queryset = accounts_receivables
        if not self.is_bound and not self.initial.get("creditDate"):
            self.initial["creditDate"] = timezone.localdate()

    def clean_amountCredit(self):
        try:
            return AccountsReceivableService.parse_money(
                self.cleaned_data.get("amountCredit"),
                label="valor do recebimento",
                required=True,
            )
        except AccountsReceivableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_fileCredit(self):
        files = self.cleaned_data.get("fileCredit") or []
        validate_accounts_receivable_files(files)
        return files

    def clean(self):
        cleaned_data = super().clean()
        accounts_receivable = cleaned_data.get("accountsReceivable")
        amount = cleaned_data.get("amountCredit")

        if accounts_receivable is not None and amount is not None:
            available = AccountsReceivableService.available_balance(
                accounts_receivable
            )
            if amount > available:
                self.add_error(
                    "amountCredit",
                    "O valor do recebimento excede o saldo disponível de "
                    f"R$ {available:.2f}.",
                )

        return cleaned_data


class AccountsReceivableReceiptInlineForm(forms.ModelForm):
    """Formulário do inline de recebimentos da conta a receber."""

    amountCredit = forms.CharField(
        label="Valor do recebimento",
        required=False,
        max_length=20,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mask-currency",
                "placeholder": "0,00",
                "inputmode": "decimal",
                "autocomplete": "off",
            }
        ),
    )
    fileCredit = MultipleFileField(
        label="Arquivo do Documento",
        required=False,
        help_text=ACCOUNTS_RECEIVABLE_FILE_HELP,
    )

    class Meta:
        model = AccountsReceivableReceipt
        fields = (
            "financialTransaction",
            "creditDate",
            "amountCredit",
            "fileCredit",
        )
        widgets = {
            "financialTransaction": forms.Select(
                attrs={"class": "form-control"}
            ),
            "creditDate": ISODateInput(attrs={"class": "form-control"}),
        }
        labels = {
            "financialTransaction": "Operação financeira",
            "creditDate": "Data do recebimento",
            "amountCredit": "Valor do recebimento",
            "fileCredit": "Arquivo do Documento",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        transactions = FinancialTransaction.objects.filter(is_active=True)
        if (
            self.instance
            and self.instance.pk
            and self.instance.financialTransaction_id
        ):
            transactions = FinancialTransaction.objects.filter(
                Q(is_active=True)
                | Q(pk=self.instance.financialTransaction_id)
            )
        # A tela pode ser renderizada em modo somente leitura, quando o Admin
        # remove campos do formulário via ``readonly_fields``. Por isso os
        # acessos abaixo precisam ser tolerantes a campos ausentes.
        if "financialTransaction" in self.fields:
            self.fields["financialTransaction"].queryset = transactions
            # Os campos só são exigidos quando a linha é preenchida.
            self.fields["financialTransaction"].required = False

        if self.instance and self.instance.pk:
            # Recebimentos são históricos: nunca são alterados pela tela.
            self.fields["fileCredit"].help_text = attachments_help_text(
                self.instance.attachments.all(),
                label="Arquivos",
            )
            for field in self.fields.values():
                field.disabled = True
            return

        if not self.is_bound:
            if not self.initial.get("creditDate"):
                self.initial["creditDate"] = timezone.localdate()
            if self.instance and self.instance.amountCredit is not None:
                self.initial["amountCredit"] = number_format(
                    self.instance.amountCredit,
                    2,
                    force_grouping=True,
                )

    def has_changed(self):
        """Considera vazia a linha sem operação e sem valor."""
        if self.instance and self.instance.pk:
            return False
        if not super().has_changed():
            return False

        files = getattr(self, "files", None)
        uploaded = (
            files.get(self.add_prefix("fileCredit")) if files else None
        )
        if isinstance(uploaded, (list, tuple)):
            has_file = any(uploaded)
        else:
            has_file = bool(uploaded)

        return bool(
            self.data.get(self.add_prefix("financialTransaction"))
            or self.data.get(self.add_prefix("amountCredit"))
            or has_file
        )

    def clean_amountCredit(self):
        try:
            return AccountsReceivableService.parse_money(
                self.cleaned_data.get("amountCredit"),
                label="valor do recebimento",
                required=False,
            )
        except AccountsReceivableValidationError as exc:
            raise forms.ValidationError(str(exc))

    def clean_fileCredit(self):
        files = self.cleaned_data.get("fileCredit") or []
        validate_accounts_receivable_files(files)
        return files

    def clean(self):
        cleaned_data = super().clean()

        if self.instance and self.instance.pk:
            return cleaned_data

        operation = cleaned_data.get("financialTransaction")
        amount = cleaned_data.get("amountCredit")
        credit_date = cleaned_data.get("creditDate")
        files = cleaned_data.get("fileCredit") or []

        if operation is None and amount is None and not files:
            # Linha não preenchida: o recebimento será registrado pela ação
            # "Efetuar Recebimento" ou por uma nova linha.
            return cleaned_data

        if operation is None and "financialTransaction" not in self.errors:
            self.add_error(
                "financialTransaction",
                "Selecione a operação financeira do recebimento.",
            )
        if amount is None and "amountCredit" not in self.errors:
            self.add_error(
                "amountCredit",
                "Informe o valor do recebimento.",
            )
        if credit_date is None and "creditDate" not in self.errors:
            self.add_error(
                "creditDate",
                "Informe a data do recebimento.",
            )

        return cleaned_data

    def persist_attachments(self, receipt, user=None):
        """Persiste os arquivos enviados no campo ``fileCredit``."""
        for uploaded in self.cleaned_data.get("fileCredit") or []:
            AccountsReceivableReceiptAttachment.objects.create(
                accountsReceivableReceipt=receipt,
                file=uploaded,
                created_by=user,
            )


class AccountsReceivableReceiptFormSet(forms.BaseInlineFormSet):
    """Valida a soma dos recebimentos contra o saldo antes de persistir."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return

        accounts_receivable = self.instance
        if not accounts_receivable:
            return

        total_receipts = AccountsReceivableService.ZERO
        for form in self.forms:
            if not form.cleaned_data:
                continue
            if form.cleaned_data.get("DELETE"):
                continue
            if form.instance.pk:
                continue
            amount = form.cleaned_data.get("amountCredit")
            if amount:
                total_receipts += amount

        if total_receipts <= 0:
            return

        total_amount = accounts_receivable.totalAmount
        if accounts_receivable.originalValue is not None:
            # O formulário principal pode ter alterado os valores; recalculamos
            # para validar os recebimentos contra o total submetido.
            try:
                amounts = AccountsReceivableService.calculate_amounts(
                    AccountsReceivableService.parse_money(
                        accounts_receivable.originalValue,
                        label="valor original",
                    ),
                    discount_percent=accounts_receivable.discountPercent,
                    penalty_percent=accounts_receivable.penaltyPercent,
                    fees_percent=accounts_receivable.feesPercent,
                    charges_percent=accounts_receivable.chargesPercent,
                )
            except AccountsReceivableValidationError:
                return
            total_amount = amounts["totalAmount"]
        else:
            total_amount = None

        if total_amount is None:
            raise forms.ValidationError(
                "A conta a receber não possui valor total para receber "
                "recebimentos."
            )

        receipts_total = Decimal(
            FinancialRepository.get_accounts_receivable_receipts_total(
                accounts_receivable.pk
            )
            or 0
        ) if accounts_receivable.pk else AccountsReceivableService.ZERO
        available = Decimal(total_amount) - receipts_total

        if total_receipts > available:
            raise forms.ValidationError(
                "A soma dos recebimentos excede o saldo disponível de "
                f"R$ {max(available, AccountsReceivableService.ZERO):.2f}."
            )
