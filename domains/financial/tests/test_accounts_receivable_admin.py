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
    AccountsReceivableAdmin,
    AccountsReceivableReceiptInline,
)
from domains.financial.forms import AccountsReceivableForm
from domains.financial.models import (
    AccountsReceivable,
    AccountsReceivableAttachment,
    AccountsReceivableReceipt,
    AccountsReceivableReceiptAttachment,
)


@pytest.mark.django_db
class TestAccountsReceivableAdminConfiguration:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.model_admin = AccountsReceivableAdmin(
            AccountsReceivable, self.site
        )
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        return request

    def test_registered_in_default_admin_site(self):
        assert admin.site._registry[AccountsReceivable] is not None

    def test_form_and_inline(self):
        assert self.model_admin.form is AccountsReceivableForm
        assert (
            AccountsReceivableReceiptInline
            in self.model_admin.inlines
        )

    def test_list_display(self):
        assert self.model_admin.list_display == (
            "id",
            "condominium",
            "paymaster",
            "title",
            "receivedDate",
            "scope_display",
            "dueDate",
            "total_display",
            "balance_display",
            "status_display",
            "is_active",
        )

    def test_fieldsets_have_three_sections(self):
        names = [fieldset[0] for fieldset in self.model_admin.fieldsets]

        assert names == ["Principal", "Composição", "Auditoria"]

    def test_composition_fieldset_has_selection_and_table(self):
        fields = self.model_admin.fieldsets[1][1]["fields"]

        assert fields == ("receivableCollection", "composition_table")

    def test_jazzmin_section_order(self):
        assert self.model_admin.jazzmin_section_order == (
            "Principal",
            "Composição",
            "Recebimento",
            "Auditoria",
        )

    def test_readonly_fields(self):
        readonly = self.model_admin.readonly_fields

        for field in (
            "receivedDate",
            "totalAmount",
            "balance",
            "status_display",
            "errorStatus",
            "composition_table",
            "created_by",
            "updated_by",
        ):
            assert field in readonly

    def test_actions(self):
        assert self.model_admin.actions == (
            "atualizar_contas_receber",
            "efetuar_recebimento",
            "excluir_contas_receber",
        )

    def test_delete_selected_is_removed(self, _user):
        actions = self.model_admin.get_actions(self._request(_user))

        assert "delete_selected" not in actions
        assert "atualizar_contas_receber" in actions
        assert "efetuar_recebimento" in actions

    def test_display_methods(self, _accounts_receivable):
        assert (
            self.model_admin.scope_display(_accounts_receivable)
            == "Janeiro/2026"
        )
        assert (
            self.model_admin.total_display(_accounts_receivable) == "935,00"
        )
        assert (
            self.model_admin.balance_display(_accounts_receivable)
            == "935,00"
        )
        assert (
            self.model_admin.status_display(_accounts_receivable)
            == "A vencer"
        )
        assert self.model_admin.status_display() == "A vencer"

    def test_display_methods_without_values(self):
        receivable = AccountsReceivable()

        assert self.model_admin.scope_display(receivable) == "-"
        assert self.model_admin.total_display(receivable) == "-"
        assert self.model_admin.composition_table() == "-"
        assert self.model_admin.composition_table(receivable) == "-"

    def test_composition_table_without_collections(
        self, _accounts_receivable
    ):
        html = self.model_admin.composition_table(
            _accounts_receivable
        )

        assert "Nenhuma cobrança vinculada." in html

    def test_composition_table_lists_linked_collections(
        self, _accounts_receivable, _collection, _collection_two
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])
        _collection_two.accountsReceivable = _accounts_receivable
        _collection_two.save(update_fields=["accountsReceivable"])

        html = self.model_admin.composition_table(
            _accounts_receivable
        )

        assert 'id="receivableCollection"' in html
        assert "table-responsive" in html
        assert "<th>ID</th>" in html
        assert "<th>Condomínio/Unidade</th>" in html
        assert "<th>Data da cobrança</th>" in html
        assert "<th>Competência</th>" in html
        assert "<th>Título</th>" in html
        assert "<th>Valor</th>" in html
        assert f"<td>{_collection.pk}</td>" in html
        assert "Taxa condominial" in html
        assert "Fundo de reserva" in html
        assert "05/01/2026" in html
        assert "Janeiro/2026" in html
        assert "905,00" in html
        assert "text-truncate" in html
        assert "aria-label=" in html
        assert 'title="Taxa condominial"' in html

    def test_file_method_lists_attachments(
        self, _accounts_receivable, _user
    ):
        AccountsReceivableAttachment.objects.create(
            accountsReceivable=_accounts_receivable,
            file=SimpleUploadedFile("anexo.pdf", b"conteudo"),
            created_by=_user,
        )

        rendered = self.model_admin.file(_accounts_receivable)

        assert "anexo.pdf" in rendered
        assert "/media/financial/accountsReceivable/" in rendered

    def test_file_method_without_attachments(self, _accounts_receivable):
        assert self.model_admin.file(_accounts_receivable) == "-"


@pytest.mark.django_db
class TestAccountsReceivableAdminPermissions:

    @pytest.fixture(autouse=True)
    def setup(self):
        self.site = AdminSite()
        self.model_admin = AccountsReceivableAdmin(
            AccountsReceivable, self.site
        )
        self.factory = RequestFactory()

    def _request(self, user):
        request = self.factory.get("/admin/")
        request.user = user
        return request

    def test_to_be_won_can_be_changed_and_deleted(
        self, _user, _accounts_receivable
    ):
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _accounts_receivable
        ) is True
        assert self.model_admin.has_delete_permission(
            request, _accounts_receivable
        ) is True

    def test_expired_cannot_be_changed_or_deleted(
        self, _user, _expired_accounts_receivable
    ):
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _expired_accounts_receivable
        ) is False
        assert self.model_admin.has_delete_permission(
            request, _expired_accounts_receivable
        ) is False

    def test_inactive_cannot_be_changed_but_can_be_deleted(
        self, _user, _accounts_receivable
    ):
        _accounts_receivable.is_active = False
        _accounts_receivable.save(update_fields=["is_active"])
        request = self._request(_user)

        assert self.model_admin.has_change_permission(
            request, _accounts_receivable
        ) is False
        assert self.model_admin.has_delete_permission(
            request, _accounts_receivable
        ) is True

    def test_receivable_with_receipt_cannot_be_deleted(
        self, _user, _accounts_receivable_receipt
    ):
        receivable = _accounts_receivable_receipt.accountsReceivable
        request = self._request(_user)

        assert self.model_admin.has_delete_permission(
            request, receivable
        ) is False

    def test_receivable_with_collection_cannot_be_deleted(
        self, _user, _accounts_receivable, _collection
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])
        request = self._request(_user)

        assert self.model_admin.has_delete_permission(
            request, _accounts_receivable
        ) is False

    def test_staff_without_permission_cannot_change(
        self, _staff_user, _accounts_receivable
    ):
        request = self._request(_staff_user)

        assert self.model_admin.has_change_permission(
            request, _accounts_receivable
        ) is False


@pytest.mark.django_db
class TestAccountsReceivableAdminIntegration:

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
            "title": "Aluguel de salão",
            "scope": "05-2026",
            "dueDate": "2099-05-10",
            "documentNumber": "REC-001",
            "originalValue": "1.000,00",
            "discountPercent": "10,00",
            "penaltyPercent": "2,00",
            "feesPercent": "1,00",
            "chargesPercent": "0,50",
            "chartOfAccounts": chart_account.pk,
            "cashAccount": "",
            "is_active": "on",
            "receipts-TOTAL_FORMS": "0",
            "receipts-INITIAL_FORMS": "0",
            "receipts-MIN_NUM_FORMS": "0",
            "receipts-MAX_NUM_FORMS": "1000",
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
        self, _client, _user, _accounts_receivable
    ):
        _client.force_login(_user)

        response = _client.get(
            reverse("admin:financial_accountsreceivable_changelist")
        )

        assert response.status_code == 200
        assert "Contas a Receber" in response.content.decode()

    def test_add_page_renders(self, _client, _user):
        _client.force_login(_user)

        response = _client.get(
            reverse("admin:financial_accountsreceivable_add")
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "accounts_receivable_admin.js" in content
        assert "Composição" in content
        assert 'name="receivableCollection"' in content
        assert "Recebimento" in content
        assert "Auditoria" in content
        expected_date = date_format(
            timezone.localdate(), "DATE_FORMAT"
        )
        assert expected_date in content

    def test_tab_order_places_composicao_after_principal(
        self, _client, _user
    ):
        _client.force_login(_user)

        response = _client.get(
            reverse("admin:financial_accountsreceivable_add")
        )

        assert response.status_code == 200
        content = response.content.decode()
        nav = content.split('id="jazzy-tabs"', 1)[1].split("</ul>", 1)[0]
        assert nav.index("Principal") < nav.index("Composição")
        assert nav.index("Composição") < nav.index("Recebimento")
        assert nav.index("Recebimento") < nav.index("Auditoria")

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
            reverse("admin:financial_accountsreceivable_add"),
            self._payload(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
            ),
        )

        assert response.status_code == 302, response.content
        receivable = AccountsReceivable.objects.get(
            scope=date(2026, 5, 1)
        )
        assert receivable.receivedDate == timezone.localdate()
        assert receivable.status == AccountsReceivable.Status.TO_BE_WON
        assert receivable.totalAmount == Decimal("935.00")
        assert receivable.balance == Decimal("935.00")
        assert receivable.created_by == _user
        assert receivable.attachments.count() == 1

    def test_add_without_attachment_is_allowed(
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
            reverse("admin:financial_accountsreceivable_add"),
            self._payload(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                file="",
            ),
        )

        assert response.status_code == 302, response.content
        receivable = AccountsReceivable.objects.get(
            scope=date(2026, 5, 1)
        )
        assert receivable.attachments.count() == 0

    def test_add_with_receipt_updates_balance(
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
                "receipts-TOTAL_FORMS": "1",
                "receipts-INITIAL_FORMS": "0",
                "receipts-0-financialTransaction": (
                    _financial_transaction.pk
                ),
                "receipts-0-creditDate": "2026-05-10",
                "receipts-0-amountCredit": "40,00",
                "receipts-0-fileCredit": SimpleUploadedFile(
                    "comprovante.pdf",
                    b"conteudo",
                    content_type="application/pdf",
                ),
            },
        )

        response = _client.post(
            reverse("admin:financial_accountsreceivable_add"),
            payload,
        )

        assert response.status_code == 302, response.content
        receivable = AccountsReceivable.objects.get(
            scope=date(2026, 5, 1)
        )
        assert receivable.totalAmount == Decimal("100.00")
        assert receivable.balance == Decimal("60.00")
        assert receivable.status == AccountsReceivable.Status.PARTIAL
        assert receivable.receipts.count() == 1
        receipt = receivable.receipts.get()
        assert receipt.attachments.count() == 1

    def test_add_rejects_receipt_above_total(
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
                "receipts-TOTAL_FORMS": "1",
                "receipts-INITIAL_FORMS": "0",
                "receipts-0-financialTransaction": (
                    _financial_transaction.pk
                ),
                "receipts-0-creditDate": "2026-05-10",
                "receipts-0-amountCredit": "150,00",
            },
        )

        response = _client.post(
            reverse("admin:financial_accountsreceivable_add"),
            payload,
        )

        assert response.status_code == 200
        assert not AccountsReceivable.objects.filter(
            scope=date(2026, 5, 1)
        ).exists()
        formset = response.context["inline_admin_formsets"][0].formset
        assert any(
            "excede o saldo" in str(error)
            for error in formset.non_form_errors()
        )

    def test_add_with_collection_links_collection(
        self,
        _client,
        _user,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _collection,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountsreceivable_add"),
            self._payload(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                receivableCollection=[_collection.pk],
            ),
        )

        assert response.status_code == 302, response.content
        receivable = AccountsReceivable.objects.get(
            scope=date(2026, 5, 1)
        )
        _collection.refresh_from_db()
        assert _collection.accountsReceivable_id == receivable.pk
        assert _collection.updated_by == _user

    def test_add_rejects_collection_from_other_condominium(
        self,
        _client,
        _user,
        _condo,
        _entity,
        _chart_account,
        _financial_transaction,
        _collection_other_condo,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountsreceivable_add"),
            self._payload(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                receivableCollection=[_collection_other_condo.pk],
            ),
        )

        assert response.status_code == 200
        errors = response.context["adminform"].form.errors
        assert "receivableCollection" in errors
        assert not AccountsReceivable.objects.filter(
            scope=date(2026, 5, 1)
        ).exists()
        _collection_other_condo.refresh_from_db()
        assert _collection_other_condo.accountsReceivable_id is None

    def test_add_rejects_manipulated_collection_id(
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
            reverse("admin:financial_accountsreceivable_add"),
            self._payload(
                _condo,
                _entity,
                _chart_account,
                _financial_transaction,
                receivableCollection=["999999", "invalido"],
            ),
        )

        assert response.status_code == 200
        errors = response.context["adminform"].form.errors
        assert "receivableCollection" in errors
        assert not AccountsReceivable.objects.filter(
            scope=date(2026, 5, 1)
        ).exists()

    def test_change_links_and_unlinks_collection_without_deleting(
        self,
        _client,
        _user,
        _accounts_receivable,
        _financial_transaction,
        _collection,
    ):
        _client.force_login(_user)
        url = reverse(
            "admin:financial_accountsreceivable_change",
            args=[_accounts_receivable.pk],
        )
        payload = self._payload(
            _accounts_receivable.condominium,
            _accounts_receivable.paymaster,
            _accounts_receivable.chartOfAccounts,
            _financial_transaction,
            receivableCollection=[_collection.pk],
        )

        response = _client.post(url, payload)

        assert response.status_code == 302, response.content
        _collection.refresh_from_db()
        assert (
            _collection.accountsReceivable_id
            == _accounts_receivable.pk
        )

        payload = self._payload(
            _accounts_receivable.condominium,
            _accounts_receivable.paymaster,
            _accounts_receivable.chartOfAccounts,
            _financial_transaction,
            receivableCollection=[],
        )
        response = _client.post(url, payload)

        assert response.status_code == 302, response.content
        _collection.refresh_from_db()
        assert _collection.accountsReceivable_id is None
        assert _collection.pk is not None

    def test_change_rejects_collection_linked_to_other_receivable(
        self,
        _client,
        _user,
        _accounts_receivable,
        _partial_accounts_receivable,
        _financial_transaction,
        _collection,
    ):
        _collection.accountsReceivable = _partial_accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])
        _client.force_login(_user)

        response = _client.post(
            reverse(
                "admin:financial_accountsreceivable_change",
                args=[_accounts_receivable.pk],
            ),
            self._payload(
                _accounts_receivable.condominium,
                _accounts_receivable.paymaster,
                _accounts_receivable.chartOfAccounts,
                _financial_transaction,
                receivableCollection=[_collection.pk],
            ),
        )

        assert response.status_code == 200
        errors = response.context["adminform"].form.errors
        assert "receivableCollection" in errors
        _collection.refresh_from_db()
        assert (
            _collection.accountsReceivable_id
            == _partial_accounts_receivable.pk
        )

    def test_change_page_renders(
        self,
        _client,
        _user,
        _accounts_receivable,
    ):
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountsreceivable_change",
                args=[_accounts_receivable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert 'name="originalValue"' in content
        assert 'name="receivableCollection"' in content
        assert "receipts-TOTAL_FORMS" in content

    def test_change_page_composition_lists_linked_collections(
        self,
        _client,
        _user,
        _accounts_receivable,
        _collection,
    ):
        _collection.accountsReceivable = _accounts_receivable
        _collection.save(update_fields=["accountsReceivable"])
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountsreceivable_change",
                args=[_accounts_receivable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert 'id="receivableCollection"' in content
        assert "Taxa condominial" in content
        assert "Janeiro/2026" in content
        assert "905,00" in content

    def test_change_page_renders_read_only_for_received(
        self,
        _client,
        _user,
        _received_accounts_receivable,
    ):
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountsreceivable_change",
                args=[_received_accounts_receivable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "Composição" in content
        assert "Recebimento" in content
        assert 'name="receivableCollection"' not in content
        assert 'name="receipts-0-financialTransaction"' not in content

    def test_change_page_displays_account_attachments(
        self,
        _client,
        _user,
        _accounts_receivable,
    ):
        AccountsReceivableAttachment.objects.create(
            accountsReceivable=_accounts_receivable,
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
                "admin:financial_accountsreceivable_change",
                args=[_accounts_receivable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "anexo-principal-visualizacao.pdf" in content

    def test_change_page_displays_receipt_attachments(
        self,
        _client,
        _user,
        _accounts_receivable_receipt,
    ):
        AccountsReceivableReceiptAttachment.objects.create(
            accountsReceivableReceipt=_accounts_receivable_receipt,
            file=SimpleUploadedFile(
                "comprovante-recebimento.pdf",
                b"conteudo",
                content_type="application/pdf",
            ),
            created_by=_user,
        )
        receivable = _accounts_receivable_receipt.accountsReceivable
        _client.force_login(_user)

        response = _client.get(
            reverse(
                "admin:financial_accountsreceivable_change",
                args=[receivable.pk],
            )
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "comprovante-recebimento.pdf" in content

    def test_change_recalculates_values(
        self,
        _client,
        _user,
        _accounts_receivable,
        _financial_transaction,
    ):
        _client.force_login(_user)
        payload = self._payload(
            _accounts_receivable.condominium,
            _accounts_receivable.paymaster,
            _accounts_receivable.chartOfAccounts,
            _financial_transaction,
            originalValue="200,00",
            discountPercent="",
            penaltyPercent="",
            feesPercent="",
            chargesPercent="",
        )

        response = _client.post(
            reverse(
                "admin:financial_accountsreceivable_change",
                args=[_accounts_receivable.pk],
            ),
            payload,
        )

        assert response.status_code == 302, response.content
        _accounts_receivable.refresh_from_db()
        assert _accounts_receivable.totalAmount == Decimal("200.00")
        assert _accounts_receivable.balance == Decimal("200.00")

    def test_change_page_blocks_received(
        self,
        _client,
        _user,
        _received_accounts_receivable,
        _financial_transaction,
    ):
        _client.force_login(_user)
        payload = self._payload(
            _received_accounts_receivable.condominium,
            _received_accounts_receivable.paymaster,
            _received_accounts_receivable.chartOfAccounts,
            _financial_transaction,
            originalValue="200,00",
        )

        response = _client.post(
            reverse(
                "admin:financial_accountsreceivable_change",
                args=[_received_accounts_receivable.pk],
            ),
            payload,
        )

        assert response.status_code == 403

    def test_delete_to_be_won(
        self,
        _client,
        _user,
        _accounts_receivable,
    ):
        _client.force_login(_user)
        pk = _accounts_receivable.pk

        response = _client.post(
            reverse(
                "admin:financial_accountsreceivable_delete",
                args=[pk],
            ),
            {"post": "yes"},
        )

        assert response.status_code == 302
        assert not AccountsReceivable.objects.filter(pk=pk).exists()

    def test_receipt_page_renders(
        self,
        _client,
        _user,
        _accounts_receivable,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountsreceivable_changelist"),
            {
                "action": "efetuar_recebimento",
                "_selected_action": [str(_accounts_receivable.pk)],
            },
        )

        assert response.status_code == 200
        content = response.content.decode()
        assert "Efetuar recebimento" in content
        assert "accounts_receivable_payment_admin.js" in content

    def test_receipt_action_creates_receipt(
        self,
        _client,
        _user,
        _accounts_receivable,
        _financial_transaction,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountsreceivable_changelist"),
            {
                "action": "efetuar_recebimento",
                "_selected_action": [str(_accounts_receivable.pk)],
                "apply": "1",
                "accountsReceivable": str(_accounts_receivable.pk),
                "financialTransaction": str(_financial_transaction.pk),
                "creditDate": "2026-01-20",
                "amountCredit": "400,00",
                "fileCredit": SimpleUploadedFile(
                    "comprovante.pdf",
                    b"conteudo",
                    content_type="application/pdf",
                ),
            },
        )

        assert response.status_code == 302
        _accounts_receivable.refresh_from_db()
        assert _accounts_receivable.balance == Decimal("535.00")
        assert _accounts_receivable.status == AccountsReceivable.Status.PARTIAL
        receipt = AccountsReceivableReceipt.objects.get(
            accountsReceivable=_accounts_receivable
        )
        assert receipt.attachments.count() == 1

    def test_receipt_action_rejects_above_balance(
        self,
        _client,
        _user,
        _accounts_receivable,
        _financial_transaction,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountsreceivable_changelist"),
            {
                "action": "efetuar_recebimento",
                "_selected_action": [str(_accounts_receivable.pk)],
                "apply": "1",
                "accountsReceivable": str(_accounts_receivable.pk),
                "financialTransaction": str(_financial_transaction.pk),
                "creditDate": "2026-01-20",
                "amountCredit": "1.000,00",
            },
        )

        assert response.status_code == 200
        assert not AccountsReceivableReceipt.objects.filter(
            accountsReceivable=_accounts_receivable
        ).exists()

    def test_action_update_accounts_receivable(
        self,
        _client,
        _user,
        _accounts_receivable,
        _received_accounts_receivable,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountsreceivable_changelist"),
            {
                "action": "atualizar_contas_receber",
                "_selected_action": [
                    str(_accounts_receivable.pk),
                    str(_received_accounts_receivable.pk),
                ],
            },
        )

        assert response.status_code == 302
        _received_accounts_receivable.refresh_from_db()
        assert "Recebido" in _received_accounts_receivable.errorStatus

    def test_action_delete_accounts_receivable(
        self,
        _client,
        _user,
        _accounts_receivable,
        _received_accounts_receivable,
    ):
        _client.force_login(_user)

        response = _client.post(
            reverse("admin:financial_accountsreceivable_changelist"),
            {
                "action": "excluir_contas_receber",
                "_selected_action": [
                    str(_accounts_receivable.pk),
                    str(_received_accounts_receivable.pk),
                ],
            },
        )

        assert response.status_code == 302
        assert not AccountsReceivable.objects.filter(
            pk=_accounts_receivable.pk
        ).exists()
        assert AccountsReceivable.objects.filter(
            pk=_received_accounts_receivable.pk
        ).exists()
