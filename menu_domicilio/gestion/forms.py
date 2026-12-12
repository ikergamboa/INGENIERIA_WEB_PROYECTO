from django import forms
from django.contrib.auth.models import User
from django.utils import timezone
from catalogo.models import Plato, MenuDia

class RegistroForm(forms.Form):
    username = forms.CharField(label="Nombre de usuario", max_length=150,
                               error_messages={'required': "Escribe un nombre de usuario."})
    email = forms.EmailField(label="Correo electrónico",
                             error_messages={'required': "Escribe tu correo electrónico.",
                                             'invalid': "Introduce un correo electrónico válido."})
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput,
                               error_messages={'required': "Escribe una contraseña."})
    telefono = forms.CharField(label="Teléfono", max_length=15, required=False)
    direccion = forms.CharField(label="Dirección", max_length=250, required=False)

    def clean_email(self):
        # No puede haber dos cuentas con el mismo correo (sin distinguir mayúsculas)
        email = self.cleaned_data['email']
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya hay una cuenta con este correo electrónico.")
        return email

    def clean_password(self):
        # Contraseña con un mínimo de 8 caracteres
        password = self.cleaned_data['password']
        if len(password) < 8:
            raise forms.ValidationError("La contraseña debe tener al menos 8 caracteres.")
        return password

class LoginForm(forms.Form):
    username = forms.CharField(label="Nombre de usuario", max_length=150)
    password = forms.CharField(label="Contraseña", widget=forms.PasswordInput)


class MenuDiaForm(forms.ModelForm):
    # Formulario de la cocina para montar el menú de un día:
    # precio cerrado, exactamente 3 primeros, 3 segundos y 3 postres, y las bebidas (todas marcadas por defecto)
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

    CAMPOS_OBLIGATORIOS = ['primeros', 'segundos', 'postres']   # exactamente 3 de cada

    class Meta:
        model = MenuDia
        fields = ['fecha', 'precio']
        widgets = {
            'fecha': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'precio': forms.NumberInput(attrs={'step': '0.01', 'min': '0.01', 'placeholder': 'Ej. 12.50'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            # Al editar, marcamos los platos que ya tiene el menú
            self.fields['primeros'].initial = self.instance.platos.filter(categoria='PRIMERO')
            self.fields['segundos'].initial = self.instance.platos.filter(categoria='SEGUNDO')
            self.fields['postres'].initial = self.instance.platos.filter(categoria='POSTRE')
            self.fields['bebidas'].initial = self.instance.platos.filter(categoria='BEBIDA')
        else:
            # En un menú nuevo salen todas las bebidas marcadas; la cocina quita las que no quiera
            self.fields['bebidas'].initial = Plato.objects.filter(categoria='BEBIDA')

    def clean_fecha(self):
        # No se puede programar un menú para un día que ya ha pasado
        fecha = self.cleaned_data['fecha']
        if fecha < timezone.localdate():
            raise forms.ValidationError("La fecha no puede ser anterior a hoy.")
        return fecha

    def clean(self):
        datos = super().clean()
        n = MenuDia.PLATOS_POR_CATEGORIA
        for campo in self.CAMPOS_OBLIGATORIOS:
            elegidos = datos.get(campo) or []
            if len(elegidos) != n:
                self.add_error(campo, f"Elige exactamente {n} (has marcado {len(elegidos)}).")
        return datos

    def save(self, commit=True):
        menu = super().save(commit=True)
        d = self.cleaned_data
        menu.platos.set(list(d['primeros']) + list(d['segundos']) + list(d['postres']) + list(d['bebidas']))
        return menu
