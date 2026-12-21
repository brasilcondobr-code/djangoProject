from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

class DocumentType(models.Model):
    description = models.CharField(
        verbose_name=_('Descrição'),
        max_length=255,
        unique=True,
        null=False,
        blank=False
    )
    is_active = models.BooleanField(
        verbose_name=_('Ativo'),
        default=True
    )
    created_at = models.DateTimeField(
        verbose_name=_('Criado em'),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        verbose_name=_('Atualizado em'),
        auto_now=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='created_parameters_documenttype',
        null=True,
        blank=True,
        editable=False,
        verbose_name=_('Usuário que criou o registro'),
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='updated_parameters_documenttype',
        null=True,
        blank=True,
        editable=False,
        verbose_name=_('Usuário de atualização'),
    )

    class Meta:
        verbose_name = _('Tipo de Documento')
        verbose_name_plural = _('07. Tipos de Documentos')
        unique_together = [
            ('description',),
        ]
        ordering = [
            'description'
        ]

    def __str__(self):
        return self.description
