from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()


class Cupon(models.Model):
    TIPO_CHOICES = [
        ('pct',          'Porcentaje (%)'),
        ('envio_gratis', 'Envío gratis'),
    ]

    codigo           = models.CharField(max_length=50, unique=True)
    tipo             = models.CharField(max_length=20, choices=TIPO_CHOICES)
    valor            = models.PositiveIntegerField(default=0, help_text='Porcentaje a descontar (solo tipo pct). Ej: 10 = 10%')
    activo           = models.BooleanField(default=True)
    fecha_expiracion = models.DateField(null=True, blank=True)
    usos_maximos     = models.PositiveIntegerField(null=True, blank=True, help_text='Dejar vacío para usos ilimitados')
    usos_actuales    = models.PositiveIntegerField(default=0)
    monto_minimo     = models.PositiveIntegerField(default=0, help_text='Monto mínimo del pedido para aplicar el cupón')
    creado_en        = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Cupón'
        verbose_name_plural = 'Cupones'
        ordering = ['-creado_en']

    def __str__(self):
        if self.tipo == 'pct':
            return f'{self.codigo} — {self.valor}% de descuento'
        return f'{self.codigo} — Envío gratis'

    def es_valido_para(self, usuario, total) -> tuple[bool, str]:
        if not self.activo:
            return False, 'Este cupón no está activo.'
        if self.fecha_expiracion and self.fecha_expiracion < timezone.now().date():
            return False, 'Este cupón ha expirado.'
        if self.usos_maximos is not None and self.usos_actuales >= self.usos_maximos:
            return False, 'Este cupón ya no tiene usos disponibles.'
        if total < self.monto_minimo:
            from django.contrib.humanize.templatetags.humanize import intcomma
            return False, f'El pedido debe superar ${intcomma(self.monto_minimo)} para usar este cupón.'
        if UsoCupon.objects.filter(cupon=self, usuario=usuario).exists():
            return False, 'Ya usaste este cupón anteriormente.'
        return True, ''

    def calcular_descuento(self, total: int) -> int:
        if self.tipo == 'pct':
            return round(total * self.valor / 100)
        return 0  # envio_gratis no resta del subtotal de productos


class UsoCupon(models.Model):
    cupon   = models.ForeignKey(Cupon, on_delete=models.CASCADE, related_name='usos')
    usuario = models.ForeignKey(User, on_delete=models.CASCADE)
    pedido  = models.ForeignKey('orders.Pedido', on_delete=models.CASCADE)
    fecha   = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = [('cupon', 'usuario')]
        verbose_name = 'Uso de cupón'
        verbose_name_plural = 'Usos de cupones'

    def __str__(self):
        return f'{self.cupon.codigo} — {self.usuario.username}'
