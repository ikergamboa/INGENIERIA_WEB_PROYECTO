from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.http import HttpResponse
from pedidos.models import Cliente
from catalogo.models import Plato
from .forms import RegistroForm
from django.contrib.auth import authenticate, login, logout
from .forms import LoginForm, MenuDiaForm
from django.db.models import Count
from django.utils import timezone
from catalogo.models import MenuDia
from pedidos.models import PedidoMenu
from django.contrib.admin.views.decorators import staff_member_required
from catalogo.forms import PlatoForm

def registro(request):
    if request.method == 'POST':
        # 1. Asociamos los datos recibidos al formulario y los validamos
        form = RegistroForm(request.POST)
        if not form.is_valid():
            return render(request, 'gestion/registro.html', {
                'error': 'Revisa los datos del formulario: hay campos vacíos o con formato incorrecto.'
            })

        # Datos ya validados y limpios (sin espacios al principio ni al final)
        username_val = form.cleaned_data['username']
        email_val = form.cleaned_data['email']
        password_val = form.cleaned_data['password']
        telefono = form.cleaned_data['telefono']
        direccion = form.cleaned_data['direccion']

        # 2. Comprobamos si el nombre de usuario ya existe
        if User.objects.filter(username=username_val).exists():
            return render(request, 'gestion/registro.html', {
                'error': 'El nombre de usuario ya está registrado.'
            })

        # 3. Creamos el User de Django y lo guardamos en la variable 'nuevo_user'
        nuevo_user = User.objects.create_user(
            username=username_val, 
            email=email_val, 
            password=password_val
        )

        cliente = Cliente.objects.get(usuario=nuevo_user)
        cliente.telefono = telefono
        cliente.direccion = direccion
        cliente.save()

        # 5. Redirigimos a la confirmación de éxito
        return redirect('gestion:registro_exito')

    return render(request, 'gestion/registro.html')

def registro_exito(request):
    return render(request, 'gestion/registro_exito.html')

def iniciar_sesion(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            
            # Verificamos si las credenciales son correctas con el sistema de Django
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                # Si el usuario existe y la contraseña es correcta, iniciamos sesión
                login(request, user)
                # La cocina va a su panel y los clientes a empezar su pedido
                if user.is_staff:
                    return redirect('gestion:panel_cocina')
                return redirect('catalogo:empieza')
            else:
                # Si falla, podemos añadir un error general al formulario
                form.add_error(None, "Usuario o contraseña incorrectos")
    else:
        form = LoginForm()
        
    return render(request, 'gestion/login.html', {'form': form})

def cerrar_sesion(request):
    logout(request)
    return redirect('gestion:login')

@staff_member_required
def panel_cocina(request):
    platos = Plato.objects.all()
    return render(request, 'gestion/panel_cocina.html', {'platos': platos})

@staff_member_required
def crear_plato(request):
    if request.method == 'POST':
        form = PlatoForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect('gestion:panel_cocina')
    else:
        form = PlatoForm()
    return render(request, 'gestion/form_plato.html', {'form': form, 'titulo': 'Añadir Nuevo Plato'})

@staff_member_required
def editar_plato(request, plato_id):
    plato = get_object_or_404(Plato, pk=plato_id)
    if request.method == 'POST':
        form = PlatoForm(request.POST, request.FILES, instance=plato)
        if form.is_valid():
            form.save()
            return redirect('gestion:panel_cocina')
    else:
        form = PlatoForm(instance=plato)
    return render(request, 'gestion/form_plato.html', {'form': form, 'titulo': f'Editar Plato: {plato.nombre}'})

@staff_member_required
def borrar_plato(request, plato_id):
    plato = get_object_or_404(Plato, pk=plato_id)
    if request.method == 'POST':
        plato.delete()
        return redirect('gestion:panel_cocina')
    return render(request, 'gestion/confirmar_borrado.html', {'plato': plato})


# ---------- Menús del día (cocina) ----------

@staff_member_required
def menus_cocina(request):
    hoy = timezone.localdate()
    proximos = MenuDia.objects.filter(fecha__gte=hoy).prefetch_related('platos')
    pasados = MenuDia.objects.filter(fecha__lt=hoy).order_by('-fecha')[:10]
    return render(request, 'gestion/menus.html', {'proximos': proximos, 'pasados': pasados})

@staff_member_required
def crear_menu(request):
    if request.method == 'POST':
        form = MenuDiaForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('gestion:menus_cocina')
    else:
        form = MenuDiaForm()
    return render(request, 'gestion/form_menu.html', {'form': form, 'titulo': 'Nuevo menú del día'})

@staff_member_required
def editar_menu(request, menu_id):
    menu = get_object_or_404(MenuDia, pk=menu_id)
    if request.method == 'POST':
        form = MenuDiaForm(request.POST, instance=menu)
        if form.is_valid():
            form.save()
            return redirect('gestion:menus_cocina')
    else:
        form = MenuDiaForm(instance=menu)
    return render(request, 'gestion/form_menu.html', {'form': form, 'titulo': f'Editar {menu}'})

@staff_member_required
def borrar_menu(request, menu_id):
    menu = get_object_or_404(MenuDia, pk=menu_id)
    if request.method == 'POST':
        menu.delete()
        return redirect('gestion:menus_cocina')
    return render(request, 'gestion/confirmar_borrado_menu.html', {'menu': menu})


# ---------- Pedidos anonimizados y cuadro de mando ----------

@staff_member_required
def pedidos_cocina(request):
    # Sin datos del cliente: solo el día, el combo y los platos
    pedidos = PedidoMenu.objects.select_related('primero', 'segundo', 'postre').order_by('-fecha_entrega', 'id')
    return render(request, 'gestion/pedidos.html', {'pedidos': pedidos})

@staff_member_required
def cuadro_mando(request):
    hoy = timezone.localdate()
    pedidos = PedidoMenu.objects.all()

    # Veces que se ha pedido cada plato (sumando primero, segundo y postre)
    conteo = {}
    for campo in ['primero', 'segundo', 'postre']:
        for fila in pedidos.exclude(**{campo: None}).values(campo).annotate(n=Count('id')):
            conteo[fila[campo]] = conteo.get(fila[campo], 0) + fila['n']

    ranking = []
    for plato in Plato.objects.filter(pk__in=conteo.keys()):
        ranking.append({'plato': plato, 'veces': conteo[plato.pk]})
    ranking.sort(key=lambda fila: fila['veces'], reverse=True)
    maximo = ranking[0]['veces'] if ranking else 1
    for fila in ranking:
        fila['porcentaje'] = round(fila['veces'] * 100 / maximo)

    # Cuántas veces se ha pedido cada combo
    conteo_combos = {}
    for c in pedidos.values('primero', 'segundo', 'postre'):
        nombre = PedidoMenu.nombre_combo(c['primero'], c['segundo'], c['postre']) or 'Otro'
        conteo_combos[nombre] = conteo_combos.get(nombre, 0) + 1

    return render(request, 'gestion/cuadro_mando.html', {
        'total_pedidos': pedidos.count(),
        'pedidos_hoy': pedidos.filter(fecha_entrega=hoy).count(),
        'pedidos_proximos': pedidos.filter(fecha_entrega__gt=hoy).count(),
        'platos_servidos': sum(conteo.values()),
        'ranking': ranking,
        'combos': sorted(conteo_combos.items(), key=lambda x: x[1], reverse=True),
        'menus_proximos': MenuDia.objects.filter(fecha__gte=hoy).count(),
    })
