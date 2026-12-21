from django.conf import settings
from django.db import models


class TopicOption(models.Model):
    class Meta:
        app_label = 'parameters'
        verbose_name = '24. Opção de Pauta'
        verbose_name_plural = '24. Opções de Pautas'
        ordering = ['description']
        db_table = 'parameters_topicoptions'

    description = models.CharField(
        verbose_name='Descrição',
        max_length=255,
        unique=True,
        null=False,
        blank=False,
    )

    is_active = models.BooleanField(
        verbose_name='Ativo',
        default=True,
    )

    created_at = models.DateTimeField(
        verbose_name='Criado em',
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        verbose_name='Atualizado em',
        auto_now=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='created_parameters_topicoption',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário que criou o registro',
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='updated_parameters_topicoption',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário de atualização',
    )

    def __str__(self):
        return self.description