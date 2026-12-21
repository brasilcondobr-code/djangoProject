from django.conf import settings
from django.db import models

class TypesVisitorRestrictions(models.Model):
    class Meta:
        app_label = 'parameters'
        ordering = ['description']
        verbose_name = "05. Tipo de Restrição/Visitante"
        verbose_name_plural = "05. Tipos de Restrição/Visitantes"
        unique_together = ['description']
        db_table = 'parameters_typesvisitorrestrictions'

    description = models.CharField(max_length=100, unique=True, null=False, blank=False, verbose_name="Tipo de Restrição")
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Data de Criação")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Data de Atualização")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='created_parameters_typesvisitorrestrictions',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário que criou o registro',
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name='updated_parameters_typesvisitorrestrictions',
        null=True,
        blank=True,
        editable=False,
        verbose_name='Usuário de atualização',
    )
    
    def __str__(self):
        return self.description
