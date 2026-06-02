from django.urls import path
from . import views

app_name = 'coupons'

urlpatterns = [
    path('validar/', views.validar_cupon, name='validar'),
]
