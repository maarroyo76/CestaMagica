from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import UserProfile

User = get_user_model()


@receiver(post_save, sender=User)
def crear_perfil_usuario(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)
        grupo_cliente, _ = Group.objects.get_or_create(name='cliente')
        instance.groups.add(grupo_cliente)
        # Diferir el email para no bloquear la request de registro
        from django.db import transaction
        transaction.on_commit(lambda: _enviar_bienvenida(instance))


def _enviar_bienvenida(user):
    from .emails import enviar_bienvenida
    enviar_bienvenida(user)
