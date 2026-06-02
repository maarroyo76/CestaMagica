from django.contrib import admin
from .models import Pedido, DetallePedido


class DetallePedidoInline(admin.TabularInline):
    model = DetallePedido
    extra = 0
    readonly_fields = ('subtotal',)

    @admin.display(description='Subtotal')
    def subtotal(self, obj):
        return f'${obj.subtotal:,}'


@admin.register(Pedido)
class PedidoAdmin(admin.ModelAdmin):
    list_display = ('codigo_pedido', 'usuario', 'estado', 'total', 'fecha')
    list_filter = ('estado', 'fecha')
    search_fields = ('codigo_pedido', 'usuario__username')
    readonly_fields = ('codigo_pedido', 'token_ws', 'fecha', 'updated_at')
    inlines = [DetallePedidoInline]

    actions = ['marcar_pagado', 'marcar_en_preparacion', 'marcar_entregado']

    @admin.action(description='Marcar como Pagado')
    def marcar_pagado(self, request, queryset):
        queryset.update(estado='PAG')

    @admin.action(description='Marcar como En preparación')
    def marcar_en_preparacion(self, request, queryset):
        queryset.update(estado='PRE')

    @admin.action(description='Marcar como Entregado')
    def marcar_entregado(self, request, queryset):
        queryset.update(estado='ENT')
