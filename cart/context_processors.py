from .services import CartService


def cart_context(request):
    """
    Inyecta el carrito en el contexto de todos los templates.
    Usado en settings.py > TEMPLATES > context_processors.
    """
    cart = CartService.get_or_create_cart(request)
    return {
        'cart': cart,
        'cart_total_items': cart.total_items,
    }
