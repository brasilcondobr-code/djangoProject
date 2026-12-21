from django.conf import settings
from django.db import models


class CategoryPhone(models.Model):
    class Meta:
        app_label = 'parameters'
        verbose_name = '26. Categoria de Telefone'
        verbose_name_plural = '26. Categorias de Telefone'
        ordering = ['name']

    name = models.CharField(
        verbose_name='Nome',
        max_length=255,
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
        related_name='created_parameters_categoryphone',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário que criou o registro',
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='updated_parameters_categoryphone',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário de atualização',
    )

    def __str__(self):
        return self.name or '26. Categoria de Telefone'
