from django import forms
from .models import Plato

class PlatoForm(forms.ModelForm):
    class Meta:
        model = Plato
        fields = ['nombre', 'descripcion', 'precio', 'categoria', 'calorias', 'num_disponible', 'imagen']
        # min="0": el navegador ya no deja bajar de 0 con las flechas del campo
        widgets = {'precio': forms.NumberInput(attrs={'min': '0', 'step': '0.01'})}
