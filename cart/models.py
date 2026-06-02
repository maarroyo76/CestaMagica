from django.db import models
from django.contrib.auth import get_user_model
from catalog.models import Producto

User = get_user_model()


class Cart(models.Model):
    """
    Carrito persistente en base de datos.
    Un usuario autenticado tiene exactamente un carrito activo.
    Los anónimos usan session_key como identificador.
    """
    user = models.OneToOneField(
        User, on_delete=models.CASCADE,
        null=True, blank=True, related_name='cart'
    )
    session_key = models.CharField(max_length=40, null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Carrito'
        verbose_name_plural = 'Carritos'

    def __str__(self):
        if self.user:
            return f'Carrito de {self.user.username}'
        return f'Carrito anónimo ({self.session_key})'

    @property
    def total(self) -> int:
        return sum(item.subtotal for item in self.items.select_related('producto').all())

    @property
    def total_items(self) -> int:
        return sum(item.quantity for item in self.items.all())

    def __iter__(self):
        return iter(self.items.select_related('producto').all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('cart', 'producto')

    def __str__(self):
        return f'{self.quantity}x {self.producto.nombre}'

    @property
    def subtotal(self) -> int:
        return self.producto.precio_final * self.quantity
