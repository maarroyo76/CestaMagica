from django.urls import path
from . import views

app_name = 'catalog'

urlpatterns = [
    # Públicas
    path('', views.HomeView.as_view(), name='home'),
    path('productos/', views.ProductoListView.as_view(), name='productos'),
    path('productos/<slug:slug>/', views.ProductoDetailView.as_view(), name='detalle'),
    path('search/', views.search_autocomplete, name='search_autocomplete'),

    # Gestión (staff/admin)
    path('gestion/', views.GestionView.as_view(), name='gestion'),
    path('gestion/nuevo/', views.ProductoCreateView.as_view(), name='crear_producto'),
    path('gestion/<int:pk>/editar/', views.ProductoUpdateView.as_view(), name='editar_producto'),
    path('gestion/<int:pk>/eliminar/', views.ProductoDeleteView.as_view(), name='eliminar_producto'),
]
