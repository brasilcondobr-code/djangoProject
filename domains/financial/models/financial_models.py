from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from domains.administrative.validators import validate_file_size_10mb
from domains.financial.validators import (
    validate_accounts_payable_file_extension,
    validate_accounts_receivable_file_extension,
)

class Agreement(models.Model):
    class Meta:
        app_label = 'financial'
        verbose_name = "01. Acordo"
        verbose_name_plural = "01. Acordos"

    def __str__(self):
        return "01. Acordo"

class PaymentSlip(models.Model):
    class Meta:
        app_label = 'financial'
        verbose_name = "02. Boleto"
        verbose_name_plural = "02. Boletos"

    def __str__(self):
        return "02. Boleto"

class Cash(models.Model):
    """03. Caixa — lançamentos do Livro Caixa Físico.

    Entradas são armazenadas com valor positivo e saídas com valor negativo.
    A competência (``scope``) é normalizada para o primeiro dia do mês.
    """

    class ReleaseType(models.TextChoices):
        INFLOW = "inflow", "Entrada"
        OUTFLOW = "outflow", "Saída"

    class Meta:
        app_label = 'financial'
        verbose_name = "03. Caixa"
        verbose_name_plural = "03. Caixas"
        ordering = ["-transactionDate", "-id"]
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(releaseType="inflow", value__gt=0)
                    | models.Q(releaseType="outflow", value__lt=0)
                ),
                name="ck_cash_value_sign_matches_release_type",
                violation_error_message=(
                    "O valor deve ser positivo para entrada e negativo para "
                    "saída."
                ),
            ),
        ]

    cashAccount = models.ForeignKey(
        "administrative.CashAccount",
        on_delete=models.PROTECT,
        related_name="cash_entries",
        verbose_name="Conta de Caixa",
        help_text="Conta caixa à qual o lançamento pertence.",
    )
    releaseType = models.CharField(
        max_length=20,
        choices=ReleaseType.choices,
        verbose_name="Tipo de lançamento",
    )
    transactionDate = models.DateField(
        verbose_name="Data de movimentação",
    )
    scope = models.DateField(
        verbose_name="Competência",
        help_text="Competência normalizada para o primeiro dia do mês.",
    )
    documentNumber = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Número do documento",
    )
    value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        verbose_name="Valor",
        help_text=(
            "Informe o valor sem o símbolo R$. Entrada é armazenada como "
            "positiva e saída como negativa."
        ),
    )
    notes = models.TextField(
        blank=True,
        verbose_name="Observações",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativo",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="created_cash_entries",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="updated_cash_entries",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def save(self, *args, **kwargs):
        if self.scope:
            self.scope = self.scope.replace(day=1)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.pk:
            return (
                f"Caixa #{self.pk} - {self.cashAccount} - "
                f"{self.transactionDate:%d/%m/%Y}"
            )
        return "03. Caixa"

class Collection(models.Model):
    """04. Cobranças.

    O status, a data de cobrança, o saldo e os valores calculados são
    controlados exclusivamente pelo servidor (``CollectionService``).
    """

    class Status(models.TextChoices):
        TO_BE_WON = "to_be_won", "A vencer"
        EXPIRED = "expired", "Vencido"
        PAID = "paid", "Pago"
        PARTIAL = "partial", "Parcial"

    class Meta:
        app_label = 'financial'
        verbose_name = "04. Cobrança"
        verbose_name_plural = "04. Cobranças"
        ordering = ["-billingDate", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["condominium", "billingDate", "scope", "dueDate"],
                name="uq_collection_unit_billing_scope_due",
                violation_error_message=(
                    "Já existe uma cobrança para esta unidade, data de "
                    "cobrança, competência e vencimento."
                ),
            ),
        ]

    PERCENT_VALIDATORS = [
        MinValueValidator(Decimal("0.00")),
        MaxValueValidator(Decimal("100.00")),
    ]

    condominium = models.ForeignKey(
        "residents.CondominiumUnit",
        on_delete=models.PROTECT,
        related_name="collections",
        verbose_name="Condomínio/Unidade",
        help_text="Unidade condominial à qual a cobrança pertence.",
    )
    billingDate = models.DateField(
        verbose_name="Data da cobrança",
        help_text="Preenchida automaticamente com a data atual na inclusão.",
    )
    scope = models.DateField(
        verbose_name="Competência",
        help_text="Competência normalizada para o primeiro dia do mês.",
    )
    originalValue = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Valor original",
    )
    discountPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Desconto",
    )
    discountAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor do desconto",
    )
    penaltyPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Multa",
    )
    fineAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor da multa",
    )
    feesPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Juros",
    )
    interestAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor dos juros",
    )
    chargesPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Encargos",
    )
    chargesAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor dos encargos",
    )
    discountDeadline = models.DateField(
        verbose_name="Data limite para desconto",
    )
    dueDate = models.DateField(
        verbose_name="Data de vencimento",
    )
    totalAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor total",
    )
    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        editable=False,
        verbose_name="Saldo",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativo",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TO_BE_WON,
        editable=False,
        db_index=True,
        verbose_name="Status",
    )
    errorStatus = models.TextField(
        blank=True,
        default="",
        editable=False,
        verbose_name="Erro de status",
        help_text="Último motivo de rejeição registrado pelo servidor.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_collections",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_collections",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def save(self, *args, **kwargs):
        if self.scope:
            self.scope = self.scope.replace(day=1)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.pk:
            unit = self.condominium
            return f"Cobrança #{self.pk} - {unit} - {self.scope:%m/%Y}"
        return "04. Cobrança"

class Shopping(models.Model):
    class Meta:
        app_label = 'financial'
        verbose_name = "05. Compra"
        verbose_name_plural = "05. Compras"

    def __str__(self):
        return "05. Compra"

class Loan(models.Model):
    class Meta:
        app_label = 'financial'
        verbose_name = "06. Empréstimo"
        verbose_name_plural = "06. Empréstimos"

    def __str__(self):
        return "06. Empréstimo"

class NewRelease(models.Model):
    """07. Lançamentos financeiros.

    O status é controlado exclusivamente pelo servidor: todo registro nasce
    em ``Lançamento`` e só avança para ``Cobrança`` por ação explícita.
    """

    class LaunchType(models.TextChoices):
        DEBITO = "D", "Débito"
        CREDITO = "C", "Crédito"

    class Status(models.TextChoices):
        LANCAMENTO = "lancamento", "Lançamento"
        COBRANCA = "cobranca", "Cobrança"

    class Meta:
        app_label = 'financial'
        verbose_name = "07. Lançamento"
        verbose_name_plural = "07. Lançamentos"
        ordering = ["-launchDate", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "condominium",
                    "title",
                    "scope",
                    "launchDate",
                ],
                name="uq_newrelease_condominium_title_scope_launchdate",
                violation_error_message=(
                    "Já existe um lançamento com este título, competência e "
                    "data para a unidade selecionada."
                ),
            ),
            models.CheckConstraint(
                check=(
                    models.Q(value__isnull=True)
                    | models.Q(launchType="D", value__gt=0)
                    | models.Q(launchType="C", value__lt=0)
                ),
                name="ck_newrelease_value_sign_matches_launch_type",
                violation_error_message=(
                    "O valor deve ser positivo para débito e negativo para "
                    "crédito."
                ),
            ),
        ]

    condominium = models.ForeignKey(
        "residents.CondominiumUnit",
        on_delete=models.PROTECT,
        related_name="new_releases",
        verbose_name="Condomínio/Unidade",
        help_text="Unidade condominial à qual o lançamento pertence.",
    )
    paymaster = models.ForeignKey(
        "residents.Resident",
        on_delete=models.PROTECT,
        related_name="new_releases_as_paymaster",
        verbose_name="Pagador",
        help_text="Morador responsável pelo lançamento.",
    )
    title = models.CharField(
        max_length=255,
        verbose_name="Título",
    )
    scope = models.DateField(
        verbose_name="Competência",
        help_text="Selecione o mês e o ano da competência.",
    )
    launchDate = models.DateField(
        verbose_name="Data do lançamento",
    )
    chartOfAccounts = models.ForeignKey(
        "administrative.ChartOfAccount",
        on_delete=models.PROTECT,
        related_name="new_releases",
        verbose_name="Plano de contas",
        help_text="Plano de contas do condomínio da unidade.",
    )
    fund = models.ForeignKey(
        "parameters.FundFinancial",
        on_delete=models.PROTECT,
        related_name="new_releases",
        verbose_name="Fundo",
        help_text="Fundo do condomínio da unidade.",
    )
    collection = models.ForeignKey(
        "financial.Collection",
        on_delete=models.PROTECT,
        related_name="new_releases",
        null=True,
        blank=True,
        verbose_name="Cobrança",
        help_text="Cobrança à qual o lançamento está vinculado.",
    )
    launchType = models.CharField(
        max_length=1,
        choices=LaunchType.choices,
        default=LaunchType.DEBITO,
        verbose_name="Tipo de lançamento",
    )
    value = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Valor",
        help_text=(
            "Informe o valor sem o símbolo R$. Débito é armazenado como "
            "positivo e crédito como negativo."
        ),
    )
    notes = models.TextField(
        blank=True,
        verbose_name="Observações",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativo",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.LANCAMENTO,
        editable=False,
        db_index=True,
        verbose_name="Status",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_new_releases",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_new_releases",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def save(self, *args, **kwargs):
        if self.scope:
            self.scope = self.scope.replace(day=1)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.scope:
            return f"{self.title} - {self.scope:%m/%Y}"
        return self.title or "07. Lançamento"

class Payment(models.Model):
    """08. Pagamentos recebidos de uma cobrança."""

    class Meta:
        app_label = 'financial'
        verbose_name = "08. Pagamento"
        verbose_name_plural = "08. Pagamentos"
        ordering = ["-dateReceived", "-id"]

    collection = models.ForeignKey(
        "financial.Collection",
        on_delete=models.PROTECT,
        related_name="payments",
        verbose_name="Cobrança",
    )
    financialTransaction = models.ForeignKey(
        "parameters.FinancialTransaction",
        on_delete=models.PROTECT,
        related_name="payments",
        verbose_name="Operação financeira",
    )
    dateReceived = models.DateField(
        verbose_name="Data de recebimento",
    )
    amountReceived = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor recebido",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_payments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_payments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def __str__(self):
        if self.pk:
            return f"Pagamento #{self.pk} - Cobrança #{self.collection_id}"
        return "08. Pagamento"


class CollectionCredit(models.Model):
    """Crédito aplicado a uma cobrança, distinto de um pagamento."""

    class Meta:
        app_label = 'financial'
        verbose_name = "Crédito de cobrança"
        verbose_name_plural = "Créditos de cobrança"
        ordering = ["-creditDate", "-id"]

    collection = models.ForeignKey(
        "financial.Collection",
        on_delete=models.PROTECT,
        related_name="credits",
        verbose_name="Cobrança",
    )
    financialTransaction = models.ForeignKey(
        "parameters.FinancialTransaction",
        on_delete=models.PROTECT,
        related_name="collection_credits",
        verbose_name="Operação financeira",
    )
    creditDate = models.DateField(
        verbose_name="Data do crédito",
    )
    amountCredit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor do crédito",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_collection_credits",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_collection_credits",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def __str__(self):
        if self.pk:
            return f"Crédito #{self.pk} - Cobrança #{self.collection_id}"
        return "Crédito de cobrança"

class Apportionment(models.Model):
    class Meta:
        app_label = 'financial'
        verbose_name = "09. Rateio"
        verbose_name_plural = "09. Rateios"

    def __str__(self):
        return "09. Rateio"

class Receipt(models.Model):
    class Meta:
        app_label = 'financial'
        verbose_name = "10. Recebimento"
        verbose_name_plural = "10. Recebimentos"

    def __str__(self):
        return "10. Recebimento"

class BankTransfer(models.Model):
    class Meta:
        app_label = 'financial'
        verbose_name = "11. Remessa Bancária"
        verbose_name_plural = "11. Remessas Bancárias"

    def __str__(self):
        return "11. Remessa Bancária"


class AccountsPayable(models.Model):
    """12. Contas a Pagar.

    O status, a data de registro, o saldo e os valores calculados são
    controlados exclusivamente pelo servidor (``AccountsPayableService``).
    """

    class Status(models.TextChoices):
        TO_BE_WON = "to_be_won", "A vencer"
        EXPIRED = "expired", "Vencido"
        PAID = "paid", "Pago"
        PARTIAL = "partial", "Parcial"

    class Meta:
        app_label = 'financial'
        verbose_name = "12. Conta a Pagar"
        verbose_name_plural = "12. Contas a Pagar"
        ordering = ["-dueDate", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "condominium",
                    "paymaster",
                    "title",
                    "recordDate",
                    "dueDate",
                    "scope",
                ],
                name="uq_accountspayable_condo_paymaster_title_dates",
                violation_error_message=(
                    "Já existe uma conta a pagar com este condomínio, "
                    "entidade pagadora, título, data de registro, vencimento "
                    "e competência."
                ),
            ),
        ]

    PERCENT_VALIDATORS = [
        MinValueValidator(Decimal("0.00")),
        MaxValueValidator(Decimal("100.00")),
    ]

    condominium = models.ForeignKey(
        "condominium.Condominium",
        on_delete=models.PROTECT,
        related_name="accounts_payables",
        verbose_name="Condomínio",
        help_text="Condomínio ao qual a conta a pagar pertence.",
    )
    paymaster = models.ForeignKey(
        "personalities.Entity",
        on_delete=models.PROTECT,
        related_name="accounts_payables_as_paymaster",
        verbose_name="Entidade pagadora",
        help_text="Entidade responsável pelo pagamento.",
    )
    financialOperations = models.ForeignKey(
        "parameters.FinancialTransaction",
        on_delete=models.PROTECT,
        related_name="accounts_payables",
        verbose_name="Operação financeira",
        help_text="Operação financeira da conta a pagar.",
    )
    title = models.CharField(
        max_length=255,
        verbose_name="Título",
    )
    recordDate = models.DateField(
        verbose_name="Data de registro",
        help_text="Preenchida automaticamente com a data atual na inclusão.",
    )
    dueDate = models.DateField(
        verbose_name="Data de vencimento",
    )
    scope = models.DateField(
        verbose_name="Competência",
        help_text="Competência normalizada para o primeiro dia do mês.",
    )
    documentNumber = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Número do documento",
    )
    originalValue = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Valor original",
    )
    discountPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Desconto",
    )
    discountAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor do desconto",
    )
    penaltyPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Multa",
    )
    fineAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor da multa",
    )
    feesPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Juros",
    )
    interestAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor dos juros",
    )
    chargesPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Encargos",
    )
    chargesAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor dos encargos",
    )
    totalAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor total",
    )
    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        editable=False,
        verbose_name="Saldo",
    )
    chartOfAccounts = models.ForeignKey(
        "administrative.ChartOfAccount",
        on_delete=models.PROTECT,
        related_name="accounts_payables",
        verbose_name="Plano de contas",
        help_text="Plano de contas do condomínio selecionado.",
    )
    cashAccount = models.ForeignKey(
        "administrative.CashAccount",
        on_delete=models.PROTECT,
        related_name="accounts_payables",
        null=True,
        blank=True,
        verbose_name="Conta de caixa",
        help_text="Conta caixa do condomínio selecionado (opcional).",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativo",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TO_BE_WON,
        editable=False,
        db_index=True,
        verbose_name="Status",
    )
    errorStatus = models.TextField(
        blank=True,
        default="",
        editable=False,
        verbose_name="Erro de status",
        help_text="Último motivo de rejeição registrado pelo servidor.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_payable",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_accounts_payable",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def save(self, *args, **kwargs):
        if self.scope:
            self.scope = self.scope.replace(day=1)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.pk:
            return (
                f"Conta a pagar #{self.pk} - {self.title} - "
                f"{self.scope:%m/%Y}"
            )
        return self.title or "12. Conta a Pagar"


class AccountsPayablePayment(models.Model):
    """Pagamento persistente de uma conta a pagar."""

    class Meta:
        app_label = 'financial'
        verbose_name = "Pagamento de conta a pagar"
        verbose_name_plural = "Pagamentos de contas a pagar"
        ordering = ["-creditDate", "-id"]

    accountsPayable = models.ForeignKey(
        "financial.AccountsPayable",
        on_delete=models.PROTECT,
        related_name="payments",
        verbose_name="Conta a pagar",
    )
    financialTransaction = models.ForeignKey(
        "parameters.FinancialTransaction",
        on_delete=models.PROTECT,
        related_name="accounts_payable_payments",
        verbose_name="Operação financeira",
    )
    creditDate = models.DateField(
        verbose_name="Data do pagamento",
    )
    amountCredit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor do pagamento",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_payable_payments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_accounts_payable_payments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def __str__(self):
        if self.pk:
            return (
                f"Pagamento #{self.pk} - Conta a pagar "
                f"#{self.accountsPayable_id}"
            )
        return "Pagamento de conta a pagar"


class AccountsPayableAttachment(models.Model):
    """Arquivo anexado a uma conta a pagar (módulo 12)."""

    class Meta:
        app_label = "financial"
        verbose_name = "Anexo da conta a pagar"
        verbose_name_plural = "Anexos da conta a pagar"
        ordering = ["id"]

    accountsPayable = models.ForeignKey(
        "financial.AccountsPayable",
        on_delete=models.PROTECT,
        related_name="attachments",
        verbose_name="Conta a pagar",
    )
    file = models.FileField(
        upload_to="financial/accountsPayable/",
        validators=[validate_accounts_payable_file_extension],
        verbose_name="Anexos",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_payable_attachments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )

    def __str__(self):
        if self.pk:
            return f"Anexo #{self.pk} - Conta a pagar #{self.accountsPayable_id}"
        return "Anexo da conta a pagar"


class AccountsPayablePaymentAttachment(models.Model):
    """Arquivo anexado a um pagamento de conta a pagar."""

    class Meta:
        app_label = "financial"
        verbose_name = "Anexo do pagamento"
        verbose_name_plural = "Anexos dos pagamentos"
        ordering = ["id"]

    accountsPayablePayment = models.ForeignKey(
        "financial.AccountsPayablePayment",
        on_delete=models.PROTECT,
        related_name="attachments",
        verbose_name="Pagamento",
    )
    file = models.FileField(
        upload_to="financial/accountsPayable/",
        validators=[validate_accounts_payable_file_extension],
        verbose_name="Arquivo do Documento",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_payable_payment_attachments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )

    def __str__(self):
        if self.pk:
            return (
                f"Anexo #{self.pk} - Pagamento "
                f"#{self.accountsPayablePayment_id}"
            )
        return "Anexo do pagamento"


class AccountsReceivable(models.Model):
    """13. Contas a Receber.

    O status, a data de registro, o saldo e os valores calculados são
    controlados exclusivamente pelo servidor (``AccountsReceivableService``).
    """

    class Status(models.TextChoices):
        TO_BE_WON = "to_be_won", "A vencer"
        EXPIRED = "expired", "Vencido"
        RECEIVED = "paid", "Recebido"
        PARTIAL = "partial", "Parcial"

    class Meta:
        app_label = 'financial'
        verbose_name = "13. Conta a Receber"
        verbose_name_plural = "13. Contas a Receber"
        ordering = ["-dueDate", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "condominium",
                    "paymaster",
                    "title",
                    "receivedDate",
                    "dueDate",
                    "scope",
                ],
                name="uq_accountsreceivable_condo_paymaster_title_dates",
                violation_error_message=(
                    "Já existe uma conta a receber com este condomínio, "
                    "entidade pagadora, título, data de registro, "
                    "vencimento e competência."
                ),
            ),
        ]

    PERCENT_VALIDATORS = [
        MinValueValidator(Decimal("0.00")),
        MaxValueValidator(Decimal("100.00")),
    ]

    condominium = models.ForeignKey(
        "condominium.Condominium",
        on_delete=models.PROTECT,
        related_name="accounts_receivables",
        verbose_name="Condomínio",
        help_text="Condomínio ao qual a conta a receber pertence.",
    )
    paymaster = models.ForeignKey(
        "personalities.Entity",
        on_delete=models.PROTECT,
        related_name="accounts_receivables_as_paymaster",
        verbose_name="Entidade pagadora",
        help_text="Entidade responsável pelo pagamento da conta a receber.",
    )
    financialOperations = models.ForeignKey(
        "parameters.FinancialTransaction",
        on_delete=models.PROTECT,
        related_name="accounts_receivables",
        verbose_name="Operação financeira",
        help_text="Operação financeira da conta a receber.",
    )
    title = models.CharField(
        max_length=255,
        verbose_name="Título",
    )
    receivedDate = models.DateField(
        verbose_name="Data de registro",
        help_text="Preenchida automaticamente com a data atual na inclusão.",
        editable=False,
    )
    dueDate = models.DateField(
        verbose_name="Data de vencimento",
    )
    scope = models.DateField(
        verbose_name="Competência",
        help_text="Competência normalizada para o primeiro dia do mês.",
    )
    documentNumber = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Número do documento",
    )
    originalValue = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Valor original",
    )
    discountPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Desconto",
    )
    discountAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor do desconto",
    )
    penaltyPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Multa",
    )
    fineAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor da multa",
    )
    feesPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Juros",
    )
    interestAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor dos juros",
    )
    chargesPercent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=PERCENT_VALIDATORS,
        verbose_name="% Encargos",
    )
    chargesAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor dos encargos",
    )
    totalAmount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Valor total",
    )
    balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        editable=False,
        verbose_name="Saldo",
    )
    chartOfAccounts = models.ForeignKey(
        "administrative.ChartOfAccount",
        on_delete=models.PROTECT,
        related_name="accounts_receivables",
        verbose_name="Plano de contas",
        help_text="Plano de contas do condomínio selecionado.",
    )
    cashAccount = models.ForeignKey(
        "administrative.CashAccount",
        on_delete=models.PROTECT,
        related_name="accounts_receivables",
        null=True,
        blank=True,
        verbose_name="Conta de caixa",
        help_text="Conta caixa do condomínio selecionado (opcional).",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Ativo",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TO_BE_WON,
        editable=False,
        db_index=True,
        verbose_name="Status",
    )
    errorStatus = models.TextField(
        blank=True,
        default="",
        editable=False,
        verbose_name="Erro de status",
        help_text="Último motivo de rejeição registrado pelo servidor.",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_receivable",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_accounts_receivable",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def save(self, *args, **kwargs):
        if self.scope:
            self.scope = self.scope.replace(day=1)
        super().save(*args, **kwargs)

    def __str__(self):
        if self.pk:
            return (
                f"Conta a receber #{self.pk} - {self.title} - "
                f"{self.scope:%m/%Y}"
            )
        return self.title or "13. Conta a Receber"


class AccountsReceivableReceipt(models.Model):
    """Recebimento persistente de uma conta a receber."""

    class Meta:
        app_label = 'financial'
        verbose_name = "Recebimento de conta a receber"
        verbose_name_plural = "Recebimentos de contas a receber"
        ordering = ["-creditDate", "-id"]

    accountsReceivable = models.ForeignKey(
        "financial.AccountsReceivable",
        on_delete=models.PROTECT,
        related_name="receipts",
        verbose_name="Conta a receber",
    )
    financialTransaction = models.ForeignKey(
        "parameters.FinancialTransaction",
        on_delete=models.PROTECT,
        related_name="accounts_receivable_receipts",
        verbose_name="Operação financeira",
    )
    creditDate = models.DateField(
        verbose_name="Data do recebimento",
    )
    amountCredit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Valor do recebimento",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_receivable_receipts",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_accounts_receivable_receipts",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Atualizado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Atualizado em",
    )

    def __str__(self):
        if self.pk:
            return (
                f"Recebimento #{self.pk} - Conta a receber "
                f"#{self.accountsReceivable_id}"
            )
        return "Recebimento de conta a receber"


class AccountsReceivableAttachment(models.Model):
    """Arquivo anexado a uma conta a receber."""

    class Meta:
        app_label = "financial"
        verbose_name = "Anexo da conta a receber"
        verbose_name_plural = "Anexos da conta a receber"
        ordering = ["id"]

    accountsReceivable = models.ForeignKey(
        "financial.AccountsReceivable",
        on_delete=models.PROTECT,
        related_name="attachments",
        verbose_name="Conta a receber",
    )
    file = models.FileField(
        upload_to="financial/accountsReceivable/",
        validators=[
            validate_accounts_receivable_file_extension,
            validate_file_size_10mb,
        ],
        verbose_name="Anexos",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_receivable_attachments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )

    def __str__(self):
        if self.pk:
            return (
                f"Anexo #{self.pk} - Conta a receber "
                f"#{self.accountsReceivable_id}"
            )
        return "Anexo da conta a receber"


class AccountsReceivableReceiptAttachment(models.Model):
    """Arquivo anexado a um recebimento de conta a receber."""

    class Meta:
        app_label = "financial"
        verbose_name = "Anexo do recebimento"
        verbose_name_plural = "Anexos dos recebimentos"
        ordering = ["id"]

    accountsReceivableReceipt = models.ForeignKey(
        "financial.AccountsReceivableReceipt",
        on_delete=models.PROTECT,
        related_name="attachments",
        verbose_name="Recebimento",
    )
    file = models.FileField(
        upload_to="financial/accountsReceivable/",
        validators=[
            validate_accounts_receivable_file_extension,
            validate_file_size_10mb,
        ],
        verbose_name="Arquivo do Documento",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_accounts_receivable_receipt_attachments",
        null=True,
        blank=True,
        editable=False,
        verbose_name="Criado por",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Criado em",
    )

    def __str__(self):
        if self.pk:
            return (
                f"Anexo #{self.pk} - Recebimento "
                f"#{self.accountsReceivableReceipt_id}"
            )
        return "Anexo do recebimento"
