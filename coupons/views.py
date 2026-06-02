from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.shortcuts import render
from cart.services import CartService
from .services import CuponService


@login_required
@require_POST
def validar_cupon(request):
    codigo = request.POST.get('cupon_codigo', '').strip()
    cart = CartService.get_or_create_cart(request)
    total = cart.total

    cupon, descuento, error = CuponService.validar(codigo, request.user, total)

    return render(request, 'partials/cupon_resultado.html', {
        'cupon': cupon,
        'descuento': descuento,
        'error': error,
        'total': total,
        'total_final': total - descuento,
        'codigo': codigo,
    })
