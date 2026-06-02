from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse
from django.core.paginator import Paginator

from accounts.mixins import StaffRequiredMixin
from .models import Producto, Categoria, Marca
from .forms import ProductoForm


# ─── Vistas públicas ──────────────────────────────────────────────────────────

class HomeView(ListView):
    model = Producto
    template_name = 'catalog/home.html'
    context_object_name = 'productos_destacados'

    def get_queryset(self):
        return Producto.objects.destacados()[:8]


class ProductoListView(ListView):
    model = Producto
    template_name = 'catalog/productos.html'
    context_object_name = 'productos'
    paginate_by = 16

    def get_queryset(self):
        qs = Producto.objects.get_queryset()

        search = self.request.GET.get('search', '')
        categoria = self.request.GET.get('categoria', '')
        marca = self.request.GET.get('marca', '')
        orden = self.request.GET.get('orden', 'nombre')

        if search:
            qs = qs.buscar(search)
        if categoria:
            qs = qs.filter(categoria_id=categoria)
        if marca:
            qs = qs.filter(marca__nombre__icontains=marca)

        orden_map = {
            'nombre': 'nombre',
            'nombre_desc': '-nombre',
            'precio_asc': 'precio',
            'precio_desc': '-precio',
        }
        qs = qs.order_by(orden_map.get(orden, 'nombre'))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['categorias'] = Categoria.objects.all()
        ctx['marcas'] = Marca.objects.all()
        ctx['search_query'] = self.request.GET.get('search', '')
        ctx['selected_categoria'] = self.request.GET.get('categoria', '')
        ctx['selected_marca'] = self.request.GET.get('marca', '')
        ctx['orden'] = self.request.GET.get('orden', 'nombre')
        return ctx


class ProductoDetailView(DetailView):
    model = Producto
    template_name = 'catalog/detalle.html'
    context_object_name = 'producto'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['referer'] = self.request.META.get('HTTP_REFERER', reverse_lazy('catalog:productos'))
        return ctx


def search_autocomplete(request):
    """Búsqueda en vivo para el navbar (devuelve JSON)."""
    termino = request.GET.get('term', '').strip()
    if len(termino) < 2:
        return JsonResponse([], safe=False)

    productos = Producto.objects.buscar(termino)[:6]
    data = [
        {
            'id': p.id,
            'slug': p.slug,
            'nombre': p.nombre,
            'url': p.get_absolute_url(),
            'imagen': p.imagen.url,
            'precio': p.precio_final,
            'disponible': p.is_available,
        }
        for p in productos
    ]
    return JsonResponse(data, safe=False)


# ─── Vistas de gestión (solo admin/staff) ────────────────────────────────────

class ProductoCreateView(StaffRequiredMixin, CreateView):
    model = Producto
    form_class = ProductoForm
    template_name = 'catalog/gestion/form_producto.html'
    success_url = reverse_lazy('catalog:gestion')

    def form_valid(self, form):
        messages.success(self.request, 'Producto creado correctamente.')
        return super().form_valid(form)


class ProductoUpdateView(StaffRequiredMixin, UpdateView):
    model = Producto
    form_class = ProductoForm
    template_name = 'catalog/gestion/form_producto.html'
    success_url = reverse_lazy('catalog:gestion')

    def form_valid(self, form):
        messages.success(self.request, 'Producto actualizado correctamente.')
        return super().form_valid(form)


class ProductoDeleteView(StaffRequiredMixin, DeleteView):
    model = Producto
    template_name = 'catalog/gestion/confirmar_eliminar.html'
    success_url = reverse_lazy('catalog:gestion')

    def form_valid(self, form):
        messages.success(self.request, 'Producto eliminado.')
        return super().form_valid(form)


class GestionView(StaffRequiredMixin, ListView):
    model = Producto
    template_name = 'catalog/gestion/gestion.html'
    context_object_name = 'productos'

    def get_queryset(self):
        qs = Producto.objects.get_queryset()
        search = self.request.GET.get('search', '')
        marca_id = self.request.GET.get('marca', '')
        categoria_id = self.request.GET.get('categoria', '')
        if search:
            qs = qs.buscar(search)
        if marca_id:
            qs = qs.filter(marca_id=marca_id)
        if categoria_id:
            qs = qs.filter(categoria_id=categoria_id)
        return qs

    def get_context_data(self, **kwargs):
        from orders.models import Pedido
        ctx = super().get_context_data(**kwargs)
        ctx['categorias'] = Categoria.objects.all()
        ctx['marcas'] = Marca.objects.all()
        ctx['pedidos'] = Pedido.objects.select_related('usuario').order_by('-fecha')[:50]
        return ctx
