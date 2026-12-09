import logging
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from domains.financial.exceptions import CashError, CashValidationError
from domains.financial.models import Cash
from domains.financial.repositories import FinancialRepository

logger = logging.getLogger(__name__)


class CashService:
    """Regras de domínio do módulo 03. Caixa.

    A edição de lançamentos não é permitida nesta versão: o serviço cria e
    exclui registros. A competência é sempre normalizada para o primeiro dia
    do mês e o sinal do valor é definido pelo tipo de lançamento.
    """

    VALUE_MAX = Decimal("999999999999.99")
    VALUE_DECIMAL_PLACES = 2

    @staticmethod
    def normalize_scope(value):
        """Normaliza a competência para o primeiro dia do mês."""
        if value in (None, ""):
            return None
        try:
            return value.replace(day=1)
        except (AttributeError, TypeError):
            raise CashValidationError(
                "Informe uma competência válida no formato MM-AAAA."
            )

    @staticmethod
    def parse_value(raw):
        """Converte a magnitude monetária pt-BR em ``Decimal``.

        A máscara do navegador é apenas visual. O backend aceita valores como
        ``1.234,56``, ``1234,56`` ou ``-1.234,56`` e devolve sempre a
        magnitude positiva. Zero, mais de duas casas decimais e valores fora
        da precisão do campo são rejeitados.
        """
        if raw in (None, ""):
            return None

        if isinstance(raw, Decimal):
            value = raw
        else:
            text = str(raw).strip()
            if not text:
                return None
            if "," in text:
                text = text.replace(".", "").replace(",", ".")
            try:
                value = Decimal(text)
            except (InvalidOperation, ValueError):
                raise CashValidationError(
                    "Informe um valor monetário válido."
                )

        magnitude = abs(value)
        if magnitude <= 0:
            raise CashValidationError("O valor deve ser maior que zero.")

        exponent = magnitude.as_tuple().exponent
        if not isinstance(exponent, int) or (
            -exponent > CashService.VALUE_DECIMAL_PLACES
        ):
            raise CashValidationError(
                "O valor deve ter no máximo 2 casas decimais."
            )

        if magnitude > CashService.VALUE_MAX:
            raise CashValidationError(
                "O valor deve ter no máximo 12 dígitos inteiros e 2 decimais."
            )

        return magnitude

    @staticmethod
    def apply_sign(value, release_type):
        """Aplica o sinal conforme o tipo (entrada positiva, saída negativa)."""
        if value is None:
            return None

        magnitude = abs(value)
        if magnitude <= 0:
            raise CashValidationError("O valor deve ser maior que zero.")
        if release_type == Cash.ReleaseType.INFLOW:
            return magnitude
        if release_type == Cash.ReleaseType.OUTFLOW:
            return -magnitude
        raise CashValidationError("Tipo de lançamento inválido.")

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
    def _validate_relations(instance):
        """Valida a conta de caixa no servidor.

        A validação também existe no formulário, mas precisa ser repetida no
        service para cobrir uso programático e POST manipulado.
        """
        account = instance.cashAccount
        if account is not None and not account.is_active:
            raise CashValidationError(
                "A conta de caixa selecionada está inativa."
            )

    @staticmethod
    @transaction.atomic
    def save_instance(instance, user=None, is_new=False):
        """Cria um lançamento do caixa.

        A edição é bloqueada nesta versão para preservar a auditabilidade do
        Livro Caixa. ``created_by`` e ``updated_by`` são definidos apenas pelo
        servidor e nunca aceitos do navegador.
        """
        if instance is None:
            raise CashValidationError("Lançamento não encontrado.")

        if not is_new:
            raise CashValidationError(
                "A edição de lançamentos do caixa não é permitida. "
                "Exclua o lançamento e crie um novo."
            )

        actor = CashService._user_or_none(user)
        instance.pk = None
        instance.created_by = actor
        instance.updated_by = actor

        instance.scope = CashService.normalize_scope(instance.scope)
        magnitude = CashService.parse_value(instance.value)
        instance.value = CashService.apply_sign(
            magnitude,
            instance.releaseType,
        )
        instance.documentNumber = (instance.documentNumber or "").strip()
        instance.notes = (instance.notes or "").strip()

        CashService._validate_relations(instance)

        try:
            instance.full_clean()
            instance.save()
        except ValidationError as exc:
            raise CashValidationError(
                CashService._format_validation_error(exc)
            ) from exc
        except IntegrityError as exc:
            raise CashValidationError(
                "Não foi possível salvar o lançamento. Verifique os dados "
                "informados."
            ) from exc

        logger.info(
            "cash_saved",
            extra={
                "cash_id": instance.pk,
                "cash_account_id": instance.cashAccount_id,
                "release_type": instance.releaseType,
                "operation": "create",
                "user_id": getattr(actor, "pk", None),
            },
        )
        return instance

    @staticmethod
    @transaction.atomic
    def delete_instance(instance, user=None):
        """Exclui um lançamento do caixa."""
        if instance is None:
            raise CashValidationError("Lançamento não encontrado.")

        try:
            locked = FinancialRepository.get_cash_for_update(instance.pk)
        except Cash.DoesNotExist:
            raise CashValidationError("Lançamento não encontrado.")

        cash_id = locked.pk
        locked.delete()

        logger.info(
            "cash_deleted",
            extra={
                "cash_id": cash_id,
                "user_id": getattr(
                    CashService._user_or_none(user),
                    "pk",
                    None,
                ),
            },
        )

    @staticmethod
    def delete_many(cash_ids, user=None):
        """Exclui lançamentos em lote com sucesso parcial e savepoint por item."""
        results = []

        for cash_id in cash_ids:
            try:
                with transaction.atomic():
                    instance = FinancialRepository.get_cash_for_update(
                        cash_id
                    )
                    instance.delete()

                results.append(
                    {"id": cash_id, "success": True, "reason": ""}
                )
            except Cash.DoesNotExist:
                results.append(
                    {
                        "id": cash_id,
                        "success": False,
                        "reason": "Lançamento não encontrado.",
                    }
                )
            except CashError as exc:
                results.append(
                    {
                        "id": cash_id,
                        "success": False,
                        "reason": str(exc),
                    }
                )
            except Exception:
                logger.exception(
                    "cash_delete_failed",
                    extra={"cash_id": cash_id},
                )
                results.append(
                    {
                        "id": cash_id,
                        "success": False,
                        "reason": "Erro ao excluir lançamento.",
                    }
                )

        return results
