import logging

from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse

from domains.administrative.models import BankAccount, ChartOfAccount

logger = logging.getLogger(__name__)


def _get_condominium_id(request):
    raw_value = request.GET.get('condominium_id')
    if not raw_value:
        return None
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return None


@staff_member_required
def filter_bank_accounts_by_condominium(request):
    condominium_id = _get_condominium_id(request)
    if not condominium_id:
        return JsonResponse({'results': []}, status=400)

    try:
        accounts = BankAccount.objects.filter(
            condominium_id=condominium_id,
        ).select_related('bank').order_by('account_name')
        results = [
            {
                'id': account.pk,
                'text': f'{account.account_name} - {account.bank.bank_name}',
            }
            for account in accounts
        ]
        return JsonResponse({'results': results})
    except Exception as exc:
        logger.error(
            'Erro ao filtrar contas bancárias por condomínio %s: %s',
            condominium_id,
            exc,
            exc_info=True,
        )
        return JsonResponse({'results': []}, status=500)


@staff_member_required
def filter_chart_accounts_by_condominium(request):
    condominium_id = _get_condominium_id(request)
    if not condominium_id:
        return JsonResponse({'results': []}, status=400)

    try:
        accounts = ChartOfAccount.objects.filter(
            condominium_id=condominium_id,
        ).order_by('account_code')
        results = [
            {
                'id': account.pk,
                'text': f'{account.account_code} - {account.account_name}',
            }
            for account in accounts
        ]
        return JsonResponse({'results': results})
    except Exception as exc:
        logger.error(
            'Erro ao filtrar planos de contas por condomínio %s: %s',
            condominium_id,
            exc,
            exc_info=True,
        )
        return JsonResponse({'results': []}, status=500)
