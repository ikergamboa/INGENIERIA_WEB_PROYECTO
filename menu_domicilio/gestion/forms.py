from django import forms
from catalogo.models import Plato, MenuDia

class RegistroForm(forms.Form):
    username = forms.CharField(label="Nombre de usuario", max_length=150)
    email = forms.EmailField(label="Correo electrónico")
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput)
    telefono = forms.CharField(label="Teléfono", max_length=15, required=False)
    direccion = forms.CharField(label="Dirección", max_length=250, required=False)

class LoginForm(forms.Form):
    username = forms.CharField(label="Nombre de usuario", max_length=150)
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput)


class MenuDiaForm(forms.ModelForm):
    # Formulario de la cocina para montar el menú de un día (hasta 3 platos/bebidas por categoría)
    primeros = forms.ModelMultipleChoiceField(
        queryset=Plato.objects.filter(categoria='PRIMERO'),
        widget=forms.CheckboxSelectMultiple, required=False, label="Primeros")
    segundos = forms.ModelMultipleChoiceField(
        queryset=Plato.objects.filter(categoria='SEGUNDO'),
        widget=forms.CheckboxSelectMultiple, required=False, label="Segundos")
    postres = forms.ModelMultipleChoiceField(
        queryset=Plato.objects.filter(categoria='POSTRE'),
        widget=forms.CheckboxSelectMultiple, required=False, label="Postres")
    bebidas = forms.ModelMultipleChoiceField(
        queryset=Plato.objects.filter(categoria='BEBIDA'),
        widget=forms.CheckboxSelectMultiple, required=False, label="Bebidas")

    class Meta:
        model = MenuDia
        fields = ['fecha']
        widgets = {'fecha': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Al editar, marcamos los platos que ya tiene el menú
        if self.instance.pk:
            self.fields['primeros'].initial = self.instance.platos.filter(categoria='PRIMERO')
            self.fields['segundos'].initial = self.instance.platos.filter(categoria='SEGUNDO')
            self.fields['postres'].initial = self.instance.platos.filter(categoria='POSTRE')
            self.fields['bebidas'].initial = self.instance.platos.filter(categoria='BEBIDA')

    def clean(self):
        datos = super().clean()
        total = 0
        for campo in ['primeros', 'segundos', 'postres', 'bebidas']:
            elegidos = datos.get(campo) or []
            if len(elegidos) > MenuDia.MAX_POR_CATEGORIA:
                self.add_error(campo, f"Elige como máximo {MenuDia.MAX_POR_CATEGORIA}.")
            total += len(elegidos)
        if total == 0:
            raise forms.ValidationError("El menú debe tener al menos un plato.")
        return datos

    def save(self, commit=True):
        menu = super().save(commit=True)
        d = self.cleaned_data
        menu.platos.set(list(d['primeros']) + list(d['segundos']) + list(d['postres']) + list(d['bebidas']))
        return menu
