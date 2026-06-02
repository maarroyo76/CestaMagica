from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from .models import UserProfile

User = get_user_model()


class UserService:
    """
    Lógica de negocio relacionada con usuarios y roles.
    Las views solo llaman a estos métodos — no contienen lógica propia.
    """

    @staticmethod
    def asignar_rol(user, rol: str) -> None:
        """Cambia el rol de un usuario y actualiza su Group de Django."""
        roles_validos = [r for r, _ in UserProfile.ROLE_CHOICES]
        if rol not in roles_validos:
            raise ValueError(f'Rol inválido: {rol}. Opciones: {roles_validos}')

        # Actualizar el UserProfile
        profile = user.profile
        profile.role = rol
        profile.save(update_fields=['role'])

        # Sincronizar con Django Groups
        user.groups.clear()
        grupo, _ = Group.objects.get_or_create(name=rol)
        user.groups.add(grupo)

    @staticmethod
    def completar_perfil(user, telefono: str) -> UserProfile:
        """Actualiza datos del perfil tras el registro de allauth."""
        profile = user.profile
        profile.telefono = telefono
        profile.save(update_fields=['telefono'])
        return profile
