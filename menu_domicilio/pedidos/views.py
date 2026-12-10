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


def _leer_cantidades(post, ids_validos, maximo):
    # Lee los campos "cantidad_<id del plato>" del formulario.
    # Devuelve {id: cantidad} con las cantidades mayores que 0, o None si algún dato no es válido.
    cantidades = {}
    for nombre, valor in post.items():
        if not nombre.startswith('cantidad_'):
            continue
        try:
            plato_id = int(nombre[len('cantidad_'):])
            cantidad = int(valor or 0)
        except ValueError:
            return None
        if plato_id not in ids_validos or cantidad < 0 or cantidad > maximo:
            return None
        if cantidad > 0:
            cantidades[plato_id] = cantidad
    return cantidades


def _crear_pedido(cliente, fecha, tipo, cantidades, precio_menu=None):
    # Descuenta el stock y crea el pedido con sus líneas, todo en una transacción.
    # Devuelve el pedido, o None si no hay stock suficiente de algún plato (y entonces no se guarda nada).
    with transaction.atomic():
        # Volvemos a leer el stock bloqueando las filas para no vender más de lo que hay
        bloqueados = list(Plato.objects.select_for_update().filter(pk__in=cantidades.keys()))
        if len(bloqueados) != len(cantidades) or any(p.num_disponible < cantidades[p.pk] for p in bloqueados):
            return None

        pedido = PedidoMenu.objects.create(cliente=cliente, fecha_entrega=fecha, tipo=tipo, precio_menu=precio_menu)
        for plato in bloqueados:
            plato.num_disponible -= cantidades[plato.pk]
            plato.save()
            LineaPedidoMenu.objects.create(pedido=pedido, plato=plato, cantidad=cantidades[plato.pk])
    return pedido


@login_required
def pedir_menu(request, anio, mes, dia):
    # Pedido del menú del día a precio cerrado.
    # Reglas: al menos 1 y como mucho 2 platos entre primeros y segundos, 1 postre y 1 bebida como máximo.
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
    categoria_de = dict(menu.platos.values_list('pk', 'categoria'))

    # Cada plato tiene que ser de este menú
    cantidades = _leer_cantidades(request.POST, set(categoria_de), MenuDia.MAX_PRINCIPALES)
    if cantidades is None:
        return redirect(url_dia + '?error=plato')

    # Contamos lo elegido por grupos
    principales = sum(n for pk, n in cantidades.items() if categoria_de[pk] in ('PRIMERO', 'SEGUNDO'))
    postres = sum(n for pk, n in cantidades.items() if categoria_de[pk] == 'POSTRE')
    bebidas = sum(n for pk, n in cantidades.items() if categoria_de[pk] == 'BEBIDA')

    if principales == 0:
        return redirect(url_dia + '?error=principal')
    if principales > MenuDia.MAX_PRINCIPALES or postres > MenuDia.MAX_POSTRES or bebidas > MenuDia.MAX_BEBIDAS:
        return redirect(url_dia + '?error=limite')

    nuevo = _crear_pedido(request.user.cliente, fecha, 'MENU', cantidades, precio_menu=menu.precio)
    if nuevo is None:
        return redirect(url_dia + '?error=stock')
    return redirect('pedidos:detalle_menu', menu_id=nuevo.id)


@login_required
def pedir_carta(request):
    # Pedido de platos sueltos de la carta (cada uno a su precio) para un día de entrega
    url_carta = reverse('catalogo:menus_disponibles')

    if request.method != 'POST' or request.user.is_staff or not hasattr(request.user, 'cliente'):
        return redirect(url_carta)

    # Fecha de entrega: hoy o un día posterior
    try:
        fecha = date.fromisoformat(request.POST.get('fecha_entrega', ''))
    except ValueError:
        return redirect(url_carta + '?error=fecha')
    if fecha < timezone.localdate():
        return redirect(url_carta + '?error=fecha')

    ids_platos = set(Plato.objects.values_list('pk', flat=True))
    cantidades = _leer_cantidades(request.POST, ids_platos, PedidoMenu.MAX_POR_PLATO)
    if cantidades is None:
        return redirect(url_carta + '?error=plato')
    if not cantidades:
        return redirect(url_carta + '?error=vacio')

    nuevo = _crear_pedido(request.user.cliente, fecha, 'CARTA', cantidades)
    if nuevo is None:
        return redirect(url_carta + '?error=stock')
    return redirect('pedidos:detalle_menu', menu_id=nuevo.id)
