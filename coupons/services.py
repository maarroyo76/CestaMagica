from .models import Cupon, UsoCupon


class CuponService:

    @staticmethod
    def validar(codigo: str, usuario, total: int) -> tuple[Cupon | None, int, str]:
        """
        Retorna (cupon, descuento_pesos, error_msg).
        Si hay error, cupon es None y descuento es 0.
        """
        try:
            cupon = Cupon.objects.get(codigo__iexact=codigo.strip())
        except Cupon.DoesNotExist:
            return None, 0, 'Cupón no encontrado.'

        valido, msg = cupon.es_valido_para(usuario, total)
        if not valido:
            return None, 0, msg

        descuento = cupon.calcular_descuento(total)
        return cupon, descuento, ''

    @staticmethod
    def aplicar(cupon: Cupon, pedido) -> None:
        """Registra el uso del cupón e incrementa el contador."""
        UsoCupon.objects.create(
            cupon=cupon,
            usuario=pedido.usuario,
            pedido=pedido,
        )
        Cupon.objects.filter(pk=cupon.pk).update(usos_actuales=cupon.usos_actuales + 1)
