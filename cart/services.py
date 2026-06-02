from django.db import transaction
from catalog.models import Producto
from .models import Cart, CartItem


class CartService:
    """
    Toda la lógica del carrito vive aquí.
    Las views solo llaman a estos métodos.
    """

    @staticmethod
    def get_or_create_cart(request) -> Cart:
        """
        Devuelve el carrito del usuario autenticado o del anónimo (por session_key).
        Si el usuario acaba de hacer login y tiene carrito de sesión, los fusiona.
        """
        if request.user.is_authenticated:
            cart, _ = Cart.objects.get_or_create(user=request.user)
            return cart

        # Anónimo: usar session_key
        if not request.session.session_key:
            request.session.create()

        cart, _ = Cart.objects.get_or_create(
            user=None,
            session_key=request.session.session_key
        )
        return cart

    @staticmethod
    def merge_cart_on_login(request, user) -> None:
        """
        Al hacer login, fusiona el carrito anónimo con el del usuario.
        Llamado desde la señal allauth post_login.
        """
        session_key = request.session.session_key
        if not session_key:
            return

        try:
            carrito_anonimo = Cart.objects.get(user=None, session_key=session_key)
        except Cart.DoesNotExist:
            return

        carrito_usuario, _ = Cart.objects.get_or_create(user=user)

        with transaction.atomic():
            for item in carrito_anonimo.items.all():
                existing = CartItem.objects.filter(cart=carrito_usuario, producto=item.producto).first()
                if existing:
                    existing.quantity += item.quantity
                    existing.save(update_fields=['quantity'])
                else:
                    item.cart = carrito_usuario
                    item.save(update_fields=['cart'])

            carrito_anonimo.delete()

    @staticmethod
    def agregar(cart: Cart, producto: Producto, cantidad: int = 1) -> tuple[CartItem, str | None]:
        """
        Agrega cantidad al carrito.
        Retorna (item, error_msg). Si error_msg es None, todo bien.
        """
        if not producto.is_available:
            return None, 'Este producto no tiene stock disponible.'

        item, _ = CartItem.objects.get_or_create(cart=cart, producto=producto, defaults={'quantity': 0})
        nueva_cantidad = item.quantity + cantidad

        if nueva_cantidad > producto.stock_vendible:
            return item, (
                f'Stock insuficiente. Solo quedan '
                f'{producto.stock_vendible} unidades disponibles.'
            )

        item.quantity = nueva_cantidad
        item.save(update_fields=['quantity'])
        return item, None

    @staticmethod
    def decrementar(cart: Cart, producto: Producto) -> None:
        """Reduce en 1 la cantidad. Si llega a 0, elimina el item."""
        try:
            item = CartItem.objects.get(cart=cart, producto=producto)
            item.quantity -= 1
            if item.quantity < 1:
                item.delete()
            else:
                item.save(update_fields=['quantity'])
        except CartItem.DoesNotExist:
            pass

    @staticmethod
    def eliminar(cart: Cart, producto: Producto) -> None:
        CartItem.objects.filter(cart=cart, producto=producto).delete()

    @staticmethod
    def vaciar(cart: Cart) -> None:
        cart.items.all().delete()

    @staticmethod
    def serializar(cart: Cart) -> list[dict]:
        """Convierte el carrito a lista de dicts para respuestas JSON / templates."""
        items = []
        for item in cart.items.select_related('producto').all():
            items.append({
                'product_id': item.producto.id,
                'slug': item.producto.slug,
                'nombre': item.producto.nombre,
                'descripcion': item.producto.descripcion,
                'imagen': item.producto.imagen.url,
                'precio': item.producto.precio,
                'quantity': item.quantity,
                'subtotal': item.subtotal,
            })
        return items
