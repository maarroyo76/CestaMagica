from django.contrib import admin
from .models import Cupon, UsoCupon


@admin.register(Cupon)
class CuponAdmin(admin.ModelAdmin):
    list_display  = ('codigo', 'tipo', 'valor', 'activo', 'usos_actuales', 'usos_maximos', 'monto_minimo', 'fecha_expiracion', 'creado_en')
    list_filter   = ('tipo', 'activo')
    search_fields = ('codigo',)
    readonly_fields = ('usos_actuales', 'creado_en')

    fieldsets = (
        (None, {
            'fields': ('codigo', 'tipo', 'valor', 'activo'),
        }),
        ('Restricciones', {
            'fields': ('fecha_expiracion', 'usos_maximos', 'monto_minimo'),
        }),
        ('Estadísticas', {
            'fields': ('usos_actuales', 'creado_en'),
        }),
    )


@admin.register(UsoCupon)
class UsoCuponAdmin(admin.ModelAdmin):
    list_display  = ('cupon', 'usuario', 'pedido', 'fecha')
    list_filter   = ('cupon',)
    search_fields = ('usuario__username', 'cupon__codigo')
    readonly_fields = ('fecha',)
