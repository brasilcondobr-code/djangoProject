import logging
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from domains.financial.exceptions import (
    AccountsPayableError,
    AccountsPayableTransitionError,
    AccountsPayableValidationError,
)
from domains.financial.models import (
    AccountsPayable,
    AccountsPayableAttachment,
    AccountsPayablePayment,
    AccountsPayablePaymentAttachment,
)
from domains.financial.repositories import FinancialRepository
from domains.financial.validators import (
    validate_accounts_payable_file_extension,
)
from domains.parameters.models import FinancialTransaction

logger = logging.getLogger(__name__)


class AccountsPayableService:
    """Regras de domínio do módulo 12. Contas a Pagar."""

    VALUE_MAX = Decimal("999999999999.99")
    MONEY_DECIMAL_PLACES = 2
    PERCENT_MAX = Decimal("100.00")
    ZERO = Decimal("0.00")
    ONE_HUNDRED = Decimal("100")
    QUANT = Decimal("0.01")

    EDITABLE_STATUSES = {AccountsPayable.Status.TO_BE_WON}
    SETTLEMENT_STATUSES = {
        AccountsPayable.Status.TO_BE_WON,
        AccountsPayable.Status.EXPIRED,
        AccountsPayable.Status.PARTIAL,
    }

    PERCENT_FIELDS = {
        "discountPercent": "% desconto",
        "penaltyPercent": "% multa",
        "feesPercent": "% juros",
        "chargesPercent": "% encargos",
    }

    @staticmethod
    def _user_or_none(user):
        return user if getattr(user, "is_authenticated", False) else None

    @staticmethod
    def _format_validation_error(exc):
        if hasattr(exc, "message_dict"):
            parts = []
            for field, messages in exc.message_dict.items():
                parts.append(f"{field}: {'; '.join(messages)}")
            return " | ".join(parts)
        return "; ".join(exc.messages)

    @staticmethod
    def _parse_decimal(raw, label):
        if isinstance(raw, Decimal):
            return raw

        text = str(raw).strip()
        if not text:
            raise AccountsPayableValidationError(
                f"Informe um {label} válido."
            )
        if "," in text:
            text = text.replace(".", "").replace(",", ".")
        try:
            return Decimal(text)
        except (InvalidOperation, ValueError):
            raise AccountsPayableValidationError(
                f"Informe um {label} válido."
            )

    @staticmethod
    def normalize_scope(value):
        """Normaliza a competência para o primeiro dia do mês."""
        if value in (None, ""):
            return None
        try:
            return value.replace(day=1)
        except (AttributeError, TypeError):
            raise AccountsPayableValidationError(
                "Informe uma competência válida no formato AAAA-MM."
            )

    @staticmethod
    def parse_money(raw, *, label="valor", required=False):
        """Converte valor monetário pt-BR em ``Decimal`` com duas casas."""
        if raw in (None, "") or (
            isinstance(raw, str) and not raw.strip()
        ):
            if required:
                raise AccountsPayableValidationError(
                    f"Informe o {label}."
                )
            return None

        value = AccountsPayableService._parse_decimal(raw, label)

        if value <= 0:
            raise AccountsPayableValidationError(
                f"O {label} deve ser maior que zero."
            )

        exponent = value.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > AccountsPayableService.MONEY_DECIMAL_PLACES
        ):
            raise AccountsPayableValidationError(
                f"O {label} deve ter no máximo 2 casas decimais."
            )

        if value > AccountsPayableService.VALUE_MAX:
            raise AccountsPayableValidationError(
                f"O {label} deve ter no máximo 12 dígitos inteiros e 2 "
                "decimais."
            )

        return value.quantize(AccountsPayableService.QUANT)

    @staticmethod
    def parse_percent(raw, *, label="percentual"):
        """Converte percentual entre 0,00 e 100,00."""
        if raw in (None, "") or (
            isinstance(raw, str) and not raw.strip()
        ):
            return None

        value = AccountsPayableService._parse_decimal(raw, label)

        if value < 0 or value > AccountsPayableService.PERCENT_MAX:
            raise AccountsPayableValidationError(
                f"O {label} deve estar entre 0 e 100."
            )

        exponent = value.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > AccountsPayableService.MONEY_DECIMAL_PLACES
        ):
            raise AccountsPayableValidationError(
                f"O {label} deve ter no máximo 2 casas decimais."
            )

        return value.quantize(AccountsPayableService.QUANT)

    @staticmethod
    def validate_attachment_files(files, *, required=True):
        """Valida e normaliza a lista de anexos enviados."""
        if files in (None, ""):
            files = []
        elif not isinstance(files, (list, tuple)):
            files = [files]

        files = [file for file in files if file]

        if required and not files:
            raise AccountsPayableValidationError(
                "Anexe ao menos um arquivo do documento."
            )

        for file in files:
            try:
                validate_accounts_payable_file_extension(file)
            except ValidationError as exc:
                raise AccountsPayableValidationError(
                    "; ".join(exc.messages)
                ) from exc

        return files

    @staticmethod
    def _coerce_date(value, label):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        try:
            return date.fromisoformat(str(value))
        except (TypeError, ValueError):
            raise AccountsPayableValidationError(
                f"Informe uma {label} válida."
            )

    @staticmethod
    def calculate_amounts(
        original_value,
        discount_percent=None,
        penalty_percent=None,
        fees_percent=None,
        charges_percent=None,
    ):
        """Calcula os valores derivados e o total da conta a pagar.

        ``totalAmount = originalValue - discountAmount + fineAmount +
        interestAmount + chargesAmount``, com arredondamento
        ``ROUND_HALF_UP`` em duas casas.
        """
        if original_value is None:
            return {
                "originalValue": None,
                "discountAmount": None,
                "fineAmount": None,
                "interestAmount": None,
                "chargesAmount": None,
                "totalAmount": None,
            }

        original = Decimal(original_value).quantize(
            AccountsPayableService.QUANT,
            rounding=ROUND_HALF_UP,
        )

        def amount(percent):
            if percent is None:
                return None
            return (
                original
                * Decimal(percent)
                / AccountsPayableService.ONE_HUNDRED
            ).quantize(
                AccountsPayableService.QUANT,
                rounding=ROUND_HALF_UP,
            )

        discount = amount(discount_percent)
        fine = amount(penalty_percent)
        interest = amount(fees_percent)
        charges = amount(charges_percent)

        total = (
            original
            - (discount or AccountsPayableService.ZERO)
            + (fine or AccountsPayableService.ZERO)
            + (interest or AccountsPayableService.ZERO)
            + (charges or AccountsPayableService.ZERO)
        ).quantize(
            AccountsPayableService.QUANT,
            rounding=ROUND_HALF_UP,
        )

        return {
            "originalValue": original,
            "discountAmount": discount,
            "fineAmount": fine,
            "interestAmount": interest,
            "chargesAmount": charges,
            "totalAmount": total,
        }

    @staticmethod
    def calculate_balance(total_amount, paid_amount):
        """Saldo nunca negativo."""
        if total_amount is None:
            return AccountsPayableService.ZERO
        balance = (
            Decimal(total_amount) - Decimal(paid_amount or 0)
        ).quantize(
            AccountsPayableService.QUANT,
            rounding=ROUND_HALF_UP,
        )
        return max(balance, AccountsPayableService.ZERO)

    @staticmethod
    def compute_status(
        total_amount, paid_amount, due_date, today=None
    ):
        """Pagamentos têm precedência sobre a data de vencimento."""
        today = today or timezone.localdate()
        paid = Decimal(paid_amount or 0)

        if (
            total_amount is not None
            and Decimal(total_amount) > 0
            and paid >= Decimal(total_amount)
        ):
            return AccountsPayable.Status.PAID
        if paid > 0:
            return AccountsPayable.Status.PARTIAL
        if due_date and due_date < today:
            return AccountsPayable.Status.EXPIRED
        return AccountsPayable.Status.TO_BE_WON

    @staticmethod
    def paid_total(accounts_payable_id):
        total = FinancialRepository.get_accounts_payable_payments_total(
            accounts_payable_id
        )
        return Decimal(total or 0)

    @staticmethod
    def available_balance(accounts_payable):
        if accounts_payable is None or accounts_payable.totalAmount is None:
            return AccountsPayableService.ZERO
        if not accounts_payable.pk:
            return AccountsPayableService.calculate_balance(
                accounts_payable.totalAmount, 0
            )
        return AccountsPayableService.calculate_balance(
            accounts_payable.totalAmount,
            AccountsPayableService.paid_total(accounts_payable.pk),
        )

    @staticmethod
    def can_edit(accounts_payable):
        return bool(
            accounts_payable
            and accounts_payable.is_active
            and accounts_payable.status
            in AccountsPayableService.EDITABLE_STATUSES
        )

    @staticmethod
    def can_delete(accounts_payable):
        return bool(
            accounts_payable
            and accounts_payable.status
            in AccountsPayableService.EDITABLE_STATUSES
        )

    @staticmethod
    def can_settle(accounts_payable):
        return bool(
            accounts_payable
            and accounts_payable.is_active
            and accounts_payable.status
            in AccountsPayableService.SETTLEMENT_STATUSES
        )

    @staticmethod
    def _validate_relations(instance):
        if (
            instance.condominium_id
            and instance.chartOfAccounts_id
            and instance.chartOfAccounts.condominium_id
            != instance.condominium_id
        ):
            raise AccountsPayableValidationError(
                "O plano de contas deve pertencer ao condomínio "
                "selecionado."
            )

        if (
            instance.condominium_id
            and instance.cashAccount_id
            and instance.cashAccount.condominium_id
            != instance.condominium_id
        ):
            raise AccountsPayableValidationError(
                "A conta de caixa deve pertencer ao condomínio "
                "selecionado."
            )

        if instance.cashAccount_id and not instance.cashAccount.is_active:
            raise AccountsPayableValidationError(
                "Selecione uma conta de caixa ativa."
            )

        if instance.paymaster_id and not instance.paymaster.is_active:
            raise AccountsPayableValidationError(
                "Selecione uma entidade pagadora ativa."
            )

    @staticmethod
    def _apply_values(instance):
        instance.scope = AccountsPayableService.normalize_scope(
            instance.scope
        )
        original = AccountsPayableService.parse_money(
            instance.originalValue,
            label="valor original",
        )

        percents = {}
        for field, label in AccountsPayableService.PERCENT_FIELDS.items():
            percents[field] = AccountsPayableService.parse_percent(
                getattr(instance, field),
                label=label,
            )

        amounts = AccountsPayableService.calculate_amounts(
            original,
            discount_percent=percents["discountPercent"],
            penalty_percent=percents["penaltyPercent"],
            fees_percent=percents["feesPercent"],
            charges_percent=percents["chargesPercent"],
        )

        instance.originalValue = amounts["originalValue"]
        for field in AccountsPayableService.PERCENT_FIELDS:
            setattr(instance, field, percents[field])
        instance.discountAmount = amounts["discountAmount"]
        instance.fineAmount = amounts["fineAmount"]
        instance.interestAmount = amounts["interestAmount"]
        instance.chargesAmount = amounts["chargesAmount"]
        instance.totalAmount = amounts["totalAmount"]

    @staticmethod
    def _sync_locked(instance, actor):
        """Recalcula saldo e status da linha já bloqueada e persiste."""
        paid = AccountsPayableService.paid_total(instance.pk)
        instance.balance = AccountsPayableService.calculate_balance(
            instance.totalAmount, paid
        )
        instance.status = AccountsPayableService.compute_status(
            instance.totalAmount,
            paid,
            instance.dueDate,
        )
        instance.errorStatus = ""
        instance.updated_by = actor
        instance.save(
            update_fields=[
                "balance",
                "status",
                "errorStatus",
                "updated_by",
                "updated_at",
            ]
        )
        return instance

    @staticmethod
    @transaction.atomic
    def save_instance(instance, user=None, is_new=False):
        """Cria ou edita uma conta a pagar aplicando as regras de domínio."""
        if instance is None:
            raise AccountsPayableValidationError(
                "Conta a pagar não encontrada."
            )

        actor = AccountsPayableService._user_or_none(user)

        if is_new:
            instance.pk = None
            instance.recordDate = timezone.localdate()
            instance.created_by = actor
            instance.updated_by = actor
        else:
            try:
                locked = FinancialRepository.get_accounts_payable_for_update(
                    instance.pk
                )
            except AccountsPayable.DoesNotExist:
                raise AccountsPayableValidationError(
                    "Conta a pagar não encontrada."
                )

            if not AccountsPayableService.can_edit(locked):
                reason = (
                    "inativa" if not locked.is_active else "bloqueada pelo "
                    f"status '{locked.get_status_display()}'"
                )
                raise AccountsPayableTransitionError(
                    "Somente contas a pagar ativas em 'A vencer' podem ser "
                    f"editadas. Conta {reason}."
                )

            instance.recordDate = locked.recordDate
            instance.created_by_id = locked.created_by_id
            instance.status = locked.status
            instance.balance = locked.balance
            instance.updated_by = actor

        AccountsPayableService._validate_relations(instance)
        AccountsPayableService._apply_values(instance)

        paid = (
            AccountsPayableService.paid_total(instance.pk)
            if instance.pk
            else AccountsPayableService.ZERO
        )
        if (
            paid > 0
            and instance.totalAmount is not None
            and paid > instance.totalAmount
        ):
            raise AccountsPayableValidationError(
                "O valor total não pode ser menor que o total já pago "
                f"de R$ {paid:.2f}."
            )
        if paid > 0 and instance.totalAmount is None:
            raise AccountsPayableValidationError(
                "A conta a pagar possui pagamentos e exige um valor total."
            )
        instance.balance = AccountsPayableService.calculate_balance(
            instance.totalAmount, paid
        )
        instance.status = AccountsPayableService.compute_status(
            instance.totalAmount,
            paid,
            instance.dueDate,
        )
        instance.errorStatus = ""

        try:
            instance.full_clean()
            instance.save()
        except ValidationError as exc:
            raise AccountsPayableValidationError(
                AccountsPayableService._format_validation_error(exc)
            ) from exc
        except IntegrityError as exc:
            raise AccountsPayableValidationError(
                "Não foi possível salvar a conta a pagar. Verifique a "
                "unicidade de condomínio, entidade, título, data de "
                "registro, vencimento e competência."
            ) from exc

        logger.info(
            "accounts_payable_saved",
            extra={
                "accounts_payable_id": instance.pk,
                "condominium_id": instance.condominium_id,
                "status": instance.status,
                "operation": "create" if is_new else "update",
                "user_id": getattr(actor, "pk", None),
            },
        )
        return instance

    @staticmethod
    def _assert_deletable(locked):
        if not AccountsPayableService.can_delete(locked):
            raise AccountsPayableTransitionError(
                "Somente contas a pagar com status 'A vencer' podem ser "
                f"excluídas. Status atual: '{locked.get_status_display()}'."
            )
        if locked.payments.exists():
            raise AccountsPayableTransitionError(
                "A conta a pagar possui pagamentos registrados e não pode "
                "ser excluída."
            )

    @staticmethod
    def _delete_attachments(accounts_payable):
        """Remove os anexos do registro antes da exclusão da conta."""
        for attachment in accounts_payable.attachments.all():
            attachment.file.delete(save=False)
            attachment.delete()

    @staticmethod
    @transaction.atomic
    def delete_instance(instance, user=None):
        if instance is None:
            raise AccountsPayableValidationError(
                "Conta a pagar não encontrada."
            )

        try:
            locked = FinancialRepository.get_accounts_payable_for_update(
                instance.pk
            )
        except AccountsPayable.DoesNotExist:
            raise AccountsPayableValidationError(
                "Conta a pagar não encontrada."
            )

        AccountsPayableService._assert_deletable(locked)

        accounts_payable_id = locked.pk
        AccountsPayableService._delete_attachments(locked)
        locked.delete()

        logger.info(
            "accounts_payable_deleted",
            extra={
                "accounts_payable_id": accounts_payable_id,
                "user_id": getattr(
                    AccountsPayableService._user_or_none(user), "pk", None
                ),
            },
        )

    @staticmethod
    @transaction.atomic
    def recalculate(accounts_payable, user=None):
        """Recalcula saldo e status após alterações de pagamentos."""
        accounts_payable_id = getattr(
            accounts_payable, "pk", accounts_payable
        )
        try:
            locked = FinancialRepository.get_accounts_payable_for_update(
                accounts_payable_id
            )
        except AccountsPayable.DoesNotExist:
            raise AccountsPayableValidationError(
                "Conta a pagar não encontrada."
            )

        actor = AccountsPayableService._user_or_none(user)
        return AccountsPayableService._sync_locked(locked, actor)

    @staticmethod
    def _resolve_accounts_payable(accounts_payable):
        accounts_payable_id = getattr(
            accounts_payable, "pk", accounts_payable
        )
        try:
            return FinancialRepository.get_accounts_payable_for_update(
                accounts_payable_id
            )
        except AccountsPayable.DoesNotExist:
            raise AccountsPayableValidationError(
                "Conta a pagar não encontrada."
            )

    @staticmethod
    def _resolve_financial_transaction(financial_transaction):
        transaction_id = getattr(
            financial_transaction, "pk", financial_transaction
        )
        instance = FinancialTransaction.objects.filter(
            pk=transaction_id,
            is_active=True,
        ).first()
        if instance is None:
            raise AccountsPayableValidationError(
                "Selecione uma operação financeira ativa."
            )
        return instance

    @staticmethod
    def _assert_settleable(locked):
        if not locked.is_active:
            raise AccountsPayableTransitionError(
                "A conta a pagar está inativa e não aceita movimentações."
            )
        if locked.status == AccountsPayable.Status.PAID:
            raise AccountsPayableTransitionError(
                "A conta a pagar já está paga e não aceita movimentações."
            )
        if locked.status not in AccountsPayableService.SETTLEMENT_STATUSES:
            raise AccountsPayableTransitionError(
                "A conta a pagar não está elegível para movimentação. "
                f"Status atual: '{locked.get_status_display()}'."
            )

    @staticmethod
    @transaction.atomic
    def register_payment(
        accounts_payable,
        financial_transaction,
        credit_date,
        amount_credit,
        files=None,
        user=None,
    ):
        """Registra um pagamento e atualiza saldo/status da conta."""
        locked = AccountsPayableService._resolve_accounts_payable(
            accounts_payable
        )
        AccountsPayableService._assert_settleable(locked)

        amount = AccountsPayableService.parse_money(
            amount_credit,
            label="valor do pagamento",
            required=True,
        )
        credit_day = AccountsPayableService._coerce_date(
            credit_date, "data do pagamento"
        )
        operation = AccountsPayableService._resolve_financial_transaction(
            financial_transaction
        )
        attachments = AccountsPayableService.validate_attachment_files(
            files,
            required=True,
        )

        if locked.totalAmount is None:
            raise AccountsPayableValidationError(
                "A conta a pagar não possui valor total para receber "
                "pagamentos."
            )

        available = AccountsPayableService.available_balance(locked)
        if amount > available:
            raise AccountsPayableValidationError(
                "O valor do pagamento excede o saldo disponível de "
                f"R$ {available:.2f}."
            )

        actor = AccountsPayableService._user_or_none(user)
        payment = AccountsPayablePayment.objects.create(
            accountsPayable=locked,
            financialTransaction=operation,
            creditDate=credit_day,
            amountCredit=amount,
            created_by=actor,
            updated_by=actor,
        )
        for uploaded in attachments:
            AccountsPayablePaymentAttachment.objects.create(
                accountsPayablePayment=payment,
                file=uploaded,
                created_by=actor,
            )

        AccountsPayableService._sync_locked(locked, actor)

        logger.info(
            "accounts_payable_payment_registered",
            extra={
                "accounts_payable_id": locked.pk,
                "payment_id": payment.pk,
                "amount": str(amount),
                "user_id": getattr(actor, "pk", None),
            },
        )
        return payment

    @staticmethod
    def update_accounts_payable(accounts_payable_ids, user=None):
        """Ação 'Atualizar Contas a Pagar' com savepoint e sucesso parcial."""
        results = []
        actor = AccountsPayableService._user_or_none(user)

        for accounts_payable_id in accounts_payable_ids:
            try:
                with transaction.atomic():
                    locked = (
                        FinancialRepository
                        .get_accounts_payable_for_update(
                            accounts_payable_id
                        )
                    )
                    AccountsPayableService._assert_settleable(locked)
                    AccountsPayableService._sync_locked(locked, actor)

                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": True,
                        "reason": "",
                    }
                )
            except AccountsPayable.DoesNotExist:
                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": False,
                        "reason": "Conta a pagar não encontrada.",
                    }
                )
            except AccountsPayableError as exc:
                reason = str(exc)
                FinancialRepository.set_accounts_payable_error_status(
                    accounts_payable_id, reason
                )
                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": False,
                        "reason": reason,
                    }
                )
            except Exception:
                reason = "Erro ao atualizar a conta a pagar."
                FinancialRepository.set_accounts_payable_error_status(
                    accounts_payable_id, reason
                )
                logger.exception(
                    "accounts_payable_update_failed",
                    extra={"accounts_payable_id": accounts_payable_id},
                )
                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": False,
                        "reason": reason,
                    }
                )

        return results

    @staticmethod
    def delete_many(accounts_payable_ids, user=None):
        """Exclui contas a pagar em lote com savepoint e relatório por item."""
        results = []

        for accounts_payable_id in accounts_payable_ids:
            try:
                with transaction.atomic():
                    locked = (
                        FinancialRepository
                        .get_accounts_payable_for_update(
                            accounts_payable_id
                        )
                    )
                    AccountsPayableService._assert_deletable(locked)
                    AccountsPayableService._delete_attachments(locked)
                    locked.delete()

                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": True,
                        "reason": "",
                    }
                )
            except AccountsPayable.DoesNotExist:
                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": False,
                        "reason": "Conta a pagar não encontrada.",
                    }
                )
            except AccountsPayableError as exc:
                reason = str(exc)
                FinancialRepository.set_accounts_payable_error_status(
                    accounts_payable_id, reason
                )
                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": False,
                        "reason": reason,
                    }
                )
            except Exception:
                reason = "Erro ao excluir a conta a pagar."
                FinancialRepository.set_accounts_payable_error_status(
                    accounts_payable_id, reason
                )
                logger.exception(
                    "accounts_payable_delete_failed",
                    extra={"accounts_payable_id": accounts_payable_id},
                )
                results.append(
                    {
                        "id": accounts_payable_id,
                        "success": False,
                        "reason": reason,
                    }
                )

        return results
