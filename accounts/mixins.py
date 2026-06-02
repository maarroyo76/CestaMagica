from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin reutilizable para CBVs que requieren un rol específico.
    Reemplaza los decoradores @role_required del proyecto anterior.

    Uso:
        class MiView(RoleRequiredMixin, ListView):
            allowed_roles = ['admin', 'staff']
    """
    allowed_roles: list[str] = []

    def test_func(self):
        user = self.request.user
        if not hasattr(user, 'profile'):
            return False
        return user.profile.role in self.allowed_roles

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            return redirect('account_login')
        return redirect('catalog:home')


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = ['admin']


class StaffRequiredMixin(RoleRequiredMixin):
    allowed_roles = ['admin', 'staff']
