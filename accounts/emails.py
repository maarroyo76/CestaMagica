import logging
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings

logger = logging.getLogger(__name__)

_SITE_URL = getattr(settings, 'SITE_URL', 'http://localhost:8000')


def enviar_bienvenida(user):
    if not user.email:
        return
    html = render_to_string('emails/bienvenida.html', {
        'username': user.get_full_name() or user.username,
        'site_url': _SITE_URL,
    })
    text = f'Bienvenida a Cesta Mágica, {user.username}. Visítanos en {_SITE_URL}'
    msg = EmailMultiAlternatives(
        subject='¡Bienvenida a Cesta Mágica! 🧺',
        body=text,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    )
    msg.attach_alternative(html, 'text/html')
    try:
        msg.send()
    except Exception:
        logger.exception('Error enviando bienvenida a %s', user.email)
