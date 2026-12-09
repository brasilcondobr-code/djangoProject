from django import forms
from django.urls import reverse

from domains.administrative.models import (
    BankAccount,
    CashAccount,
    CashAccountSequence,
    ChartOfAccount,
)
from domains.administrative.services.cash_account_service import (
    CashAccountService,
)


class CashAccountForm(forms.ModelForm):

    class Meta:
        model = CashAccount
        fields = (
            'condominium',
            'bank_account',
            'chart_of_account',
            'is_active',
        )
        labels = {
            'condominium': 'Condomínio',
            'bank_account': 'Conta Bancária',
            'chart_of_account': 'Plano de Contas',
            'is_active': 'Ativo',
        }
        help_texts = {
            'condominium': (
                'Selecione o condomínio ao qual a conta caixa pertence.'
            ),
            'bank_account': (
                'Selecione uma conta bancária do condomínio informado.'
            ),
            'chart_of_account': (
                'Selecione um plano de contas do condomínio informado.'
            ),
            'is_active': (
                'Indica se a conta caixa está disponível para utilização.'
            ),
        }
        widgets = {
            'condominium': forms.Select(attrs={'class': 'form-control'}),
            'bank_account': forms.Select(attrs={'class': 'form-control'}),
            'chart_of_account': forms.Select(attrs={'class': 'form-control'}),
        }
        error_messages = {
            'condominium': {
                'required': 'Selecione um condomínio válido.',
                'invalid_choice': 'Selecione um condomínio válido.',
            },
            'bank_account': {
                'required': 'Selecione uma conta bancária válida.',
                'invalid_choice': 'Selecione uma conta bancária válida.',
            },
            'chart_of_account': {
                'required': 'Selecione um plano de contas válido.',
                'invalid_choice': 'Selecione um plano de contas válido.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        condominium_id = None
        # No Admin de edição o condomínio é somente leitura e, por isso, não
        # faz parte dos campos enviados pelo formulário.
        if self.is_bound and 'condominium' in self.fields:
            condominium_id = self.data.get('condominium')
        elif self.instance and self.instance.pk:
            condominium_id = self.instance.condominium_id

        try:
            condominium_id = int(condominium_id)
        except (TypeError, ValueError):
            condominium_id = None

        if condominium_id:
            bank_accounts = BankAccount.objects.filter(
                condominium_id=condominium_id,
            ).select_related('bank').order_by('account_name')
            chart_of_accounts = ChartOfAccount.objects.filter(
                condominium_id=condominium_id,
            ).order_by('account_code')
        else:
            bank_accounts = BankAccount.objects.none()
            chart_of_accounts = ChartOfAccount.objects.none()

        self.fields['bank_account'].queryset = bank_accounts
        self.fields['chart_of_account'].queryset = chart_of_accounts

        if 'condominium' in self.fields:
            self._set_widget_attr(
                self.fields['condominium'],
                'data-bank-accounts-url',
                reverse('filter_bank_accounts_by_condominium'),
            )
            self._set_widget_attr(
                self.fields['condominium'],
                'data-chart-accounts-url',
                reverse('filter_chart_accounts_by_condominium'),
            )

        # O Jazzmin aplica Select2 em todos os <select> do Admin, mas o
        # Select2 não dispara o evento "change" nativo — o que quebraria o
        # filtro dependente. O Jazzmin ignora selects com este atributo.
        for field_name in ('condominium', 'bank_account', 'chart_of_account'):
            if field_name in self.fields:
                self._set_widget_attr(
                    self.fields[field_name],
                    'data-autocomplete-light-function',
                    'select2',
                )

    @staticmethod
    def _set_widget_attr(field, name, value):
        """Aplica o atributo também ao widget interno do Admin.

        O Django Admin envolve os campos de chave estrangeira em
        ``RelatedFieldWidgetWrapper``. O wrapper não repassa os atributos
        personalizados para o ``<select>`` interno, por isso o atributo
        precisa ser definido nos dois níveis.
        """

        field.widget.attrs[name] = value
        inner_widget = getattr(field.widget, 'widget', None)
        if inner_widget is not None:
            inner_widget.attrs[name] = value

    def clean_condominium(self):
        value = self.cleaned_data.get('condominium')
        if (
            value
            and self.instance
            and self.instance.pk
            and value.pk != self.instance.condominium_id
        ):
            raise forms.ValidationError(
                'O condomínio não pode ser alterado após a criação.'
            )
        return value

    def clean(self):
        cleaned_data = super().clean()

        condominium = cleaned_data.get('condominium')
        if not condominium and self.instance and self.instance.pk:
            condominium = self.instance.condominium

        bank_account = cleaned_data.get('bank_account')
        chart_of_account = cleaned_data.get('chart_of_account')

        if (
            condominium
            and bank_account
            and bank_account.condominium_id != condominium.pk
        ):
            self.add_error(
                'bank_account',
                'A conta bancária deve pertencer ao condomínio selecionado.',
            )

        if (
            condominium
            and chart_of_account
            and chart_of_account.condominium_id != condominium.pk
        ):
            self.add_error(
                'chart_of_account',
                'O plano de contas deve pertencer ao condomínio selecionado.',
            )

        if not self.instance.pk and condominium:
            sequence = CashAccountSequence.objects.filter(
                condominium=condominium,
            ).first()
            if (
                sequence
                and sequence.last_number >= CashAccountService.MAX_NUMBER
            ):
                self.add_error(
                    'condominium',
                    'Limite de 999 contas caixa por condomínio atingido.',
                )

        if (
            self.instance.pk
            and condominium
            and bank_account
            and self.instance.cash_account
        ):
            duplicate = CashAccount.objects.filter(
                condominium=condominium,
                bank_account=bank_account,
                cash_account=self.instance.cash_account,
            ).exclude(pk=self.instance.pk)
            if duplicate.exists():
                self.add_error(
                    'bank_account',
                    (
                        'Já existe uma conta caixa com este código para '
                        'esta conta bancária.'
                    ),
                )

        return cleaned_data
