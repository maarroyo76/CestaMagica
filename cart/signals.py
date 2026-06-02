from allauth.account.signals import user_logged_in
from django.dispatch import receiver
from .services import CartService


@receiver(user_logged_in)
def merge_cart_on_login(sender, request, user, **kwargs):
    """
    Al hacer login con allauth, fusiona el carrito anónimo
    con el carrito del usuario autenticado.
    """
    CartService.merge_cart_on_login(request, user)
