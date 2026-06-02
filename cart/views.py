from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.template.loader import render_to_string

from catalog.models import Producto
from .services import CartService


def _es_htmx(request):
    return request.headers.get('HX-Request') == 'true'


def _respuesta_carrito(request, cart, mensaje=None):
    """
    Devuelve el partial HTML del carrito para HTMX,
    o un JSON para peticiones AJAX legacy.
    """
    if _es_htmx(request):
        html = render_to_string('partials/cart_items.html', {
            'cart': cart,
        }, request=request)
        response = HttpResponse(html)
        # Actualizar el badge del navbar via HX-Trigger
        response['HX-Trigger'] = f'{{"cartUpdated": {cart.total_items}}}'
        return response

    return JsonResponse({
        'cart_items': CartService.serializar(cart),
        'total': cart.total,
        'total_items': cart.total_items,
        'message': mensaje,
    })


def cart_detail(request):
    cart = CartService.get_or_create_cart(request)
    return render(request, 'cart/carrito.html', {
        'cart': cart,
        'total': cart.total,
    })


@require_POST
def add_to_cart(request, producto_id):
    cart = CartService.get_or_create_cart(request)
    producto = get_object_or_404(Producto, id=producto_id)
    cantidad = int(request.POST.get('cantidad', 1))

    item, error = CartService.agregar(cart, producto, cantidad)

    if error:
        if _es_htmx(request):
            return HttpResponse(
                f'<div class="text-red-600 text-sm p-2">{error}</div>',
                status=400
            )
        return JsonResponse({'error': error}, status=400)

    return _respuesta_carrito(request, cart, 'Producto agregado')


@require_POST
def remove_from_cart(request, producto_id):
    cart = CartService.get_or_create_cart(request)
    producto = get_object_or_404(Producto, id=producto_id)
    CartService.eliminar(cart, producto)
    return _respuesta_carrito(request, cart, 'Producto eliminado')


@require_POST
def decrement_in_cart(request, producto_id):
    cart = CartService.get_or_create_cart(request)
    producto = get_object_or_404(Producto, id=producto_id)
    CartService.decrementar(cart, producto)
    return _respuesta_carrito(request, cart, 'Cantidad decrementada')


@require_POST
def clear_cart(request):
    cart = CartService.get_or_create_cart(request)
    CartService.vaciar(cart)
    return _respuesta_carrito(request, cart, 'Carrito vaciado')


def get_cart_state(request):
    """Endpoint JSON para el badge del navbar."""
    cart = CartService.get_or_create_cart(request)
    return JsonResponse({
        'cart_items': CartService.serializar(cart),
        'total': cart.total,
        'total_items': cart.total_items,
    })
