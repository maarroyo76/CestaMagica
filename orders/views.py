from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib import messages
from django.http import FileResponse, JsonResponse
from django.views.decorators.http import require_POST
from django.views.generic import ListView
from django.urls import reverse
from django.db import transaction
from django.conf import settings

from transbank.webpay.webpay_plus.transaction import Transaction
from transbank.common.options import WebpayOptions
from transbank.error.transbank_error import TransbankError

from cart.services import CartService
from accounts.mixins import StaffRequiredMixin
from accounts.models import DireccionDespacho
from accounts.forms import DireccionDespachoForm
from coupons.services import CuponService
from .models import Pedido, DetallePedido
from .services import OrderService
from .emails import enviar_pedido_confirmado, enviar_pago_aprobado
from .utils import generar_pdf_pedido
import os


def _tbk_options():
    return WebpayOptions(
        commerce_code=settings.WEBPAY_COMMERCE_CODE,
        api_key=settings.WEBPAY_API_KEY,
        integration_type=settings.WEBPAY_ENV,
    )


# ─── Vistas de cliente ────────────────────────────────────────────────────────

@login_required
@transaction.atomic
def confirmar_pedido(request):
    cart = CartService.get_or_create_cart(request)

    if not cart.items.exists():
        messages.error(request, 'Tu carrito está vacío.')
        return redirect('catalog:productos')

    if request.method == 'POST':
        try:
            pedido, items = OrderService.confirmar_pedido(cart, request.user)
            pedido.metodo_retiro = request.POST.get('metodo_retiro', '')
            pedido.notas = request.POST.get('notas', '')

            # Resolver dirección de despacho
            if pedido.metodo_retiro == 'delivery':
                direccion_id = request.POST.get('direccion_id', '')
                if direccion_id and direccion_id != 'nueva':
                    try:
                        dir_obj = DireccionDespacho.objects.get(pk=int(direccion_id), user=request.user)
                        pedido.direccion_despacho = dir_obj.texto_completo
                    except (DireccionDespacho.DoesNotExist, ValueError):
                        pass
                else:
                    calle = request.POST.get('dir_calle', '').strip()
                    numero = request.POST.get('dir_numero', '').strip()
                    depto = request.POST.get('dir_depto', '').strip()
                    comuna = request.POST.get('dir_comuna', '').strip()
                    referencia = request.POST.get('dir_referencia', '').strip()
                    partes = [f'{calle} {numero}']
                    if depto:
                        partes.append(f'Depto {depto}')
                    if comuna:
                        partes.append(comuna)
                    pedido.direccion_despacho = ', '.join(p for p in partes if p.strip(', '))
                    if request.POST.get('dir_guardar') and calle and numero and comuna:
                        DireccionDespacho.objects.create(
                            user=request.user,
                            calle=calle, numero=numero, depto=depto,
                            comuna=comuna, referencia=referencia,
                        )

            # Aplicar cupón si se envió uno válido
            cupon_codigo = request.POST.get('cupon_codigo', '').strip()
            if cupon_codigo:
                cupon, descuento, _ = CuponService.validar(cupon_codigo, request.user, pedido.total)
                if cupon:
                    pedido.cupon = cupon
                    pedido.descuento = descuento
                    pedido.total = pedido.total - descuento
                    CuponService.aplicar(cupon, pedido)

            pedido.save(update_fields=['metodo_retiro', 'notas', 'direccion_despacho', 'cupon', 'descuento', 'total'])
            CartService.vaciar(cart)
            from django.db import transaction as db_transaction
            db_transaction.on_commit(lambda: enviar_pedido_confirmado(pedido))
            return redirect('orders:resumen_pedido', pedido_id=pedido.id)
        except ValueError as e:
            messages.error(request, str(e))
            return redirect('cart:cart_detail')

    # GET: mostrar resumen antes de confirmar
    items_preview = []
    total = 0
    for item in cart.items.select_related('producto').all():
        subtotal = item.producto.precio * item.quantity
        total += subtotal
        items_preview.append({
            'nombre': item.producto.nombre,
            'descripcion': item.producto.descripcion,
            'cantidad': item.quantity,
            'precio': item.producto.precio,
            'subtotal': subtotal,
        })

    direcciones = DireccionDespacho.objects.filter(user=request.user) if request.user.is_authenticated else []
    return render(request, 'orders/confirmacion.html', {
        'items': items_preview,
        'total': total,
        'cart': cart,
        'direcciones': direcciones,
    })


@login_required
def resumen_pedido(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id, usuario=request.user, estado='PEND')
    return render(request, 'orders/resumen.html', {'pedido': pedido})


@login_required
@require_POST
def iniciar_pago(request, pedido_id):
    pedido = get_object_or_404(Pedido, pk=pedido_id, usuario=request.user, estado='PEND')

    metodo = request.POST.get('metodo_retiro', '')
    notas = request.POST.get('notas', '')
    pedido.metodo_retiro = metodo
    pedido.notas = notas
    pedido.save(update_fields=['metodo_retiro', 'notas'])

    tx = Transaction(options=_tbk_options())
    return_url = request.build_absolute_uri(reverse('orders:webpay_retorno'))

    # Modo test — bypass Webpay
    if request.GET.get('test') == '1':
        try:
            monto = float(request.POST.get('monto', pedido.total))
            int(monto)
        except (ValueError, TypeError):
            return JsonResponse({'error': 'Monto inválido'}, status=400)
        return JsonResponse({
            'url_pago': f'/orders/exito/{pedido.id}/',
            'token': 'test_token',
        })

    try:
        resp = tx.create(pedido.codigo_pedido, str(request.user.id), float(pedido.total), return_url)
    except TransbankError as e:
        OrderService.cancelar_pedido(pedido)
        messages.error(request, 'Error al conectar con Transbank. Pedido cancelado.')
        return redirect('cart:cart_detail')

    pedido.token_ws = resp['token']
    pedido.save(update_fields=['token_ws'])
    return redirect(resp['url'] + '?token_ws=' + resp['token'])


@login_required
def webpay_retorno(request):
    token = request.GET.get('token_ws')

    if not token:
        # Usuario canceló en Webpay
        try:
            pedido = Pedido.objects.get(token_ws=None, usuario=request.user, estado='PEND')
            OrderService.cancelar_pedido(pedido)
        except Pedido.DoesNotExist:
            pass
        messages.info(request, 'Pago cancelado.')
        return redirect('cart:cart_detail')

    tx = Transaction(options=_tbk_options())
    try:
        resp = tx.commit(token)
    except TransbankError:
        messages.error(request, 'Error al confirmar el pago con Transbank.')
        return redirect('cart:cart_detail')

    pedido = get_object_or_404(Pedido, token_ws=token, usuario=request.user)

    if resp['status'] == 'AUTHORIZED':
        pedido.estado = 'PAG'
        pedido.metodo_pago = 'Webpay'
        pedido.save(update_fields=['estado', 'metodo_pago'])
        cart = CartService.get_or_create_cart(request)
        CartService.vaciar(cart)
        enviar_pago_aprobado(pedido)
        return redirect('orders:pedido_exito', pedido_id=pedido.id)

    # Pago rechazado
    OrderService.cancelar_pedido(pedido)
    messages.error(request, 'Pago rechazado. Stock restituido.')
    return redirect('cart:cart_detail')


@login_required
def pedido_exito(request, pedido_id):
    pedido = get_object_or_404(Pedido, pk=pedido_id, usuario=request.user, estado='PAG')
    return render(request, 'orders/exito.html', {'pedido': pedido})


@login_required
def historial_pedidos(request):
    pedidos = Pedido.objects.filter(
        usuario=request.user
    ).prefetch_related('items__producto').exclude(estado='PEND')
    return render(request, 'orders/historial.html', {'pedidos': pedidos})


@login_required
@require_POST
def recomprar(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id, usuario=request.user)
    cart = CartService.get_or_create_cart(request)
    resultado = OrderService.recomprar(pedido, cart)

    if resultado['agregados']:
        messages.success(request, f"Agregados: {', '.join(resultado['agregados'])}.")
    if resultado['omitidos']:
        messages.warning(request, f"Sin stock: {', '.join(resultado['omitidos'])}.")
    return redirect('cart:cart_detail')


def descargar_pdf(request, pedido_id):
    pedido = get_object_or_404(Pedido, id=pedido_id)
    perfil = getattr(getattr(request.user, 'profile', None), 'role', None)

    if pedido.usuario != request.user and perfil not in ('admin', 'staff'):
        messages.error(request, 'Sin permiso.')
        return redirect('catalog:home')

    pedido_data = {
        'codigo_pedido': pedido.codigo_pedido,
        'fecha': pedido.fecha.strftime('%d/%m/%Y %H:%M'),
        'estado': pedido.get_estado_display(),
        'metodo_retiro': pedido.get_metodo_retiro_display() if pedido.metodo_retiro else '—',
        'metodo_pago': pedido.metodo_pago or '—',
        'total': pedido.total,
    }
    items_data = [
        {
            'producto': i.producto.nombre,
            'cantidad': i.cantidad,
            'precio_unitario': i.precio_unitario,
            'subtotal': i.subtotal,
        }
        for i in pedido.items.select_related('producto').all()
    ]
    logo_path = os.path.join(settings.BASE_DIR, 'static', 'images', 'logo.png')
    buffer = generar_pdf_pedido(pedido_data, items_data, logo_path)
    return FileResponse(buffer, as_attachment=True, filename=f'Pedido_{pedido.codigo_pedido}.pdf')


# ─── Vistas de gestión (staff/admin) ─────────────────────────────────────────

class GestionPedidosView(StaffRequiredMixin, ListView):
    model = Pedido
    template_name = 'orders/gestion_pedidos.html'
    context_object_name = 'pedidos'

    def get_queryset(self):
        qs = Pedido.objects.select_related('usuario').all()
        estado = self.request.GET.get('estado')
        desde = self.request.GET.get('fecha_desde')
        hasta = self.request.GET.get('fecha_hasta')
        if estado:
            qs = qs.filter(estado=estado)
        if desde:
            qs = qs.filter(fecha__date__gte=desde)
        if hasta:
            qs = qs.filter(fecha__date__lte=hasta)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['estados'] = Pedido.ESTADOS
        return ctx


@require_POST
def actualizar_estado(request, pedido_id):
    from accounts.mixins import StaffRequiredMixin
    # Verificación manual de rol para función-vista
    perfil = getattr(getattr(request.user, 'profile', None), 'role', None)
    if perfil not in ('admin', 'staff'):
        messages.error(request, 'Sin permiso.')
        return redirect('catalog:home')

    pedido = get_object_or_404(Pedido, id=pedido_id)
    nuevo_estado = request.POST.get('estado')
    estados_validos = [c for c, _ in Pedido.ESTADOS]

    if nuevo_estado in estados_validos:
        pedido.estado = nuevo_estado
        pedido.save(update_fields=['estado'])
        messages.success(request, 'Estado actualizado.')
    else:
        messages.error(request, 'Estado inválido.')
    return redirect('catalog:gestion')
