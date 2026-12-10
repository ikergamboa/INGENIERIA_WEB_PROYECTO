from django.shortcuts import render, redirect, get_object_or_404
from datetime import date

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import Pedido, PedidoMenu
from catalogo.models import Plato, MenuDia

@login_required
def mis_pedidos(request):
    # El superusuario no hace pedidos: su sitio es el panel de cocina
    if request.user.is_staff:
        return redirect('gestion:panel_cocina')

    # Obtenemos el cliente asociado al usuario actual de la sesión
    cliente_actual = request.user.cliente

    # Menús pedidos, ordenados por día de entrega (la plantilla los agrupa por día con regroup)
    menus = (PedidoMenu.objects.filter(cliente=cliente_actual)
             .select_related('primero', 'segundo', 'postre'))

    # Pedidos antiguos de platos sueltos (antes de existir los menús)
    pedidos = Pedido.objects.filter(cliente=cliente_actual)

    return render(request, 'Pedidos/mis_pedidos.html', {'menus': menus, 'pedidos': pedidos})

@login_required
def detalle_pedido(request, pedido_id):
    pedido = get_object_or_404(
        Pedido.objects.select_related('plato'),
        pk=pedido_id,
        cliente__usuario=request.user,
    )
    return render(request, 'Pedidos/detalle_pedido.html', {'pedido': pedido})


@login_required
def hacer_pedido(request, plato_id):
    if request.method == 'POST':
        # Comprobar si el usuario actual tiene un perfil de cliente asociado
        if not hasattr(request.user, 'cliente'):
            # Si es un superusuario/admin sin perfil de cliente
            return redirect('catalogo:menus_disponibles')

        plato = get_object_or_404(Plato, pk=plato_id)
        # Validamos la cantidad en el servidor: debe ser un entero mayor o igual que 1
        try:
            cantidad = int(request.POST.get('cantidad', 1))
        except (TypeError, ValueError):
            return redirect('catalogo:menus_disponibles')

        if cantidad < 1:
            return redirect('catalogo:menus_disponibles')

        if plato.num_disponible >= cantidad:
            plato.num_disponible -= cantidad
            plato.save()

            Pedido.objects.create(
                cliente=request.user.cliente,
                plato=plato,
                cantidad=cantidad
            )

            return redirect('pedidos:mis_pedidos')

    return redirect('catalogo:menus_disponibles')


@login_required
def detalle_menu(request, menu_id):
    # Resumen de un menú pedido (solo si es del cliente que ha iniciado sesión)
    menu = get_object_or_404(
        PedidoMenu.objects.select_related('primero', 'segundo', 'postre'),
        pk=menu_id,
        cliente__usuario=request.user,
    )
    return render(request, 'Pedidos/detalle_menu.html', {'menu': menu})


@login_required
def pedir_menu(request, anio, mes, dia):
    # Recibe el combo elegido en el menú del día y crea el pedido
    url_dia = reverse('catalogo:menu_dia', args=[anio, mes, dia])

    if request.method != 'POST' or request.user.is_staff or not hasattr(request.user, 'cliente'):
        return redirect('catalogo:empieza')

    try:
        fecha = date(anio, mes, dia)
    except ValueError:
        return redirect('catalogo:empieza')

    if fecha < timezone.localdate():
        return redirect('catalogo:empieza')

    menu = get_object_or_404(MenuDia, fecha=fecha)

    # Para cada categoría buscamos el plato elegido; tiene que ser de ese menú y de esa categoría
    elegidos = {}
    for campo, categoria in [('primero', 'PRIMERO'), ('segundo', 'SEGUNDO'), ('postre', 'POSTRE')]:
        plato_id = request.POST.get(campo, '')
        if plato_id:
            try:
                elegidos[campo] = menu.platos.get(pk=int(plato_id), categoria=categoria)
            except (ValueError, Plato.DoesNotExist):
                return redirect(url_dia + '?error=plato')
        else:
            elegidos[campo] = None

    # Solo se aceptan los combos permitidos
    if not PedidoMenu.nombre_combo(elegidos['primero'], elegidos['segundo'], elegidos['postre']):
        return redirect(url_dia + '?error=combo')

    with transaction.atomic():
        platos = [p for p in elegidos.values() if p]
        # Volvemos a leer el stock bloqueando las filas para no vender más de lo que hay
        bloqueados = Plato.objects.select_for_update().filter(pk__in=[p.pk for p in platos])
        if any(p.num_disponible < 1 for p in bloqueados):
            return redirect(url_dia + '?error=stock')
        for plato in bloqueados:
            plato.num_disponible -= 1
            plato.save()

        nuevo = PedidoMenu.objects.create(cliente=request.user.cliente, fecha_entrega=fecha, **elegidos)

    return redirect('pedidos:detalle_menu', menu_id=nuevo.id)
