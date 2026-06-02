from django.db import transaction
from cart.models import Cart
from cart.services import CartService
from .models import Pedido, DetallePedido


class OrderService:
    """
    Toda la lógica de pedidos vive aquí.
    Las views solo llaman a estos métodos.
    """

    @staticmethod
    @transaction.atomic
    def confirmar_pedido(cart: Cart, usuario) -> tuple[Pedido, list[str]]:
        """
        Valida el carrito, descuenta stock y crea el Pedido con sus detalles.
        Retorna (pedido, errores). Si hay errores, la transacción se revierte.
        """
        from catalog.models import Producto

        errores = []
        items_procesados = []
        total = 0

        for item in cart.items.select_related('producto').select_for_update():
            producto = item.producto

            if not producto.is_available:
                errores.append(f"'{producto.nombre}' está sin stock.")
                continue

            if producto.stock_vendible < item.quantity:
                errores.append(
                    f"'{producto.nombre}': solo quedan {producto.stock_vendible} unidades disponibles."
                )
                continue

            precio = producto.precio_final
            subtotal = precio * item.quantity
            total += subtotal
            items_procesados.append({
                'producto': producto,
                'cantidad': item.quantity,
                'precio_unitario': precio,
                'subtotal': subtotal,
            })

        if errores:
            raise ValueError('\n'.join(errores))

        if not items_procesados:
            raise ValueError('El carrito está vacío.')

        pedido = Pedido.objects.create(
            usuario=usuario,
            total=total,
            estado='PEND',
            metodo_pago='Webpay (pendiente)',
        )

        for item_data in items_procesados:
            DetallePedido.objects.create(
                pedido=pedido,
                producto=item_data['producto'],
                cantidad=item_data['cantidad'],
                precio_unitario=item_data['precio_unitario'],
            )
            # Descontar stock
            item_data['producto'].stock -= item_data['cantidad']
            item_data['producto'].save(update_fields=['stock'])

        return pedido, items_procesados

    @staticmethod
    def cancelar_pedido(pedido: Pedido) -> None:
        """Cancela un pedido y restaura el stock."""
        with transaction.atomic():
            pedido.restaurar_stock()
            pedido.estado = 'CAN'
            pedido.save(update_fields=['estado'])

    @staticmethod
    def recomprar(pedido: Pedido, cart: Cart) -> dict:
        """
        Añade todos los productos de un pedido pasado al carrito actual.
        Retorna un resumen de lo que se pudo y no se pudo agregar.
        """
        agregados = []
        omitidos = []

        for item in pedido.items.select_related('producto').all():
            producto = item.producto
            if producto.is_available and producto.stock_vendible >= item.cantidad:
                CartService.agregar(cart, producto, item.cantidad)
                agregados.append(producto.nombre)
            else:
                omitidos.append(producto.nombre)

        return {'agregados': agregados, 'omitidos': omitidos}
