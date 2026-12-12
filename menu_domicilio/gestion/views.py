from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
import json

from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_http_methods
from pedidos.models import Cliente
from catalogo.models import Plato
from .forms import RegistroForm
from django.contrib.auth import authenticate, login, logout
from .forms import LoginForm, MenuDiaForm
from django.db.models import Sum
from django.utils import timezone
from catalogo.models import MenuDia
from pedidos.models import PedidoMenu, LineaPedidoMenu
from django.contrib.admin.views.decorators import staff_member_required
from catalogo.forms import PlatoForm

def registro(request):
    if request.method == 'POST':
        # 1. Asociamos los datos recibidos al formulario y los validamos
        form = RegistroForm(request.POST)
        if not form.is_valid():
            # Mostramos el primer error concreto (contraseña corta, correo repetido...)
            errores = [e for lista in form.errors.values() for e in lista]
            return render(request, 'gestion/registro.html', {
                'error': errores[0] if errores else 'Revisa los datos del formulario.'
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
                # La cocina va a su panel y los clientes a la página de inicio
                if user.is_staff:
                    return redirect('gestion:panel_cocina')
                return redirect('inicio')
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
    return render(request, 'gestion/form_plato.html', {'form': form, 'titulo': 'Añadir nuevo plato'})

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
    pedidos = PedidoMenu.objects.prefetch_related('lineas__plato').order_by('-fecha_entrega', 'id')
    return render(request, 'gestion/pedidos.html', {'pedidos': pedidos})

@staff_member_required
def cuadro_mando(request):
    hoy = timezone.localdate()
    pedidos = PedidoMenu.objects.all()

    # Unidades pedidas de cada plato (sumando las cantidades de todas las líneas)
    conteo = {}
    for fila in (LineaPedidoMenu.objects.exclude(plato=None)
                 .values('plato').annotate(n=Sum('cantidad'))):
        conteo[fila['plato']] = fila['n']

    ranking = []
    for plato in Plato.objects.filter(pk__in=conteo.keys()):
        ranking.append({'plato': plato, 'veces': conteo[plato.pk]})
    ranking.sort(key=lambda fila: fila['veces'], reverse=True)
    maximo = ranking[0]['veces'] if ranking else 1
    for fila in ranking:
        fila['porcentaje'] = round(fila['veces'] * 100 / maximo)

    # Cuántas veces se ha pedido cada combo
    conteo_combos = {}
    for pedido in pedidos.filter(tipo='MENU').prefetch_related('lineas__plato'):
        nombre = pedido.combo
        conteo_combos[nombre] = conteo_combos.get(nombre, 0) + 1

    return render(request, 'gestion/cuadro_mando.html', {
        'total_pedidos': pedidos.count(),
        'pedidos_carta': pedidos.filter(tipo='CARTA').count(),
        'pedidos_hoy': pedidos.filter(fecha_entrega=hoy).count(),
        'pedidos_proximos': pedidos.filter(fecha_entrega__gt=hoy).count(),
        'platos_servidos': sum(conteo.values()),
        'ranking': ranking,
        'combos': sorted(conteo_combos.items(), key=lambda x: x[1], reverse=True),
        'menus_proximos': MenuDia.objects.filter(fecha__gte=hoy).count(),
    })


# ---------- AJAX del Panel de Cocina (respuestas en JSON) ----------
# El JavaScript del panel (static/js/panel_cocina.js) llama a estas vistas con fetch(),
# envía los datos en JSON y actualiza la tabla con la respuesta sin recargar la página.

def _solo_cocina_json(vista):
    # Igual que @staff_member_required, pero responde con JSON en vez de redirigir al login
    def envoltura(request, *args, **kwargs):
        if not (request.user.is_authenticated and request.user.is_staff):
            return JsonResponse({'ok': False, 'error': 'No tienes permiso para hacer esto.'}, status=403)
        return vista(request, *args, **kwargs)
    return envoltura


@_solo_cocina_json
@require_http_methods(['PATCH'])
def api_stock_plato(request, plato_id):
    # Update: cambia el stock de un plato. Cuerpo JSON: {"cambio": 1} o {"cambio": -1}
    plato = Plato.objects.filter(pk=plato_id).first()
    if plato is None:
        return JsonResponse({'ok': False, 'error': 'El plato no existe.'}, status=404)

    try:
        datos = json.loads(request.body)
        cambio = int(datos.get('cambio'))
    except (ValueError, TypeError, AttributeError):
        return JsonResponse({'ok': False, 'error': 'Datos no válidos.'}, status=400)

    if cambio not in (1, -1):
        return JsonResponse({'ok': False, 'error': 'El cambio debe ser 1 o -1.'}, status=400)
    if plato.num_disponible + cambio < 0:
        return JsonResponse({'ok': False, 'error': 'El stock no puede ser negativo.'}, status=400)

    plato.num_disponible += cambio
    plato.save(update_fields=['num_disponible'])
    return JsonResponse({'ok': True, 'id': plato.pk, 'num_disponible': plato.num_disponible})


@_solo_cocina_json
@require_http_methods(['DELETE'])
def api_borrar_plato(request, plato_id):
    # Delete: borra un plato y devuelve su id para quitar la fila de la tabla
    plato = Plato.objects.filter(pk=plato_id).first()
    if plato is None:
        return JsonResponse({'ok': False, 'error': 'El plato no existe.'}, status=404)

    nombre = plato.nombre
    plato.delete()
    return JsonResponse({'ok': True, 'id': plato_id, 'mensaje': f'Plato "{nombre}" eliminado.'})
