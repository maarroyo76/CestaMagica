from django.contrib import admin
from .models import Producto, Categoria, Marca, DescuentoGeneral


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ('id_tienda', 'nombre', 'precio', 'precio_final_display', 'descuento_activo_pct', 'stock', 'categoria', 'marca', 'destacado', 'is_available')
    list_filter = ('categoria', 'marca', 'destacado')
    search_fields = ('nombre', 'descripcion')
    prepopulated_fields = {'slug': ('nombre',)}
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('precio', 'stock', 'destacado')

    @admin.display(boolean=True, description='Disponible')
    def is_available(self, obj):
        return obj.is_available

    @admin.display(description='Precio final')
    def precio_final_display(self, obj):
        pct = obj.descuento_activo_pct
        if pct:
            return f'${obj.precio_final:,} (−{pct}%)'
        return '—'


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('nombre',)}


@admin.register(Marca)
class MarcaAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('nombre',)}


@admin.register(DescuentoGeneral)
class DescuentoGeneralAdmin(admin.ModelAdmin):
    list_display  = ('__str__', 'tipo', 'porcentaje', 'activo', 'fecha_inicio', 'fecha_fin', 'descripcion', 'creado_en')
    list_filter   = ('tipo', 'activo')
    search_fields = ('descripcion', 'producto__nombre', 'categoria__nombre', 'marca__nombre')
    readonly_fields = ('creado_en',)

    fieldsets = (
        (None, {
            'fields': ('tipo', 'porcentaje', 'activo', 'descripcion'),
        }),
        ('Objetivo del descuento (completa solo uno)', {
            'fields': ('producto', 'categoria', 'marca'),
            'description': 'Rellena únicamente el campo que corresponda al tipo seleccionado.',
        }),
        ('Vigencia (opcional)', {
            'fields': ('fecha_inicio', 'fecha_fin'),
        }),
        ('Info', {
            'fields': ('creado_en',),
        }),
    )
