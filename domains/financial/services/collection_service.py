import logging
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from domains.financial.exceptions import (
    CollectionError,
    CollectionTransitionError,
    CollectionValidationError,
)
from domains.financial.models import (
    Collection,
    NewRelease,
)
from domains.financial.repositories import FinancialRepository

logger = logging.getLogger(__name__)


class CollectionService:
    """Regras de domínio do módulo 04. Cobranças."""

    VALUE_MAX = Decimal("999999999999.99")
    MONEY_DECIMAL_PLACES = 2
    PERCENT_MAX = Decimal("100.00")
    ZERO = Decimal("0.00")
    ONE_HUNDRED = Decimal("100")
    QUANT = Decimal("0.01")

    EDITABLE_STATUSES = {Collection.Status.TO_BE_WON}
    SETTLEMENT_STATUSES = {
        Collection.Status.TO_BE_WON,
        Collection.Status.EXPIRED,
        Collection.Status.PARTIAL,
    }

    PERCENT_FIELDS = {
        "discountPercent": "% desconto",
        "penaltyPercent": "% multa",
        "feesPercent": "% juros/mês",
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
            raise CollectionValidationError(f"Informe um {label} válido.")
        if "," in text:
            text = text.replace(".", "").replace(",", ".")
        try:
            return Decimal(text)
        except (InvalidOperation, ValueError):
            raise CollectionValidationError(f"Informe um {label} válido.")

    @staticmethod
    def normalize_scope(value):
        """Normaliza a competência para o primeiro dia do mês."""
        if value in (None, ""):
            return None
        try:
            return value.replace(day=1)
        except (AttributeError, TypeError):
            raise CollectionValidationError(
                "Informe uma competência válida no formato AAAA-MM."
            )

    @staticmethod
    def parse_money(raw, *, label="valor", required=False):
        """Converte valor monetário pt-BR em ``Decimal`` com duas casas."""
        if raw in (None, "") or (
            isinstance(raw, str) and not raw.strip()
        ):
            if required:
                raise CollectionValidationError(f"Informe o {label}.")
            return None

        value = CollectionService._parse_decimal(raw, label)

        if value <= 0:
            raise CollectionValidationError(
                f"O {label} deve ser maior que zero."
            )

        exponent = value.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > CollectionService.MONEY_DECIMAL_PLACES
        ):
            raise CollectionValidationError(
                f"O {label} deve ter no máximo 2 casas decimais."
            )

        if value > CollectionService.VALUE_MAX:
            raise CollectionValidationError(
                f"O {label} deve ter no máximo 12 dígitos inteiros e 2 "
                "decimais."
            )

        return value.quantize(CollectionService.QUANT)

    @staticmethod
    def parse_discount_amount(raw):
        """Converte o valor opcional do desconto, permitindo zero."""
        if raw in (None, "") or (
            isinstance(raw, str) and not raw.strip()
        ):
            return None

        value = CollectionService._parse_decimal(raw, "valor do desconto")

        if value < 0:
            raise CollectionValidationError(
                "O valor do desconto não pode ser negativo."
            )

        exponent = value.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > CollectionService.MONEY_DECIMAL_PLACES
        ):
            raise CollectionValidationError(
                "O valor do desconto deve ter no máximo 2 casas decimais."
            )

        if value > CollectionService.VALUE_MAX:
            raise CollectionValidationError(
                "O valor do desconto deve ter no máximo 12 dígitos inteiros "
                "e 2 decimais."
            )

        return value.quantize(CollectionService.QUANT)

    @staticmethod
    def parse_percent(raw, *, label="percentual"):
        """Converte percentual entre 0,00 e 100,00."""
        if raw in (None, "") or (
            isinstance(raw, str) and not raw.strip()
        ):
            return None

        value = CollectionService._parse_decimal(raw, label)

        if value < 0 or value > CollectionService.PERCENT_MAX:
            raise CollectionValidationError(
                f"O {label} deve estar entre 0 e 100."
            )

        exponent = value.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > CollectionService.MONEY_DECIMAL_PLACES
        ):
            raise CollectionValidationError(
                f"O {label} deve ter no máximo 2 casas decimais."
            )

        return value.quantize(CollectionService.QUANT)

    @staticmethod
    def is_overdue(due_date, today=None):
        """Indica se a data de vencimento já foi ultrapassada."""
        if due_date is None:
            return False
        today = today or timezone.localdate()
        return due_date < today

    @staticmethod
    def calculate_amounts(
        original_value,
        discount_percent=None,
        penalty_percent=None,
        fees_percent=None,
        charges_percent=None,
        due_date=None,
        today=None,
        discount_amount=None,
    ):
        """Calcula os valores derivados e o total da cobrança.

        ``totalAmount = originalValue - discountAmount + fineAmount +
        interestAmount + chargesAmount``, com arredondamento
        ``ROUND_HALF_UP`` em duas casas.

        Quando ``discount_amount`` é informado explicitamente, ele prevalece
        sobre ``discount_percent``. Multa e juros só entram no total após o
        vencimento. Antes disso, seus valores ficam zerados (ou ``None``
        quando o percentual não foi informado), pois ainda não foram
        incorridos.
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
            CollectionService.QUANT,
            rounding=ROUND_HALF_UP,
        )

        def amount(percent):
            if percent is None:
                return None
            return (
                original
                * Decimal(percent)
                / CollectionService.ONE_HUNDRED
            ).quantize(CollectionService.QUANT, rounding=ROUND_HALF_UP)

        overdue = CollectionService.is_overdue(due_date, today)

        if discount_amount is not None:
            discount = CollectionService.parse_discount_amount(
                discount_amount
            )
            if discount > original:
                raise CollectionValidationError(
                    "O valor do desconto não pode ser maior que o valor "
                    "original."
                )
        else:
            discount = amount(discount_percent)
        charges = amount(charges_percent)

        if penalty_percent is None:
            fine = None
        elif overdue:
            fine = amount(penalty_percent)
        else:
            fine = CollectionService.ZERO

        if fees_percent is None:
            interest = None
        elif overdue:
            interest = CollectionService.calculate_late_interest(
                original,
                fees_percent,
                due_date,
                today=today,
            )
        else:
            interest = CollectionService.ZERO

        total = (
            original
            - (discount or CollectionService.ZERO)
            + (fine or CollectionService.ZERO)
            + (interest or CollectionService.ZERO)
            + (charges or CollectionService.ZERO)
        ).quantize(CollectionService.QUANT, rounding=ROUND_HALF_UP)

        return {
            "originalValue": original,
            "discountAmount": discount,
            "fineAmount": fine,
            "interestAmount": interest,
            "chargesAmount": charges,
            "totalAmount": total,
        }

    @staticmethod
    def calculate_late_interest(
        original_value,
        fees_percent,
        due_date,
        today=None,
    ):
        """Juros simples mensais proporcionais aos dias de atraso.

        A base é o valor original persistido, nunca um total que já contenha
        juros de execuções anteriores. O mês comercial tem 30 dias, então o
        cálculo é idempotente para a mesma data de referência.
        """
        if (
            original_value is None
            or fees_percent is None
            or due_date is None
        ):
            return CollectionService.ZERO

        today = today or timezone.localdate()
        days_late = max(0, (today - due_date).days)
        if days_late == 0:
            return CollectionService.ZERO

        interest = (
            Decimal(original_value)
            * Decimal(fees_percent)
            / CollectionService.ONE_HUNDRED
            * Decimal(days_late)
            / Decimal(30)
        ).quantize(CollectionService.QUANT, rounding=ROUND_HALF_UP)
        return max(interest, CollectionService.ZERO)

    @staticmethod
    def calculate_balance(total_amount, received_amount):
        """Saldo nunca negativo."""
        if total_amount is None:
            return CollectionService.ZERO
        balance = (
            Decimal(total_amount) - Decimal(received_amount or 0)
        ).quantize(CollectionService.QUANT, rounding=ROUND_HALF_UP)
        return max(balance, CollectionService.ZERO)

    @staticmethod
    def compute_status(total_amount, received_amount, due_date, today=None):
        """Define o status conforme vencimento e valores recebidos."""
        today = today or timezone.localdate()
        received = Decimal(received_amount or 0)

        if (
            total_amount is not None
            and Decimal(total_amount) > 0
            and received >= Decimal(total_amount)
        ):
            return Collection.Status.PAID
        if received > 0:
            return Collection.Status.PARTIAL
        if due_date and due_date < today:
            return Collection.Status.EXPIRED
        return Collection.Status.TO_BE_WON

    @staticmethod
    def can_edit(collection):
        return bool(
            collection
            and collection.is_active
            and collection.status in CollectionService.EDITABLE_STATUSES
        )

    @staticmethod
    def can_delete(collection):
        return bool(
            collection
            and collection.status in CollectionService.EDITABLE_STATUSES
        )

    @staticmethod
    def _validate_relations(instance):
        if (
            instance.condominium_id
            and instance.chartOfAccounts_id
        ):
            unit = instance.condominium
            if (
                getattr(unit, "condominium_id", None)
                and instance.chartOfAccounts.condominium_id
                != unit.condominium_id
            ):
                raise CollectionValidationError(
                    "O plano de contas deve pertencer ao condomínio da "
                    "unidade selecionada."
                )

        if instance.cashAccount_id:
            if (
                instance.condominium_id
                and getattr(
                    getattr(instance, "condominium", None),
                    "condominium_id",
                    None,
                )
                and instance.cashAccount.condominium_id
                != instance.condominium.condominium_id
            ):
                raise CollectionValidationError(
                    "A conta de caixa deve pertencer ao condomínio da "
                    "unidade selecionada."
                )
            if not instance.cashAccount.is_active:
                raise CollectionValidationError(
                    "Selecione uma conta de caixa ativa."
                )

        if instance.condominium_id and instance.accountsReceivable_id:
            if (
                getattr(instance.condominium, "condominium_id", None)
                and instance.accountsReceivable.condominium_id
                != instance.condominium.condominium_id
            ):
                raise CollectionValidationError(
                    "A conta a receber vinculada deve pertencer ao mesmo "
                    "condomínio da unidade selecionada."
                )

    @staticmethod
    def _apply_values(instance, discount_amount=None):
        instance.scope = CollectionService.normalize_scope(instance.scope)
        original = CollectionService.parse_money(
            instance.originalValue,
            label="valor original",
        )

        percents = {}
        for field, label in CollectionService.PERCENT_FIELDS.items():
            percents[field] = CollectionService.parse_percent(
                getattr(instance, field),
                label=label,
            )

        amounts = CollectionService.calculate_amounts(
            original,
            discount_percent=percents["discountPercent"],
            penalty_percent=percents["penaltyPercent"],
            fees_percent=percents["feesPercent"],
            charges_percent=percents["chargesPercent"],
            due_date=instance.dueDate,
            discount_amount=discount_amount,
        )

        # Desconto por valor é persistido como modo fixo (sem percentual),
        # para que atualizações posteriores preservem o valor informado.
        if discount_amount is not None:
            percents["discountPercent"] = None

        instance.originalValue = amounts["originalValue"]
        for field in CollectionService.PERCENT_FIELDS:
            setattr(instance, field, percents[field])
        instance.discountAmount = amounts["discountAmount"]
        instance.fineAmount = amounts["fineAmount"]
        instance.interestAmount = amounts["interestAmount"]
        instance.chargesAmount = amounts["chargesAmount"]
        instance.totalAmount = amounts["totalAmount"]

    @staticmethod
    def _sync_locked(instance, actor):
        """Recalcula multa, juros, total, saldo e status da linha bloqueada.

        Multa e juros só são aplicados quando o vencimento já passou. Os
        valores são recalculados a partir do valor original e dos dias de
        atraso, sem acumular resultados de execuções anteriores.
        """
        amounts = CollectionService.calculate_amounts(
            instance.originalValue,
            discount_percent=instance.discountPercent,
            penalty_percent=instance.penaltyPercent,
            fees_percent=instance.feesPercent,
            charges_percent=instance.chargesPercent,
            due_date=instance.dueDate,
            discount_amount=(
                instance.discountAmount
                if instance.discountPercent is None
                else None
            ),
        )

        instance.discountAmount = amounts["discountAmount"]
        instance.fineAmount = amounts["fineAmount"]
        instance.interestAmount = amounts["interestAmount"]
        instance.chargesAmount = amounts["chargesAmount"]
        instance.totalAmount = amounts["totalAmount"]
        instance.balance = CollectionService.calculate_balance(
            instance.totalAmount, 0
        )
        instance.status = CollectionService.compute_status(
            instance.totalAmount,
            0,
            instance.dueDate,
        )
        instance.errorStatus = ""
        instance.updated_by = actor
        instance.save(
            update_fields=[
                "discountAmount",
                "fineAmount",
                "interestAmount",
                "chargesAmount",
                "totalAmount",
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
    def save_instance(
        instance,
        user=None,
        is_new=False,
        discount_amount=None,
    ):
        """Cria ou edita uma cobrança aplicando as regras de domínio."""
        if instance is None:
            raise CollectionValidationError("Cobrança não encontrada.")

        actor = CollectionService._user_or_none(user)
        preserved_discount_amount = None

        if is_new:
            instance.pk = None
            instance.billingDate = timezone.localdate()
            instance.created_by = actor
            instance.updated_by = actor
        else:
            try:
                locked = FinancialRepository.get_collection_for_update(
                    instance.pk
                )
            except Collection.DoesNotExist:
                raise CollectionValidationError("Cobrança não encontrada.")

            if not CollectionService.can_edit(locked):
                reason = (
                    "inativa" if not locked.is_active else "bloqueada pelo "
                    f"status '{locked.get_status_display()}'"
                )
                raise CollectionTransitionError(
                    "Somente cobranças ativas em 'A vencer' podem ser "
                    f"editadas. Cobrança {reason}."
                )

            if (
                instance.condominium_id != locked.condominium_id
                and locked.new_releases.exists()
            ):
                raise CollectionTransitionError(
                    "Não é possível alterar a unidade de uma cobrança que "
                    "possui lançamentos vinculados."
                )
            if (
                instance.condominium_id != locked.condominium_id
                and locked.accountsReceivable_id
            ):
                raise CollectionTransitionError(
                    "Não é possível alterar a unidade de uma cobrança "
                    "vinculada a uma conta a receber."
                )

            instance.billingDate = locked.billingDate
            instance.created_by_id = locked.created_by_id
            instance.status = locked.status
            instance.balance = locked.balance
            instance.updated_by = actor
            if (
                discount_amount is None
                and locked.discountPercent is None
                and locked.discountAmount is not None
            ):
                preserved_discount_amount = locked.discountAmount

        if discount_amount is None:
            discount_amount = preserved_discount_amount

        CollectionService._validate_relations(instance)
        CollectionService._apply_values(
            instance,
            discount_amount=discount_amount,
        )

        instance.balance = CollectionService.calculate_balance(
            instance.totalAmount, 0
        )
        instance.status = CollectionService.compute_status(
            instance.totalAmount,
            0,
            instance.dueDate,
        )
        instance.errorStatus = ""

        try:
            instance.full_clean()
            instance.save()
        except ValidationError as exc:
            raise CollectionValidationError(
                CollectionService._format_validation_error(exc)
            ) from exc
        except IntegrityError as exc:
            raise CollectionValidationError(
                "Não foi possível salvar a cobrança. Verifique a unicidade "
                "de unidade, data de cobrança, competência e vencimento."
            ) from exc

        logger.info(
            "collection_saved",
            extra={
                "collection_id": instance.pk,
                "unit_id": instance.condominium_id,
                "status": instance.status,
                "operation": "create" if is_new else "update",
                "user_id": getattr(actor, "pk", None),
            },
        )
        return instance

    @staticmethod
    def _assert_deletable(locked):
        if not CollectionService.can_delete(locked):
            raise CollectionTransitionError(
                "Somente cobranças com status 'A vencer' podem ser "
                f"excluídas. Status atual: '{locked.get_status_display()}'."
            )
        if locked.new_releases.exists():
            raise CollectionTransitionError(
                "A cobrança possui lançamentos vinculados e não pode ser "
                "excluída."
            )
        if locked.accountsReceivable_id:
            raise CollectionTransitionError(
                "A cobrança está vinculada a uma conta a receber e não pode "
                "ser excluída."
            )

    @staticmethod
    @transaction.atomic
    def delete_instance(instance, user=None):
        if instance is None:
            raise CollectionValidationError("Cobrança não encontrada.")

        try:
            locked = FinancialRepository.get_collection_for_update(
                instance.pk
            )
        except Collection.DoesNotExist:
            raise CollectionValidationError("Cobrança não encontrada.")

        CollectionService._assert_deletable(locked)

        collection_id = locked.pk
        locked.delete()

        logger.info(
            "collection_deleted",
            extra={
                "collection_id": collection_id,
                "user_id": getattr(
                    CollectionService._user_or_none(user), "pk", None
                ),
            },
        )

    @staticmethod
    @transaction.atomic
    def link_new_releases(collection, new_release_ids, user=None):
        """Vincula lançamentos em status ``Cobrança`` à cobrança.

        A operação é atômica: qualquer lançamento inválido cancela o lote.
        """
        collection_id = getattr(collection, "pk", collection)
        ids = []
        for value in new_release_ids or []:
            try:
                value = int(value)
            except (TypeError, ValueError):
                raise CollectionValidationError(
                    "Informe lançamentos válidos para vinculação."
                )
            if value not in ids:
                ids.append(value)

        try:
            locked = FinancialRepository.get_collection_for_update(
                collection_id
            )
        except Collection.DoesNotExist:
            raise CollectionValidationError("Cobrança não encontrada.")

        if not CollectionService.can_edit(locked):
            raise CollectionTransitionError(
                "Somente cobranças ativas em 'A vencer' podem receber "
                "lançamentos."
            )

        if not ids:
            return []

        actor = CollectionService._user_or_none(user)
        releases = {
            release.pk: release
            for release in NewRelease.objects.select_for_update().filter(
                pk__in=ids
            )
        }

        missing = [pk for pk in ids if pk not in releases]
        if missing:
            raise CollectionValidationError(
                "Lançamento(s) não encontrado(s): "
                + ", ".join(str(pk) for pk in missing)
                + "."
            )

        for release in releases.values():
            if release.status != NewRelease.Status.COBRANCA:
                raise CollectionTransitionError(
                    f"O lançamento {release.pk} não está com status "
                    "'Cobrança'."
                )
            if release.condominium_id != locked.condominium_id:
                raise CollectionValidationError(
                    f"O lançamento {release.pk} pertence a outra unidade."
                )
            if (
                release.collection_id
                and release.collection_id != locked.pk
            ):
                raise CollectionTransitionError(
                    f"O lançamento {release.pk} já está vinculado a outra "
                    "cobrança."
                )

        for release in releases.values():
            release.collection = locked
            release.updated_by = actor
            release.save(
                update_fields=["collection", "updated_by", "updated_at"]
            )

        logger.info(
            "collection_new_releases_linked",
            extra={
                "collection_id": locked.pk,
                "new_release_ids": ids,
                "user_id": getattr(actor, "pk", None),
            },
        )
        return list(releases.values())

    @staticmethod
    def _assert_settleable(locked):
        if not locked.is_active:
            raise CollectionTransitionError(
                "A cobrança está inativa e não aceita movimentações."
            )
        if locked.status == Collection.Status.PAID:
            raise CollectionTransitionError(
                "A cobrança já está paga e não aceita movimentações."
            )
        if locked.status not in CollectionService.SETTLEMENT_STATUSES:
            raise CollectionTransitionError(
                "A cobrança não está elegível para movimentação. Status "
                f"atual: '{locked.get_status_display()}'."
            )

    @staticmethod
    def update_collections(collection_ids, user=None):
        """Ação 'Atualizar Cobrança' com savepoint e sucesso parcial."""
        results = []
        actor = CollectionService._user_or_none(user)

        for collection_id in collection_ids:
            try:
                with transaction.atomic():
                    locked = FinancialRepository.get_collection_for_update(
                        collection_id
                    )
                    CollectionService._assert_settleable(locked)
                    CollectionService._sync_locked(locked, actor)

                results.append(
                    {"id": collection_id, "success": True, "reason": ""}
                )
            except Collection.DoesNotExist:
                results.append(
                    {
                        "id": collection_id,
                        "success": False,
                        "reason": "Cobrança não encontrada.",
                    }
                )
            except CollectionError as exc:
                reason = str(exc)
                FinancialRepository.set_collection_error_status(
                    collection_id, reason
                )
                results.append(
                    {
                        "id": collection_id,
                        "success": False,
                        "reason": reason,
                    }
                )
            except Exception:
                reason = "Erro ao atualizar a cobrança."
                FinancialRepository.set_collection_error_status(
                    collection_id, reason
                )
                logger.exception(
                    "collection_update_failed",
                    extra={"collection_id": collection_id},
                )
                results.append(
                    {
                        "id": collection_id,
                        "success": False,
                        "reason": reason,
                    }
                )

        return results

    @staticmethod
    def delete_many(collection_ids, user=None):
        """Exclui cobranças em lote com savepoint e relatório por item."""
        results = []

        for collection_id in collection_ids:
            try:
                with transaction.atomic():
                    locked = FinancialRepository.get_collection_for_update(
                        collection_id
                    )
                    CollectionService._assert_deletable(locked)
                    locked.delete()

                results.append(
                    {"id": collection_id, "success": True, "reason": ""}
                )
            except Collection.DoesNotExist:
                results.append(
                    {
                        "id": collection_id,
                        "success": False,
                        "reason": "Cobrança não encontrada.",
                    }
                )
            except CollectionError as exc:
                reason = str(exc)
                FinancialRepository.set_collection_error_status(
                    collection_id, reason
                )
                results.append(
                    {
                        "id": collection_id,
                        "success": False,
                        "reason": reason,
                    }
                )
            except Exception:
                reason = "Erro ao excluir a cobrança."
                FinancialRepository.set_collection_error_status(
                    collection_id, reason
                )
                logger.exception(
                    "collection_delete_failed",
                    extra={"collection_id": collection_id},
                )
                results.append(
                    {
                        "id": collection_id,
                        "success": False,
                        "reason": reason,
                    }
                )

        return results
