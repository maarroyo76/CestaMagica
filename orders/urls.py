from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('confirmar/', views.confirmar_pedido, name='confirmar_pedido'),
    path('resumen/<uuid:pedido_id>/', views.resumen_pedido, name='resumen_pedido'),
    path('pagar/<uuid:pedido_id>/', views.iniciar_pago, name='iniciar_pago'),
    path('retorno/', views.webpay_retorno, name='webpay_retorno'),
    path('exito/<uuid:pedido_id>/', views.pedido_exito, name='pedido_exito'),
    path('historial/', views.historial_pedidos, name='historial'),
    path('recomprar/<uuid:pedido_id>/', views.recomprar, name='recomprar'),
    path('pdf/<uuid:pedido_id>/', views.descargar_pdf, name='descargar_pdf'),
    path('gestion/', views.GestionPedidosView.as_view(), name='gestion_pedidos'),
    path('gestion/<uuid:pedido_id>/estado/', views.actualizar_estado, name='actualizar_estado'),
]
