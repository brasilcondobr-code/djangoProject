import logging

from django.core.exceptions import ValidationError
from django.db import transaction

from domains.administrative.models.cash_account import CashAccountSequence
from domains.condominium.models.condominium import Condominium

logger = logging.getLogger(__name__)


class CashAccountService:
    MAX_NUMBER = 999

    @staticmethod
    @transaction.atomic
    def next_code(condominium):
        """Gera o próximo código ``001.NNN`` do condomínio.

        O bloqueio da linha do condomínio serializa a geração entre
        requisições concorrentes. O código só é considerado emitido quando a
        transação externa é confirmada; a constraint do banco é a proteção
        final contra duplicidades.
        """

        if condominium is None or not condominium.pk:
            raise ValidationError(
                'Informe o condomínio para gerar a conta caixa.'
            )

        Condominium.objects.select_for_update().get(pk=condominium.pk)

        sequence, _ = CashAccountSequence.objects.get_or_create(
            condominium=condominium,
        )
        if sequence.last_number >= CashAccountService.MAX_NUMBER:
            raise ValidationError(
                'Limite de 999 contas caixa por condomínio atingido.'
            )

        sequence.last_number += 1
        sequence.save(update_fields=['last_number', 'updated_at'])

        code = f'001.{sequence.last_number:03d}'
        logger.info(
            'Cash account code generated: condominium=%s, code=%s',
            condominium.pk,
            code,
        )
        return code

    @staticmethod
    @transaction.atomic
    def create_cash_account(data, user=None):
        from domains.administrative.models.cash_account import CashAccount

        account = CashAccount(**data)
        if user is not None:
            account.created_by = user
            account.updated_by = user

        if not account.cash_account:
            account.cash_account = CashAccountService.next_code(
                account.condominium,
            )

        account.full_clean()
        account.save()
        return account

    @staticmethod
    @transaction.atomic
    def update_cash_account(account, data, user=None):
        from domains.administrative.models.cash_account import CashAccount

        if 'condominium' in data and account.pk:
            original_condominium_id = (
                CashAccount.objects
                .filter(pk=account.pk)
                .values_list('condominium_id', flat=True)
                .first()
            )
            new_condominium = data['condominium']
            if (
                original_condominium_id
                and new_condominium.pk != original_condominium_id
            ):
                raise ValidationError(
                    'O condomínio não pode ser alterado após a criação.'
                )

        for field, value in data.items():
            setattr(account, field, value)

        if user is not None:
            account.updated_by = user

        account.full_clean()
        account.save()
        return account
