from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.views.generic import UpdateView, DetailView
from django.urls import reverse_lazy
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from .models import UserProfile, DireccionDespacho
from .forms import UserProfileForm, DireccionDespachoForm


class PerfilView(LoginRequiredMixin, DetailView):
    model = UserProfile
    template_name = 'accounts/perfil.html'
    context_object_name = 'profile'

    def get_object(self):
        return self.request.user.profile

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['direcciones'] = self.request.user.direcciones.all()
        return ctx


class EditarPerfilView(LoginRequiredMixin, UpdateView):
    model = UserProfile
    form_class = UserProfileForm
    template_name = 'accounts/editar_perfil.html'
    success_url = reverse_lazy('accounts:perfil')

    def get_object(self):
        return self.request.user.profile

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['dir_form'] = DireccionDespachoForm()
        ctx['direcciones'] = self.request.user.direcciones.all()
        return ctx

    def form_valid(self, form):
        messages.success(self.request, 'Perfil actualizado correctamente.')
        return super().form_valid(form)


@login_required
def agregar_direccion(request):
    if request.method == 'POST':
        form = DireccionDespachoForm(request.POST)
        if form.is_valid():
            direccion = form.save(commit=False)
            direccion.user = request.user
            direccion.save()
            messages.success(request, 'Dirección guardada.')
        else:
            for error in form.errors.values():
                messages.error(request, error.as_text())
    return redirect('accounts:editar_perfil')


@login_required
def eliminar_direccion(request, pk):
    direccion = get_object_or_404(DireccionDespacho, pk=pk, user=request.user)
    if request.method == 'POST':
        direccion.delete()
        messages.success(request, 'Dirección eliminada.')
    return redirect('accounts:editar_perfil')


@login_required
def marcar_principal(request, pk):
    direccion = get_object_or_404(DireccionDespacho, pk=pk, user=request.user)
    if request.method == 'POST':
        direccion.es_principal = True
        direccion.save()
        messages.success(request, 'Dirección principal actualizada.')
    return redirect('accounts:editar_perfil')
