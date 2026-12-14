from django.db.models import Sum

from domains.financial.models import (
    Agreement, PaymentSlip, Cash, Collection, Shopping, Loan,
    NewRelease, Payment, CollectionCredit, Apportionment, Receipt,
    BankTransfer, AccountsPayable, AccountsPayablePayment,
    AccountsReceivable, AccountsReceivableReceipt,
)


class FinancialRepository:
    @staticmethod
    def get_all_agreements():
        return Agreement.objects.all()

    @staticmethod
    def get_all_payment_slips():
        return PaymentSlip.objects.all()

    @staticmethod
    def get_all_cash():
        return Cash.objects.all()

    @staticmethod
    def get_cash_by_id(cash_id):
        try:
            return Cash.objects.select_related(
                "cashAccount",
                "cashAccount__condominium",
                "created_by",
                "updated_by",
            ).get(pk=cash_id)
        except Cash.DoesNotExist:
            return None

    @staticmethod
    def get_cash_for_update(cash_id):
        """Obtém o lançamento com bloqueio de linha (exige transação ativa)."""
        return Cash.objects.select_for_update().get(pk=cash_id)

    @staticmethod
    def get_all_collections():
        return Collection.objects.all()

    @staticmethod
    def get_collection_by_id(collection_id):
        try:
            return Collection.objects.select_related(
                "condominium",
                "condominium__condominium",
                "created_by",
                "updated_by",
            ).get(pk=collection_id)
        except Collection.DoesNotExist:
            return None

    @staticmethod
    def get_collection_for_update(collection_id):
        """Obtém a cobrança com bloqueio de linha (exige transação ativa)."""
        return Collection.objects.select_for_update().get(pk=collection_id)

    @staticmethod
    def get_collection_new_releases(collection_id):
        return NewRelease.objects.filter(
            collection_id=collection_id
        ).select_related(
            "condominium",
            "condominium__condominium",
            "chartOfAccounts",
            "fund",
        ).order_by("launchDate", "id")

    @staticmethod
    def get_collection_credits(collection_id):
        return CollectionCredit.objects.filter(
            collection_id=collection_id
        ).select_related(
            "financialTransaction",
            "created_by",
            "updated_by",
        ).order_by("creditDate", "id")

    @staticmethod
    def get_collection_payments(collection_id):
        return Payment.objects.filter(
            collection_id=collection_id
        ).select_related(
            "financialTransaction",
            "created_by",
            "updated_by",
        ).order_by("dateReceived", "id")

    @staticmethod
    def get_collection_payments_total(collection_id):
        total = Payment.objects.filter(
            collection_id=collection_id
        ).aggregate(total=Sum("amountReceived"))["total"]
        return total or 0

    @staticmethod
    def get_collection_credits_total(collection_id):
        total = CollectionCredit.objects.filter(
            collection_id=collection_id
        ).aggregate(total=Sum("amountCredit"))["total"]
        return total or 0

    @staticmethod
    def set_collection_error_status(collection_id, message):
        """Grava o erro fora do savepoint que falhou."""
        return Collection.objects.filter(pk=collection_id).update(
            errorStatus=message
        )

    @staticmethod
    def get_all_accounts_payable():
        return AccountsPayable.objects.all()

    @staticmethod
    def get_accounts_payable_by_id(accounts_payable_id):
        try:
            return AccountsPayable.objects.select_related(
                "condominium",
                "paymaster",
                "financialOperations",
                "chartOfAccounts",
                "cashAccount",
                "created_by",
                "updated_by",
            ).get(pk=accounts_payable_id)
        except AccountsPayable.DoesNotExist:
            return None

    @staticmethod
    def get_accounts_payable_for_update(accounts_payable_id):
        """Obtém a conta a pagar com bloqueio de linha."""
        return AccountsPayable.objects.select_for_update().get(
            pk=accounts_payable_id
        )

    @staticmethod
    def get_accounts_payable_payments(accounts_payable_id):
        return AccountsPayablePayment.objects.filter(
            accountsPayable_id=accounts_payable_id
        ).select_related(
            "financialTransaction",
            "created_by",
            "updated_by",
        ).order_by("creditDate", "id")

    @staticmethod
    def get_accounts_payable_payments_total(accounts_payable_id):
        total = AccountsPayablePayment.objects.filter(
            accountsPayable_id=accounts_payable_id
        ).aggregate(total=Sum("amountCredit"))["total"]
        return total or 0

    @staticmethod
    def set_accounts_payable_error_status(accounts_payable_id, message):
        """Grava o erro fora do savepoint que falhou."""
        return AccountsPayable.objects.filter(
            pk=accounts_payable_id
        ).update(errorStatus=message)

    @staticmethod
    def get_all_accounts_receivable():
        return AccountsReceivable.objects.all()

    @staticmethod
    def get_accounts_receivable_by_id(accounts_receivable_id):
        try:
            return AccountsReceivable.objects.select_related(
                "condominium",
                "paymaster",
                "financialOperations",
                "chartOfAccounts",
                "cashAccount",
                "created_by",
                "updated_by",
            ).get(pk=accounts_receivable_id)
        except AccountsReceivable.DoesNotExist:
            return None

    @staticmethod
    def get_accounts_receivable_for_update(accounts_receivable_id):
        """Obtém a conta a receber com bloqueio de linha."""
        return AccountsReceivable.objects.select_for_update().get(
            pk=accounts_receivable_id
        )

    @staticmethod
    def get_accounts_receivable_receipts(accounts_receivable_id):
        return AccountsReceivableReceipt.objects.filter(
            accountsReceivable_id=accounts_receivable_id
        ).select_related(
            "financialTransaction",
            "created_by",
            "updated_by",
        ).order_by("creditDate", "id")

    @staticmethod
    def get_accounts_receivable_receipts_total(accounts_receivable_id):
        total = AccountsReceivableReceipt.objects.filter(
            accountsReceivable_id=accounts_receivable_id
        ).aggregate(total=Sum("amountCredit"))["total"]
        return total or 0

    @staticmethod
    def set_accounts_receivable_error_status(
        accounts_receivable_id, message
    ):
        """Grava o erro fora do savepoint que falhou."""
        return AccountsReceivable.objects.filter(
            pk=accounts_receivable_id
        ).update(errorStatus=message)

    @staticmethod
    def get_all_shoppings():
        return Shopping.objects.all()

    @staticmethod
    def get_all_loans():
        return Loan.objects.all()

    @staticmethod
    def get_all_new_releases():
        return NewRelease.objects.all()

    @staticmethod
    def get_new_release_by_id(new_release_id):
        try:
            return NewRelease.objects.select_related(
                "condominium",
                "condominium__condominium",
                "paymaster",
                "chartOfAccounts",
                "fund",
                "created_by",
                "updated_by",
            ).get(pk=new_release_id)
        except NewRelease.DoesNotExist:
            return None

    @staticmethod
    def get_new_release_for_update(new_release_id):
        """Obtém o lançamento com bloqueio de linha (exige transação ativa)."""
        return NewRelease.objects.select_for_update().get(pk=new_release_id)

    @staticmethod
    def get_all_payments():
        return Payment.objects.all()

    @staticmethod
    def get_all_apportionments():
        return Apportionment.objects.all()

    @staticmethod
    def get_all_receipts():
        return Receipt.objects.all()

    @staticmethod
    def get_all_bank_transfers():
        return BankTransfer.objects.all()
