from django import forms
from .models import UserProfile, DireccionDespacho


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['telefono', 'avatar']
        widgets = {
            'telefono': forms.TextInput(attrs={'placeholder': 'Ej: +56 9 XXXX XXXX'}),
        }


class DireccionDespachoForm(forms.ModelForm):
    class Meta:
        model = DireccionDespacho
        fields = ['alias', 'calle', 'numero', 'depto', 'comuna', 'ciudad', 'region', 'referencia', 'es_principal']
        widgets = {
            'alias':      forms.TextInput(attrs={'placeholder': 'Ej: Casa, Trabajo'}),
            'calle':      forms.TextInput(attrs={'placeholder': 'Nombre de la calle'}),
            'numero':     forms.TextInput(attrs={'placeholder': '123'}),
            'depto':      forms.TextInput(attrs={'placeholder': 'Depto / piso (opcional)'}),
            'comuna':     forms.TextInput(attrs={'placeholder': 'Ej: Peñalolén'}),
            'ciudad':     forms.TextInput(attrs={'placeholder': 'Ej: Santiago'}),
            'region':     forms.TextInput(attrs={'placeholder': 'Ej: Región Metropolitana'}),
            'referencia': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Referencias para llegar (opcional)'}),
        }
