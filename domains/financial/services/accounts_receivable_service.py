import logging
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from domains.financial.exceptions import (
    AccountsReceivableError,
    AccountsReceivableTransitionError,
    AccountsReceivableValidationError,
)
from domains.financial.models import (
    AccountsReceivable,
    AccountsReceivableAttachment,
    AccountsReceivableReceipt,
    AccountsReceivableReceiptAttachment,
    Collection,
)
from domains.financial.repositories import FinancialRepository
from domains.financial.validators import (
    validate_accounts_receivable_file_extension,
    validate_accounts_receivable_file_size,
)
from domains.parameters.models import FinancialTransaction

logger = logging.getLogger(__name__)


class AccountsReceivableService:
    """Regras de domínio do módulo 13. Contas a Receber."""

    VALUE_MAX = Decimal("999999999999.99")
    MONEY_DECIMAL_PLACES = 2
    PERCENT_MAX = Decimal("100.00")
    ZERO = Decimal("0.00")
    ONE_HUNDRED = Decimal("100")
    QUANT = Decimal("0.01")

    EDITABLE_STATUSES = {AccountsReceivable.Status.TO_BE_WON}
    UPDATABLE_STATUSES = {AccountsReceivable.Status.TO_BE_WON}
    SETTLEMENT_STATUSES = {
        AccountsReceivable.Status.TO_BE_WON,
        AccountsReceivable.Status.EXPIRED,
        AccountsReceivable.Status.PARTIAL,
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
            raise AccountsReceivableValidationError(
                f"Informe um {label} válido."
            )
        if "," in text:
            text = text.replace(".", "").replace(",", ".")
        try:
            return Decimal(text)
        except (InvalidOperation, ValueError):
            raise AccountsReceivableValidationError(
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
            raise AccountsReceivableValidationError(
                "Informe uma competência válida no formato AAAA-MM."
            )

    @staticmethod
    def parse_money(raw, *, label="valor", required=False):
        """Converte valor monetário pt-BR em ``Decimal`` com duas casas."""
        if raw in (None, "") or (
            isinstance(raw, str) and not raw.strip()
        ):
            if required:
                raise AccountsReceivableValidationError(
                    f"Informe o {label}."
                )
            return None

        value = AccountsReceivableService._parse_decimal(raw, label)

        if value <= 0:
            raise AccountsReceivableValidationError(
                f"O {label} deve ser maior que zero."
            )

        exponent = value.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > AccountsReceivableService.MONEY_DECIMAL_PLACES
        ):
            raise AccountsReceivableValidationError(
                f"O {label} deve ter no máximo 2 casas decimais."
            )

        if value > AccountsReceivableService.VALUE_MAX:
            raise AccountsReceivableValidationError(
                f"O {label} deve ter no máximo 12 dígitos inteiros e 2 "
                "decimais."
            )

        return value.quantize(AccountsReceivableService.QUANT)

    @staticmethod
    def parse_percent(raw, *, label="percentual"):
        """Converte percentual entre 0,00 e 100,00."""
        if raw in (None, "") or (
            isinstance(raw, str) and not raw.strip()
        ):
            return None

        value = AccountsReceivableService._parse_decimal(raw, label)

        if value < 0 or value > AccountsReceivableService.PERCENT_MAX:
            raise AccountsReceivableValidationError(
                f"O {label} deve estar entre 0 e 100."
            )

        exponent = value.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > AccountsReceivableService.MONEY_DECIMAL_PLACES
        ):
            raise AccountsReceivableValidationError(
                f"O {label} deve ter no máximo 2 casas decimais."
            )

        return value.quantize(AccountsReceivableService.QUANT)

    @staticmethod
    def validate_attachment_files(files, *, required=False):
        """Valida e normaliza a lista de anexos enviados."""
        if files in (None, ""):
            files = []
        elif not isinstance(files, (list, tuple)):
            files = [files]

        files = [file for file in files if file]

        if required and not files:
            raise AccountsReceivableValidationError(
                "Anexe ao menos um arquivo do documento."
            )

        for file in files:
            try:
                validate_accounts_receivable_file_extension(file)
                validate_accounts_receivable_file_size(file)
            except ValidationError as exc:
                raise AccountsReceivableValidationError(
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
            raise AccountsReceivableValidationError(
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
        """Calcula os valores derivados e o total da conta a receber.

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
            AccountsReceivableService.QUANT,
            rounding=ROUND_HALF_UP,
        )

        def amount(percent):
            if percent is None:
                return None
            return (
                original
                * Decimal(percent)
                / AccountsReceivableService.ONE_HUNDRED
            ).quantize(
                AccountsReceivableService.QUANT,
                rounding=ROUND_HALF_UP,
            )

        discount = amount(discount_percent)
        fine = amount(penalty_percent)
        interest = amount(fees_percent)
        charges = amount(charges_percent)

        total = (
            original
            - (discount or AccountsReceivableService.ZERO)
            + (fine or AccountsReceivableService.ZERO)
            + (interest or AccountsReceivableService.ZERO)
            + (charges or AccountsReceivableService.ZERO)
        ).quantize(
            AccountsReceivableService.QUANT,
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
    def calculate_balance(total_amount, received_amount):
        """Saldo nunca negativo."""
        if total_amount is None:
            return AccountsReceivableService.ZERO
        balance = (
            Decimal(total_amount) - Decimal(received_amount or 0)
        ).quantize(
            AccountsReceivableService.QUANT,
            rounding=ROUND_HALF_UP,
        )
        return max(balance, AccountsReceivableService.ZERO)

    @staticmethod
    def compute_status(
        total_amount, received_amount, due_date, today=None
    ):
        """Recebimentos têm precedência sobre a data de vencimento."""
        today = today or timezone.localdate()
        received = Decimal(received_amount or 0)

        if (
            total_amount is not None
            and Decimal(total_amount) > 0
            and received >= Decimal(total_amount)
        ):
            return AccountsReceivable.Status.RECEIVED
        if received > 0:
            return AccountsReceivable.Status.PARTIAL
        if due_date and due_date < today:
            return AccountsReceivable.Status.EXPIRED
        return AccountsReceivable.Status.TO_BE_WON

    @staticmethod
    def received_total(accounts_receivable_id):
        total = FinancialRepository.get_accounts_receivable_receipts_total(
            accounts_receivable_id
        )
        return Decimal(total or 0)

    @staticmethod
    def available_balance(accounts_receivable):
        if (
            accounts_receivable is None
            or accounts_receivable.totalAmount is None
        ):
            return AccountsReceivableService.ZERO
        if not accounts_receivable.pk:
            return AccountsReceivableService.calculate_balance(
                accounts_receivable.totalAmount, 0
            )
        return AccountsReceivableService.calculate_balance(
            accounts_receivable.totalAmount,
            AccountsReceivableService.received_total(
                accounts_receivable.pk
            ),
        )

    @staticmethod
    def can_edit(accounts_receivable):
        return bool(
            accounts_receivable
            and accounts_receivable.is_active
            and accounts_receivable.status
            in AccountsReceivableService.EDITABLE_STATUSES
        )

    @staticmethod
    def can_delete(accounts_receivable):
        return bool(
            accounts_receivable
            and accounts_receivable.status
            in AccountsReceivableService.EDITABLE_STATUSES
        )

    @staticmethod
    def can_update(accounts_receivable):
        return bool(
            accounts_receivable
            and accounts_receivable.is_active
            and accounts_receivable.status
            in AccountsReceivableService.UPDATABLE_STATUSES
        )

    @staticmethod
    def can_settle(accounts_receivable):
        return bool(
            accounts_receivable
            and accounts_receivable.is_active
            and accounts_receivable.status
            in AccountsReceivableService.SETTLEMENT_STATUSES
        )

    @staticmethod
    def _assert_composition_editable(accounts_receivable):
        if not accounts_receivable or not accounts_receivable.pk:
            return
        try:
            locked = AccountsReceivable.objects.get(
                pk=accounts_receivable.pk
            )
        except AccountsReceivable.DoesNotExist:
            raise AccountsReceivableValidationError(
                "Conta a receber não encontrada."
            )
        if not AccountsReceivableService.can_edit(locked):
            reason = (
                "inativa"
                if not locked.is_active
                else "bloqueada pelo status "
                f"'{locked.get_status_display()}'"
            )
            raise AccountsReceivableTransitionError(
                "Somente contas a receber ativas em 'A vencer' podem ter a "
                f"composição editada. Conta {reason}."
            )

    @staticmethod
    def _validate_collection_selection(
        accounts_receivable, collections, condominium=None
    ):
        collections = list(collections or [])
        if not collections:
            return []

        if condominium is not None:
            condominium_id = getattr(condominium, "pk", condominium)
        else:
            condominium_id = getattr(
                accounts_receivable, "condominium_id", None
            )

        owner_id = getattr(accounts_receivable, "pk", None)
        incompatible = []
        linked_to_other = []

        for collection in collections:
            if (
                condominium_id
                and collection.condominium.condominium_id
                != condominium_id
            ):
                incompatible.append(collection.pk)
            if (
                collection.accountsReceivable_id
                and collection.accountsReceivable_id != owner_id
            ):
                linked_to_other.append(collection.pk)

        if incompatible:
            ids = ", ".join(str(pk) for pk in incompatible)
            raise AccountsReceivableValidationError(
                "As cobranças selecionadas devem pertencer ao mesmo "
                "condomínio da conta a receber. "
                f"IDs incompatíveis: {ids}."
            )
        if linked_to_other:
            ids = ", ".join(str(pk) for pk in linked_to_other)
            raise AccountsReceivableTransitionError(
                "As cobranças selecionadas já estão vinculadas a outra "
                f"conta a receber. IDs: {ids}."
            )
        return collections

    @staticmethod
    def validate_collection_selection(
        accounts_receivable, collections, condominium=None
    ):
        """Revalida a seleção de cobranças antes da persistência."""
        AccountsReceivableService._assert_composition_editable(
            accounts_receivable
        )
        return AccountsReceivableService._validate_collection_selection(
            accounts_receivable,
            collections,
            condominium=condominium,
        )

    @staticmethod
    @transaction.atomic
    def sync_collections(
        accounts_receivable, collection_ids, user=None, is_new=False
    ):
        """Sincroniza os vínculos da conta com as cobranças selecionadas.

        Apenas a relação é alterada; cobranças removidas da seleção são
        desassociadas, nunca excluídas.
        """
        ids = []
        for value in collection_ids or []:
            value = getattr(value, "pk", value)
            try:
                value = int(value)
            except (TypeError, ValueError):
                raise AccountsReceivableValidationError(
                    "Informe cobranças válidas para associação."
                )
            if value not in ids:
                ids.append(value)

        accounts_receivable_id = getattr(
            accounts_receivable, "pk", accounts_receivable
        )
        try:
            locked = FinancialRepository.get_accounts_receivable_for_update(
                accounts_receivable_id
            )
        except AccountsReceivable.DoesNotExist:
            raise AccountsReceivableValidationError(
                "Conta a receber não encontrada."
            )

        if not is_new and not AccountsReceivableService.can_edit(locked):
            reason = (
                "inativa"
                if not locked.is_active
                else "bloqueada pelo status "
                f"'{locked.get_status_display()}'"
            )
            raise AccountsReceivableTransitionError(
                "Somente contas a receber ativas em 'A vencer' podem ter a "
                f"composição editada. Conta {reason}."
            )

        collections = {
            collection.pk: collection
            for collection in Collection.objects.select_for_update()
            .select_related("condominium")
            .filter(pk__in=ids)
        }
        missing = [pk for pk in ids if pk not in collections]
        if missing:
            ids_text = ", ".join(str(pk) for pk in missing)
            raise AccountsReceivableValidationError(
                f"Cobrança(s) não encontrada(s): {ids_text}."
            )

        selected = [collections[pk] for pk in ids]
        AccountsReceivableService._validate_collection_selection(
            locked, selected
        )

        actor = AccountsReceivableService._user_or_none(user)

        to_unlink = (
            Collection.objects.select_for_update()
            .filter(accountsReceivable_id=locked.pk)
            .exclude(pk__in=ids)
        )
        for collection in to_unlink:
            collection.accountsReceivable = None
            collection.updated_by = actor
            collection.save(
                update_fields=[
                    "accountsReceivable",
                    "updated_by",
                    "updated_at",
                ]
            )

        for collection in selected:
            if collection.accountsReceivable_id == locked.pk:
                continue
            collection.accountsReceivable = locked
            collection.updated_by = actor
            collection.save(
                update_fields=[
                    "accountsReceivable",
                    "updated_by",
                    "updated_at",
                ]
            )

        logger.info(
            "accounts_receivable_collections_synced",
            extra={
                "accounts_receivable_id": locked.pk,
                "collection_ids": ids,
                "user_id": getattr(actor, "pk", None),
            },
        )
        return selected

    @staticmethod
    def _validate_relations(instance):
        if (
            instance.condominium_id
            and instance.chartOfAccounts_id
            and instance.chartOfAccounts.condominium_id
            != instance.condominium_id
        ):
            raise AccountsReceivableValidationError(
                "O plano de contas deve pertencer ao condomínio "
                "selecionado."
            )

        if (
            instance.condominium_id
            and instance.cashAccount_id
            and instance.cashAccount.condominium_id
            != instance.condominium_id
        ):
            raise AccountsReceivableValidationError(
                "A conta de caixa deve pertencer ao condomínio "
                "selecionado."
            )

        if instance.cashAccount_id and not instance.cashAccount.is_active:
            raise AccountsReceivableValidationError(
                "Selecione uma conta de caixa ativa."
            )

        if instance.paymaster_id and not instance.paymaster.is_active:
            raise AccountsReceivableValidationError(
                "Selecione uma entidade pagadora ativa."
            )

    @staticmethod
    def _apply_values(instance):
        instance.scope = AccountsReceivableService.normalize_scope(
            instance.scope
        )
        original = AccountsReceivableService.parse_money(
            instance.originalValue,
            label="valor original",
        )

        percents = {}
        for field, label in AccountsReceivableService.PERCENT_FIELDS.items():
            percents[field] = AccountsReceivableService.parse_percent(
                getattr(instance, field),
                label=label,
            )

        amounts = AccountsReceivableService.calculate_amounts(
            original,
            discount_percent=percents["discountPercent"],
            penalty_percent=percents["penaltyPercent"],
            fees_percent=percents["feesPercent"],
            charges_percent=percents["chargesPercent"],
        )

        instance.originalValue = amounts["originalValue"]
        for field in AccountsReceivableService.PERCENT_FIELDS:
            setattr(instance, field, percents[field])
        instance.discountAmount = amounts["discountAmount"]
        instance.fineAmount = amounts["fineAmount"]
        instance.interestAmount = amounts["interestAmount"]
        instance.chargesAmount = amounts["chargesAmount"]
        instance.totalAmount = amounts["totalAmount"]

    @staticmethod
    def _sync_locked(instance, actor):
        """Recalcula saldo e status da linha já bloqueada e persiste."""
        received = AccountsReceivableService.received_total(instance.pk)
        instance.balance = AccountsReceivableService.calculate_balance(
            instance.totalAmount, received
        )
        instance.status = AccountsReceivableService.compute_status(
            instance.totalAmount,
            received,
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
        """Cria ou edita uma conta a receber aplicando as regras de domínio."""
        if instance is None:
            raise AccountsReceivableValidationError(
                "Conta a receber não encontrada."
            )

        actor = AccountsReceivableService._user_or_none(user)

        if is_new:
            instance.pk = None
            instance.receivedDate = timezone.localdate()
            instance.created_by = actor
            instance.updated_by = actor
        else:
            try:
                locked = (
                    FinancialRepository
                    .get_accounts_receivable_for_update(instance.pk)
                )
            except AccountsReceivable.DoesNotExist:
                raise AccountsReceivableValidationError(
                    "Conta a receber não encontrada."
                )

            if not AccountsReceivableService.can_edit(locked):
                reason = (
                    "inativa" if not locked.is_active else "bloqueada pelo "
                    f"status '{locked.get_status_display()}'"
                )
                raise AccountsReceivableTransitionError(
                    "Somente contas a receber ativas em 'A vencer' podem ser "
                    f"editadas. Conta {reason}."
                )

            instance.receivedDate = locked.receivedDate
            instance.created_by_id = locked.created_by_id
            instance.status = locked.status
            instance.balance = locked.balance
            instance.updated_by = actor

        AccountsReceivableService._validate_relations(instance)
        AccountsReceivableService._apply_values(instance)

        received = (
            AccountsReceivableService.received_total(instance.pk)
            if instance.pk
            else AccountsReceivableService.ZERO
        )
        if (
            received > 0
            and instance.totalAmount is not None
            and received > instance.totalAmount
        ):
            raise AccountsReceivableValidationError(
                "O valor total não pode ser menor que o total já recebido "
                f"de R$ {received:.2f}."
            )
        if received > 0 and instance.totalAmount is None:
            raise AccountsReceivableValidationError(
                "A conta a receber possui recebimentos e exige um valor "
                "total."
            )
        instance.balance = AccountsReceivableService.calculate_balance(
            instance.totalAmount, received
        )
        instance.status = AccountsReceivableService.compute_status(
            instance.totalAmount,
            received,
            instance.dueDate,
        )
        instance.errorStatus = ""

        try:
            instance.full_clean()
            instance.save()
        except ValidationError as exc:
            raise AccountsReceivableValidationError(
                AccountsReceivableService._format_validation_error(exc)
            ) from exc
        except IntegrityError as exc:
            raise AccountsReceivableValidationError(
                "Não foi possível salvar a conta a receber. Verifique a "
                "unicidade de condomínio, entidade, título, data de "
                "registro, vencimento e competência."
            ) from exc

        logger.info(
            "accounts_receivable_saved",
            extra={
                "accounts_receivable_id": instance.pk,
                "condominium_id": instance.condominium_id,
                "status": instance.status,
                "operation": "create" if is_new else "update",
                "user_id": getattr(actor, "pk", None),
            },
        )
        return instance

    @staticmethod
    def _assert_deletable(locked):
        if not AccountsReceivableService.can_delete(locked):
            raise AccountsReceivableTransitionError(
                "Somente contas a receber com status 'A vencer' podem ser "
                f"excluídas. Status atual: '{locked.get_status_display()}'."
            )
        if locked.receipts.exists():
            raise AccountsReceivableTransitionError(
                "A conta a receber possui recebimentos registrados e não "
                "pode ser excluída."
            )
        if locked.collections.exists():
            raise AccountsReceivableTransitionError(
                "A conta a receber possui cobranças vinculadas e não pode "
                "ser excluída."
            )

    @staticmethod
    def _delete_attachments(accounts_receivable):
        """Remove os anexos do registro antes da exclusão da conta."""
        for attachment in accounts_receivable.attachments.all():
            attachment.file.delete(save=False)
            attachment.delete()

    @staticmethod
    @transaction.atomic
    def delete_instance(instance, user=None):
        if instance is None:
            raise AccountsReceivableValidationError(
                "Conta a receber não encontrada."
            )

        try:
            locked = (
                FinancialRepository
                .get_accounts_receivable_for_update(instance.pk)
            )
        except AccountsReceivable.DoesNotExist:
            raise AccountsReceivableValidationError(
                "Conta a receber não encontrada."
            )

        AccountsReceivableService._assert_deletable(locked)

        accounts_receivable_id = locked.pk
        AccountsReceivableService._delete_attachments(locked)
        locked.delete()

        logger.info(
            "accounts_receivable_deleted",
            extra={
                "accounts_receivable_id": accounts_receivable_id,
                "user_id": getattr(
                    AccountsReceivableService._user_or_none(user), "pk", None
                ),
            },
        )

    @staticmethod
    @transaction.atomic
    def recalculate(accounts_receivable, user=None):
        """Recalcula saldo e status após alterações de recebimentos."""
        accounts_receivable_id = getattr(
            accounts_receivable, "pk", accounts_receivable
        )
        try:
            locked = (
                FinancialRepository
                .get_accounts_receivable_for_update(
                    accounts_receivable_id
                )
            )
        except AccountsReceivable.DoesNotExist:
            raise AccountsReceivableValidationError(
                "Conta a receber não encontrada."
            )

        actor = AccountsReceivableService._user_or_none(user)
        return AccountsReceivableService._sync_locked(locked, actor)

    @staticmethod
    def _resolve_accounts_receivable(accounts_receivable):
        accounts_receivable_id = getattr(
            accounts_receivable, "pk", accounts_receivable
        )
        try:
            return (
                FinancialRepository
                .get_accounts_receivable_for_update(
                    accounts_receivable_id
                )
            )
        except AccountsReceivable.DoesNotExist:
            raise AccountsReceivableValidationError(
                "Conta a receber não encontrada."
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
            raise AccountsReceivableValidationError(
                "Selecione uma operação financeira ativa."
            )
        return instance

    @staticmethod
    def _assert_settleable(locked):
        if not locked.is_active:
            raise AccountsReceivableTransitionError(
                "A conta a receber está inativa e não aceita movimentações."
            )
        if locked.status == AccountsReceivable.Status.RECEIVED:
            raise AccountsReceivableTransitionError(
                "A conta a receber já está recebida e não aceita "
                "movimentações."
            )
        if (
            locked.status
            not in AccountsReceivableService.SETTLEMENT_STATUSES
        ):
            raise AccountsReceivableTransitionError(
                "A conta a receber não está elegível para movimentação. "
                f"Status atual: '{locked.get_status_display()}'."
            )

    @staticmethod
    def _assert_updatable(locked):
        if not AccountsReceivableService.can_update(locked):
            reason = (
                "inativa" if not locked.is_active else "bloqueada pelo "
                f"status '{locked.get_status_display()}'"
            )
            raise AccountsReceivableTransitionError(
                "Somente contas a receber ativas em 'A vencer' podem ser "
                f"atualizadas. Conta {reason}."
            )

    @staticmethod
    @transaction.atomic
    def register_receipt(
        accounts_receivable,
        financial_transaction,
        credit_date,
        amount_credit,
        files=None,
        user=None,
    ):
        """Registra um recebimento e atualiza saldo/status da conta."""
        locked = AccountsReceivableService._resolve_accounts_receivable(
            accounts_receivable
        )
        AccountsReceivableService._assert_settleable(locked)

        amount = AccountsReceivableService.parse_money(
            amount_credit,
            label="valor do recebimento",
            required=True,
        )
        credit_day = AccountsReceivableService._coerce_date(
            credit_date, "data do recebimento"
        )
        operation = (
            AccountsReceivableService._resolve_financial_transaction(
                financial_transaction
            )
        )
        attachments = (
            AccountsReceivableService.validate_attachment_files(
                files,
                required=False,
            )
        )

        if locked.totalAmount is None:
            raise AccountsReceivableValidationError(
                "A conta a receber não possui valor total para receber "
                "movimentações."
            )

        available = AccountsReceivableService.available_balance(locked)
        if amount > available:
            raise AccountsReceivableValidationError(
                "O valor do recebimento excede o saldo disponível de "
                f"R$ {available:.2f}."
            )

        actor = AccountsReceivableService._user_or_none(user)
        receipt = AccountsReceivableReceipt.objects.create(
            accountsReceivable=locked,
            financialTransaction=operation,
            creditDate=credit_day,
            amountCredit=amount,
            created_by=actor,
            updated_by=actor,
        )
        for uploaded in attachments:
            AccountsReceivableReceiptAttachment.objects.create(
                accountsReceivableReceipt=receipt,
                file=uploaded,
                created_by=actor,
            )

        AccountsReceivableService._sync_locked(locked, actor)

        logger.info(
            "accounts_receivable_receipt_registered",
            extra={
                "accounts_receivable_id": locked.pk,
                "receipt_id": receipt.pk,
                "amount": str(amount),
                "user_id": getattr(actor, "pk", None),
            },
        )
        return receipt

    @staticmethod
    def update_accounts_receivable(accounts_receivable_ids, user=None):
        """Ação 'Atualizar Contas a Receber' com sucesso parcial."""
        results = []
        actor = AccountsReceivableService._user_or_none(user)

        for accounts_receivable_id in accounts_receivable_ids:
            try:
                with transaction.atomic():
                    locked = (
                        FinancialRepository
                        .get_accounts_receivable_for_update(
                            accounts_receivable_id
                        )
                    )
                    AccountsReceivableService._assert_updatable(locked)
                    AccountsReceivableService._sync_locked(locked, actor)

                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": True,
                        "reason": "",
                    }
                )
            except AccountsReceivable.DoesNotExist:
                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": False,
                        "reason": "Conta a receber não encontrada.",
                    }
                )
            except AccountsReceivableError as exc:
                reason = str(exc)
                FinancialRepository.set_accounts_receivable_error_status(
                    accounts_receivable_id, reason
                )
                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": False,
                        "reason": reason,
                    }
                )
            except Exception:
                reason = "Erro ao atualizar a conta a receber."
                FinancialRepository.set_accounts_receivable_error_status(
                    accounts_receivable_id, reason
                )
                logger.exception(
                    "accounts_receivable_update_failed",
                    extra={
                        "accounts_receivable_id": accounts_receivable_id
                    },
                )
                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": False,
                        "reason": reason,
                    }
                )

        return results

    @staticmethod
    def delete_many(accounts_receivable_ids, user=None):
        """Exclui contas a receber em lote com relatório por item."""
        results = []

        for accounts_receivable_id in accounts_receivable_ids:
            try:
                with transaction.atomic():
                    locked = (
                        FinancialRepository
                        .get_accounts_receivable_for_update(
                            accounts_receivable_id
                        )
                    )
                    AccountsReceivableService._assert_deletable(locked)
                    AccountsReceivableService._delete_attachments(locked)
                    locked.delete()

                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": True,
                        "reason": "",
                    }
                )
            except AccountsReceivable.DoesNotExist:
                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": False,
                        "reason": "Conta a receber não encontrada.",
                    }
                )
            except AccountsReceivableError as exc:
                reason = str(exc)
                FinancialRepository.set_accounts_receivable_error_status(
                    accounts_receivable_id, reason
                )
                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": False,
                        "reason": reason,
                    }
                )
            except Exception:
                reason = "Erro ao excluir a conta a receber."
                FinancialRepository.set_accounts_receivable_error_status(
                    accounts_receivable_id, reason
                )
                logger.exception(
                    "accounts_receivable_delete_failed",
                    extra={
                        "accounts_receivable_id": accounts_receivable_id
                    },
                )
                results.append(
                    {
                        "id": accounts_receivable_id,
                        "success": False,
                        "reason": reason,
                    }
                )

        return results
