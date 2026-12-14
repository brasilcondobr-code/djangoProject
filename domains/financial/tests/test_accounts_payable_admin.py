from datetime import date
from decimal import Decimal

import pytest
from django.contrib import admin
from django.contrib.admin.sites import AdminSite
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone
from django.utils.formats import date_format

from domains.financial.admin import (
    AccountsPayableAdmin,
    AccountsPayablePaymentInline,
)
from domains.financial.forms import AccountsPayableForm
from domains.financial.models import (
    AccountsPayable,
    AccountsPayableAttachment,
    AccountsPayablePayment,
    AccountsPayablePaymentAttachment,
)


@pytest.mark.django_db
class TestAccountsPayableAdminConfiguration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.model_admin = AccountsPayableAdmin(AccountsPayable, self.site)
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        return request

    def test_registered_in_default_admin_site(self):
        assert admin.site._registry[AccountsPayable] is not None

    def test_form_and_inline(self):
        assert self.model_admin.form is AccountsPayableForm
        assert AccountsPayablePaymentInline in self.model_admin.inlines

    def test_list_display(self):
        assert self.model_admin.list_display == (
            "id",
            "condominium",
            "paymaster",
            "title",
            "recordDate",
            "scope_display",
            "dueDate",
            "total_display",
            "balance_display",
            "status_display",
            "is_active",
        )

    def test_fieldsets_have_two_sections(self):
        names = [fieldset[0] for fieldset in self.model_admin.fieldsets]

        assert names == ["Principal", "Auditoria"]

    def test_jazzmin_section_order(self):
        assert self.model_admin.jazzmin_section_order == (
            "Principal",
            "Pagamento",
            "Auditoria",
        )

    def test_readonly_fields(self):
        readonly = self.model_admin.readonly_fields

        for field in (
            "recordDate",
            "totalAmount",
            "balance",
            "status_display",
            "errorStatus",
            "created_by",
            "updated_by",
        ):
            assert field in readonly

    def test_actions(self):
        assert self.model_admin.actions == (
            "atualizar_contas_pagar",
            "efetuar_pagamento",
            "excluir_contas_pagar",
        )

    def test_delete_selected_is_removed(self, _user):
        actions = self.model_admin.get_actions(self._request(_user))

        assert "delete_selected" not in actions
        assert "atualizar_contas_pagar" in actions
        assert "efetuar_pagamento" in actions

    def test_display_methods(self, _accounts_payable):
        assert (
            self.model_admin.scope_display(_accounts_payable)
            == "Janeiro/2026"
        )
        assert (
            self.model_admin.total_display(_accounts_payable) == "935,00"
        )
        assert (
            self.model_admin.balance_display(_accounts_payable) == "935,00"
        )
        assert (
            self.model_admin.status_display(_accounts_payable)
            == "A vencer"
        )
        assert self.model_admin.status_display() == "A vencer"

    def test_display_methods_without_values(self):
        payable = AccountsPayable()

        assert self.model_admin.scope_display(payable) == "-"
        assert self.model_admin.total_display(payable) == "-"


@pytest.mark.django_db
class TestAccountsPayableAdminPermissions:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.model_admin = AccountsPayableAdmin(AccountsPayable, self.site)
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        return request

    def test_to_be_won_can_be_changed_and_deleted(
        self, _user, _accounts_payable
    ):
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _accounts_payable
        ) is True
        assert self.model_admin.has_delete_permission(
            request, _accounts_payable
        ) is True

    def test_expired_cannot_be_changed_or_deleted(
        self, _user, _expired_accounts_payable
    ):
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _expired_accounts_payable
        ) is False
        assert self.model_admin.has_delete_permission(
            request, _expired_accounts_payable
        ) is False

    def test_inactive_cannot_be_changed_but_can_be_deleted(
        self, _user, _accounts_payable
    ):
        _accounts_payable.is_active = False
        _accounts_payable.save(update_fields=["is_active"])
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _accounts_payable
        ) is False
        assert self.model_admin.has_delete_permission(
            request, _accounts_payable
        ) is True

    def test_payable_with_payment_cannot_be_deleted(
        self, _user, _accounts_payable_payment
    ):
        payable = _accounts_payable_payment.accountsPayable
        request = self._request(_user)

        assert self.model_admin.has_delete_permission(
            request, payable
        ) is False

    def test_staff_without_permission_cannot_change(
        self, _staff_user, _accounts_payable
    ):
        request = self._request(_staff_user)

        assert self.model_admin.has_change_permission(
            request, _accounts_payable
        ) is False


@pytest.mark.django_db
class TestAccountsPayableAdminIntegration:

    def _payload(
        self,
        condo,
        entity,
        chart_account,
        transaction,
        **overrides,
    ):
        payload = {
            "condominium": condo.pk,
            "paymaster": entity.pk,
            "financialOperations": transaction.pk,
            "title": "Energia elétrica",
            "scope": "05-2026",
            "dueDate": "2099-05-10",
            "documentNumber": "NF-001",
            "originalValue": "1.000,00",
            "discountPercent": "10,00",
            "penaltyPercent": "2,00",
            "feesPercent": "1,00",
            "chargesPercent": "0,50",
            "chartOfAccounts": chart_account.pk,
            "cashAccount": "",
            "is_active": "on",
            "payments-TOTAL_FORMS": "0",
            "payments-INITIAL_FORMS": "0",
            "payments-MIN_NUM_FORMS": "0",
            "payments-MAX_NUM_FORMS": "1000",
            "file": SimpleUploadedFile(
                "documento.pdf",
                b"conteudo",
                content_type="application/pdf",
            ),
            "_save": "Salvar",
        }
        payload.update(overrides)
        return payload

    def test_changelist_renders(
        self, _client, _user, _accounts_payable
    ):
        _client.force_login(_user)

        response = _client.get(
            reverse("admin:financial_accountspayable_changelist")
        )

        assert response.status_code == 200
        assert "Contas a Pagar" in response.content.decode()

    def test_add_page_renders(self, _client, _user):
        _client.force_login(_user)

        response = _client.get(
            reverse("admin:financial_accountspayable_add")
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "accounts_payable_admin.js" in content
        assert "Pagamento" in content
        assert "Auditoria" in content
        expected_date = date_format(
            timezone.localdate(), "DATE_FORMAT"
        )
        assert expected_date in content

    def test_tab_order_places_auditoria_last(self, _client, _user):
        _client.force_login(_user)

        response = _client.get(
            reverse("admin:financial_accountspayable_add")
        )

        assert response.status_code == 200
        content = response.content.decode()
        nav = content.split('id="jazzy-tabs"', 1)[1].split("</ul>", 1)[0]
        assert nav.index("Principal") < nav.index("Pagamento")
        assert nav.index("Pagamento") < nav.index("Auditoria")

    def test_add_sets_server_fields(
        self,
        _client,
        _user,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountspayable_add"),
            self._payload(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
            ),
        )

        assert response.status_code == 302, response.content
        payable = AccountsPayable.objects.get(scope=date(2026, 5, 1))
        assert payable.recordDate is not None
        assert payable.status == AccountsPayable.Status.TO_BE_WON
        assert payable.totalAmount == Decimal("935.00")
        assert payable.balance == Decimal("935.00")
        assert payable.created_by == _user

    def test_add_with_payment_updates_balance(
        self,
        _client,
        _user,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        _client.force_login(_user)
        payload = self._payload(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            originalValue="100,00",
            discountPercent="",
            penaltyPercent="",
            feesPercent="",
            chargesPercent="",
            **{
                "payments-TOTAL_FORMS": "1",
                "payments-INITIAL_FORMS": "0",
                "payments-0-financialTransaction": (
                    _financial_transaction.pk
                ),
                "payments-0-creditDate": "2026-05-10",
                "payments-0-amountCredit": "40,00",
                "payments-0-fileCredit": SimpleUploadedFile(
                    "comprovante.pdf",
                    b"conteudo",
                    content_type="application/pdf",
                ),
            },
        )

        response = _client.post(
            reverse("admin:financial_accountspayable_add"),
            payload,
        )

        assert response.status_code == 302, response.content
        payable = AccountsPayable.objects.get(scope=date(2026, 5, 1))
        assert payable.totalAmount == Decimal("100.00")
        assert payable.balance == Decimal("60.00")
        assert payable.status == AccountsPayable.Status.PARTIAL
        assert payable.payments.count() == 1

    def test_add_rejects_payment_above_total(
        self,
        _client,
        _user,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
    ):
        _client.force_login(_user)
        payload = self._payload(
            _condo,
            _entity,
            _chart_account,
            _financial_transaction,
            originalValue="100,00",
            discountPercent="",
            penaltyPercent="",
            feesPercent="",
            chargesPercent="",
            **{
                "payments-TOTAL_FORMS": "1",
                "payments-INITIAL_FORMS": "0",
                "payments-0-financialTransaction": (
                    _financial_transaction.pk
                ),
                "payments-0-creditDate": "2026-05-10",
                "payments-0-amountCredit": "150,00",
                "payments-0-fileCredit": SimpleUploadedFile(
                    "comprovante.pdf",
                    b"conteudo",
                    content_type="application/pdf",
                ),
            },
        )

        response = _client.post(
            reverse("admin:financial_accountspayable_add"),
            payload,
        )

        assert response.status_code == 200
        assert not AccountsPayable.objects.filter(
            scope=date(2026, 5, 1)
        ).exists()
        formset = response.context["inline_admin_formsets"][0].formset
        assert any(
            "excede o saldo" in str(error)
            for error in formset.non_form_errors()
        )

    def test_change_page_renders(
        self,
        _client,
        _user,
        _accounts_payable,
    ):
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountspayable_change",
                args=[_accounts_payable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert 'name="originalValue"' in content
        assert "payments-TOTAL_FORMS" in content

    def test_change_page_renders_read_only_for_expired(
        self,
        _client,
        _user,
        _paid_accounts_payable,
    ):
        """Página de visualização de conta não editável não pode falhar.

        Regressão do ``KeyError: 'financialTransaction'``: em modo somente
        leitura o Admin remove todos os campos do inline de pagamentos.
        """
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountspayable_change",
                args=[_paid_accounts_payable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "Pagamento" in content
        assert 'name="payments-0-financialTransaction"' not in content

    def test_change_page_displays_account_attachments(
        self,
        _client,
        _user,
        _accounts_payable,
    ):
        """O campo "Anexos" deve listar os arquivos já enviados."""
        AccountsPayableAttachment.objects.create(
            accountsPayable=_accounts_payable,
            file=SimpleUploadedFile(
                "anexo-principal-visualizacao.pdf",
                b"conteudo",
                content_type="application/pdf",
            ),
            created_by=_user,
        )
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountspayable_change",
                args=[_accounts_payable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "anexo-principal-visualizacao.pdf" in content

    def test_change_page_displays_account_attachments_read_only(
        self,
        _client,
        _user,
        _paid_accounts_payable,
    ):
        """Conta somente leitura também deve listar os anexos do cadastro."""
        AccountsPayableAttachment.objects.create(
            accountsPayable=_paid_accounts_payable,
            file=SimpleUploadedFile(
                "anexo-conta-somente-leitura.pdf",
                b"conteudo",
                content_type="application/pdf",
            ),
            created_by=_user,
        )
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountspayable_change",
                args=[_paid_accounts_payable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "anexo-conta-somente-leitura.pdf" in content

    def test_change_page_displays_payment_attachments(
        self,
        _client,
        _user,
        _paid_accounts_payable,
    ):
        """O campo "Arquivo do Documento" deve listar os anexos do pagamento."""
        payment = _paid_accounts_payable.payments.get()
        AccountsPayablePaymentAttachment.objects.create(
            accountsPayablePayment=payment,
            file=SimpleUploadedFile(
                "comprovante-pagamento-visualizacao.pdf",
                b"conteudo",
                content_type="application/pdf",
            ),
            created_by=_user,
        )
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountspayable_change",
                args=[_paid_accounts_payable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "comprovante-pagamento-visualizacao.pdf" in content
        assert "/media/financial/accountsPayable/" in content

    def test_change_page_blocks_expired(
        self,
        _client,
        _user,
        _expired_accounts_payable,
        _financial_transaction,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse(
                "admin:financial_accountspayable_change",
                args=[_expired_accounts_payable.pk],
            ),
            self._payload(
                _expired_accounts_payable.condominium,
                _expired_accounts_payable.paymaster,
                _expired_accounts_payable.chartOfAccounts,
                _financial_transaction,
                scope="02-2026",
                dueDate="2020-02-10",
            ),
        )

        assert response.status_code == 403
        _expired_accounts_payable.refresh_from_db()
        assert (
            _expired_accounts_payable.status
            == AccountsPayable.Status.EXPIRED
        )

    def test_change_recalculates_values(
        self,
        _client,
        _user,
        _accounts_payable,
        _financial_transaction,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse(
                "admin:financial_accountspayable_change",
                args=[_accounts_payable.pk],
            ),
            self._payload(
                _accounts_payable.condominium,
                _accounts_payable.paymaster,
                _accounts_payable.chartOfAccounts,
                _financial_transaction,
                scope="01-2026",
                dueDate="2099-01-10",
                originalValue="200,00",
                discountPercent="0,00",
                penaltyPercent="",
                feesPercent="",
                chargesPercent="",
            ),
        )

        assert response.status_code == 302, response.content
        _accounts_payable.refresh_from_db()
        assert _accounts_payable.totalAmount == Decimal("200.00")
        assert _accounts_payable.balance == Decimal("200.00")
        assert _accounts_payable.updated_by == _user

    def test_delete_to_be_won(
        self, _client, _user, _accounts_payable
    ):
        _client.force_login(_user)
        pk = _accounts_payable.pk

        response = _client.post(
            reverse(
                "admin:financial_accountspayable_delete", args=[pk]
            ),
            {"post": "yes"},
        )

        assert response.status_code == 302
        assert not AccountsPayable.objects.filter(pk=pk).exists()

    def test_payment_page_renders(
        self, _client, _user, _accounts_payable
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountspayable_changelist"),
            {
                "action": "efetuar_pagamento",
                "_selected_action": [str(_accounts_payable.pk)],
                "select_across": "0",
                "index": "0",
            },
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "Efetuar pagamento" in content
        assert f'value="{_accounts_payable.pk}"' in content
        assert "js/jquery.mask.min.js" in content
        assert "js/accounts_payable_payment_admin.js" in content
        assert 'class="form-control mask-currency"' in content
        assert 'inputmode="decimal"' in content

    def test_payment_action_creates_payment(
        self,
        _client,
        _user,
        _accounts_payable,
        _financial_transaction,
    ):
        _client.force_login(_user)
        payload = {
            "action": "efetuar_pagamento",
            "apply": "1",
            "_selected_action": [str(_accounts_payable.pk)],
            "accountsPayable": _accounts_payable.pk,
            "financialTransaction": _financial_transaction.pk,
            "creditDate": "2026-01-20",
            "amountCredit": "400,00",
            "fileCredit": SimpleUploadedFile(
                "comprovante.pdf",
                b"conteudo",
                content_type="application/pdf",
            ),
        }

        response = _client.post(
            reverse("admin:financial_accountspayable_changelist"),
            payload,
        )

        assert response.status_code == 302
        payment = AccountsPayablePayment.objects.get(
            accountsPayable=_accounts_payable
        )
        assert payment.amountCredit == Decimal("400.00")
        _accounts_payable.refresh_from_db()
        assert (
            _accounts_payable.status
            == AccountsPayable.Status.PARTIAL
        )
        assert _accounts_payable.balance == Decimal("535.00")

    def test_payment_action_rejects_above_balance(
        self,
        _client,
        _user,
        _accounts_payable,
        _financial_transaction,
    ):
        _client.force_login(_user)
        payload = {
            "action": "efetuar_pagamento",
            "apply": "1",
            "_selected_action": [str(_accounts_payable.pk)],
            "accountsPayable": _accounts_payable.pk,
            "financialTransaction": _financial_transaction.pk,
            "creditDate": "2026-01-20",
            "amountCredit": "1.000,00",
            "fileCredit": SimpleUploadedFile(
                "comprovante.pdf",
                b"conteudo",
                content_type="application/pdf",
            ),
        }

        response = _client.post(
            reverse("admin:financial_accountspayable_changelist"),
            payload,
        )

        assert response.status_code == 200
        assert not AccountsPayablePayment.objects.filter(
            accountsPayable=_accounts_payable
        ).exists()
        assert "amountCredit" in response.context["form"].errors

    def test_action_update_accounts_payable(
        self, _client, _user, _accounts_payable
    ):
        _accounts_payable.dueDate = date(2020, 1, 10)
        _accounts_payable.save(update_fields=["dueDate"])
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountspayable_changelist"),
            {
                "action": "atualizar_contas_pagar",
                "_selected_action": [str(_accounts_payable.pk)],
                "select_across": "0",
                "index": "0",
            },
            follow=True,
        )

        assert response.status_code == 200
        _accounts_payable.refresh_from_db()
        assert (
            _accounts_payable.status == AccountsPayable.Status.EXPIRED
        )
        messages = [
            str(message) for message in response.context["messages"]
        ]
        assert any("atualizada" in message for message in messages)

    def test_action_delete_accounts_payable(
        self, _client, _user, _accounts_payable
    ):
        _client.force_login(_user)
        pk = _accounts_payable.pk

        response = _client.post(
            reverse("admin:financial_accountspayable_changelist"),
            {
                "action": "excluir_contas_pagar",
                "_selected_action": [str(pk)],
                "select_across": "0",
                "index": "0",
            },
            follow=True,
        )

        assert response.status_code == 200
        assert not AccountsPayable.objects.filter(pk=pk).exists()
