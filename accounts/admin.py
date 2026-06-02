from django.contrib import admin
from django.contrib.auth import get_user_model
from .models import UserProfile, DireccionDespacho
from .services import UserService

User = get_user_model()


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'telefono', 'role', 'created_at')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__email', 'telefono')
    readonly_fields = ('created_at',)

    actions = ['hacer_admin', 'hacer_staff', 'hacer_cliente']

    @admin.action(description='Asignar rol: admin')
    def hacer_admin(self, request, queryset):
        for profile in queryset:
            UserService.asignar_rol(profile.user, 'admin')

    @admin.action(description='Asignar rol: staff')
    def hacer_staff(self, request, queryset):
        for profile in queryset:
            UserService.asignar_rol(profile.user, 'staff')

    @admin.action(description='Asignar rol: cliente')
    def hacer_cliente(self, request, queryset):
        for profile in queryset:
            UserService.asignar_rol(profile.user, 'cliente')


@admin.register(DireccionDespacho)
class DireccionDespachoAdmin(admin.ModelAdmin):
    list_display = ('user', 'alias', 'calle', 'numero', 'comuna', 'es_principal')
    list_filter = ('es_principal', 'ciudad')
    search_fields = ('user__username', 'calle', 'comuna')
