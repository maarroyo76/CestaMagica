import logging
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings

logger = logging.getLogger(__name__)

_SITE_URL = getattr(settings, 'SITE_URL', 'http://localhost:8000')


def _send(subject, to_email, template, context):
    context.setdefault('site_url', _SITE_URL)
    html = render_to_string(template, context)
    text = f"{subject}\n\nCesta Mágica — comercializadoracestamagica@gmail.com"
    msg = EmailMultiAlternatives(
        subject=subject,
        body=text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email],
    )
    msg.attach_alternative(html, 'text/html')
    try:
        msg.send()
    except Exception:
        logger.exception('Error enviando email "%s" a %s', subject, to_email)


def enviar_pedido_confirmado(pedido):
    if not pedido.usuario or not pedido.usuario.email:
        return
    items = list(pedido.items.select_related('producto').all())
    _send(
        subject=f'Pedido recibido — {pedido.codigo_pedido} | Cesta Mágica',
        to_email=pedido.usuario.email,
        template='emails/pedido_confirmado.html',
        context={
            'pedido': pedido,
            'items': items,
            'usuario': pedido.usuario.get_full_name() or pedido.usuario.username,
        },
    )


def enviar_pago_aprobado(pedido):
    if not pedido.usuario or not pedido.usuario.email:
        return
    from django.urls import reverse
    items = list(pedido.items.select_related('producto').all())
    pdf_url = f"{_SITE_URL}{reverse('orders:descargar_pdf', args=[pedido.id])}"
    _send(
        subject=f'¡Pago aprobado! Pedido {pedido.codigo_pedido} | Cesta Mágica',
        to_email=pedido.usuario.email,
        template='emails/pago_aprobado.html',
        context={
            'pedido': pedido,
            'items': items,
            'usuario': pedido.usuario.get_full_name() or pedido.usuario.username,
            'pdf_url': pdf_url,
        },
    )
