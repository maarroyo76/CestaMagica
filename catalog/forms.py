from django import forms
from .models import Producto, Categoria, Marca


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = ['id_tienda', 'nombre', 'descripcion', 'precio', 'stock',
                  'imagen', 'categoria', 'marca', 'destacado']
        widgets = {
            'descripcion': forms.Textarea(attrs={'rows': 3}),
            'destacado': forms.CheckboxInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['categoria'].queryset = Categoria.objects.all().order_by('nombre')
        self.fields['marca'].queryset = Marca.objects.all().order_by('nombre')
