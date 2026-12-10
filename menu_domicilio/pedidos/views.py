from django.shortcuts import render, redirect, get_object_or_404
from datetime import date

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import Pedido, PedidoMenu, LineaPedidoMenu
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
             .prefetch_related('lineas__plato'))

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
        PedidoMenu.objects.prefetch_related('lineas__plato'),
        pk=menu_id,
        cliente__usuario=request.user,
    )
    return render(request, 'Pedidos/detalle_menu.html', {'menu': menu})


@login_required
def pedir_menu(request, anio, mes, dia):
    # Recibe los platos elegidos en el menú del día (con sus cantidades) y crea el pedido.
    # El formulario manda un campo "cantidad_<id del plato>" por cada plato del menú.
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
    ids_menu = set(menu.platos.values_list('pk', flat=True))

    # Leemos las cantidades; cada plato tiene que ser de este menú
    cantidades = {}
    for nombre, valor in request.POST.items():
        if not nombre.startswith('cantidad_'):
            continue
        try:
            plato_id = int(nombre[len('cantidad_'):])
            cantidad = int(valor or 0)
        except ValueError:
            return redirect(url_dia + '?error=plato')
        if plato_id not in ids_menu or cantidad < 0 or cantidad > PedidoMenu.MAX_POR_PLATO:
            return redirect(url_dia + '?error=plato')
        if cantidad > 0:
            cantidades[plato_id] = cantidad

    # Hay que pedir al menos un plato o bebida
    if not cantidades:
        return redirect(url_dia + '?error=vacio')

    with transaction.atomic():
        # Volvemos a leer el stock bloqueando las filas para no vender más de lo que hay
        bloqueados = list(Plato.objects.select_for_update().filter(pk__in=cantidades.keys()))
        if any(p.num_disponible < cantidades[p.pk] for p in bloqueados):
            return redirect(url_dia + '?error=stock')

        nuevo = PedidoMenu.objects.create(cliente=request.user.cliente, fecha_entrega=fecha)
        for plato in bloqueados:
            plato.num_disponible -= cantidades[plato.pk]
            plato.save()
            LineaPedidoMenu.objects.create(pedido=nuevo, plato=plato, cantidad=cantidades[plato.pk])

    return redirect('pedidos:detalle_menu', menu_id=nuevo.id)
