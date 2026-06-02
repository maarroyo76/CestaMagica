import uuid
import random
import string
from django.db import models
from django.conf import settings
from catalog.models import Producto


class Pedido(models.Model):
    ESTADOS = [
        ('PEND', 'Pendiente de pago'),
        ('PAG',  'Pagado'),
        ('PRE',  'En preparación'),
        ('RET',  'Pendiente de retiro'),
        ('ENT',  'Entregado'),
        ('CAN',  'Cancelado'),
    ]

    METODOS_RETIRO = [
        ('retiro', 'Retiro en tienda'),
        ('delivery', 'Delivery'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='pedidos'
    )
    estado = models.CharField(max_length=4, choices=ESTADOS, default='PEND')
    total = models.PositiveIntegerField(default=0)
    metodo_retiro = models.CharField(max_length=20, choices=METODOS_RETIRO, blank=True)
    notas = models.TextField(blank=True)
    metodo_pago = models.CharField(max_length=50, blank=True)
    codigo_pedido = models.CharField(max_length=20, unique=True, blank=True)
    token_ws = models.CharField(max_length=255, blank=True, null=True)
    cupon = models.ForeignKey(
        'coupons.Cupon', null=True, blank=True,
        on_delete=models.SET_NULL, related_name='pedidos',
    )
    descuento = models.PositiveIntegerField(default=0)
    direccion_despacho = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Pedido'
        verbose_name_plural = 'Pedidos'
        ordering = ['-fecha']

    def save(self, *args, **kwargs):
        if not self.codigo_pedido:
            self.codigo_pedido = self._generar_codigo()
        super().save(*args, **kwargs)

    @staticmethod
    def _generar_codigo():
        return ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))

    def __str__(self):
        return f'Pedido {self.codigo_pedido} — {self.usuario}'

    def restaurar_stock(self):
        """Revierte el stock de todos los ítems al inventario."""
        for item in self.items.select_related('producto').all():
            item.producto.stock += item.cantidad
            item.producto.save(update_fields=['stock'])


class DetallePedido(models.Model):
    pedido = models.ForeignKey(Pedido, on_delete=models.CASCADE, related_name='items')
    producto = models.ForeignKey(Producto, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.PositiveIntegerField()

    class Meta:
        verbose_name = 'Detalle de pedido'
        verbose_name_plural = 'Detalles de pedido'

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario

    def __str__(self):
        return f'{self.cantidad}x {self.producto.nombre} ({self.pedido.codigo_pedido})'
