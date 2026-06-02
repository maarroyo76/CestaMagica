from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [
    path('perfil/', views.PerfilView.as_view(), name='perfil'),
    path('perfil/editar/', views.EditarPerfilView.as_view(), name='editar_perfil'),
    path('perfil/direcciones/agregar/', views.agregar_direccion, name='agregar_direccion'),
    path('perfil/direcciones/<int:pk>/eliminar/', views.eliminar_direccion, name='eliminar_direccion'),
    path('perfil/direcciones/<int:pk>/principal/', views.marcar_principal, name='marcar_principal'),
]
