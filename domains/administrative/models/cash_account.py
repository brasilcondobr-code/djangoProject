from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models, transaction

from domains.administrative.models.bank_accounts import BankAccount
from domains.administrative.models.chart_of_account import ChartOfAccount
from domains.condominium.models.condominium import Condominium


CASH_ACCOUNT_CODE_PATTERN = r'^001\.[0-9]{3}$'


class CashAccountSequence(models.Model):
    """Contador persistente por condomínio.

    Mantém o último número emitido para que códigos de contas caixa não sejam
    reutilizados depois da exclusão de um registro.
    """

    class Meta:
        app_label = 'administrative'
        verbose_name = 'Sequência de Conta Caixa'
        verbose_name_plural = 'Sequências de Contas Caixas'
        db_table = 'administrative_cashaccountsequence'

    condominium = models.OneToOneField(
        Condominium,
        on_delete=models.CASCADE,
        related_name='cash_account_sequence',
        verbose_name='Condomínio',
    )
    last_number = models.PositiveIntegerField(
        default=0,
        verbose_name='Último número gerado',
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em',
    )

    def __str__(self):
        return f'{self.condominium} - {self.last_number:03d}'


class CashAccount(models.Model):
    class Meta:
        app_label = 'administrative'
        verbose_name = '12. Conta Caixa'
        verbose_name_plural = '12. Contas Caixas'
        ordering = ['condominium', 'cash_account']
        db_table = 'administrative_cashaccount'
        constraints = [
            models.UniqueConstraint(
                fields=['condominium', 'bank_account', 'cash_account'],
                name='uq_cash_account_condominium_bank_code',
            ),
            models.CheckConstraint(
                check=models.Q(cash_account__regex=CASH_ACCOUNT_CODE_PATTERN),
                name='ck_cash_account_code_format',
            ),
        ]

    condominium = models.ForeignKey(
        Condominium,
        on_delete=models.CASCADE,
        related_name='cash_accounts',
        verbose_name='Condomínio',
    )

    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name='cash_accounts',
        verbose_name='Conta Bancária',
    )

    chart_of_account = models.ForeignKey(
        ChartOfAccount,
        on_delete=models.PROTECT,
        related_name='cash_accounts',
        verbose_name='Plano de Contas',
    )

    cash_account = models.CharField(
        max_length=20,
        editable=False,
        validators=[
            RegexValidator(
                regex=CASH_ACCOUNT_CODE_PATTERN,
                message='O código da conta caixa deve estar no formato 001.001.',
            ),
        ],
        help_text='Gerado automaticamente pelo sistema.',
        verbose_name='Conta de Caixa',
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Ativo',
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='created_cash_accounts',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário que criou o registro',
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='updated_cash_accounts',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário de atualização',
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Criado em',
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Atualizado em',
    )

    def __str__(self):
        return f'{self.cash_account} - {self.condominium}'

    def clean(self):
        super().clean()

        if self.condominium_id and self.bank_account_id:
            if self.bank_account.condominium_id != self.condominium_id:
                raise ValidationError({
                    'bank_account': (
                        'A conta bancária deve pertencer ao condomínio '
                        'selecionado.'
                    ),
                })

        if self.condominium_id and self.chart_of_account_id:
            if self.chart_of_account.condominium_id != self.condominium_id:
                raise ValidationError({
                    'chart_of_account': (
                        'O plano de contas deve pertencer ao condomínio '
                        'selecionado.'
                    ),
                })

    def save(self, *args, **kwargs):
        if self._state.adding and not self.cash_account:
            from domains.administrative.services.cash_account_service import (
                CashAccountService,
            )

            with transaction.atomic():
                self.cash_account = CashAccountService.next_code(
                    self.condominium,
                )
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)
