#from django.http import HttpResponse
#from django.shortcuts import render
import calendar
from datetime import date

from django.db.models import Count, Q
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.generic import ListView

from .models import Plato, MenuDia
from pedidos.models import PedidoMenu

# Mínimo de platos distintos con stock (entre primeros y segundos) para que un menú se pueda pedir
MIN_PRINCIPALES_CON_STOCK = 2


def menus_pedibles(menus):
    # Deja solo los menús con al menos 2 platos distintos con stock entre primeros y segundos
    # (2 primeros, 2 segundos o 1 primero y 1 segundo). Lo cuenta la base de datos en una sola consulta.
    return menus.annotate(principales_con_stock=Count(
        'platos',
        filter=Q(platos__categoria__in=['PRIMERO', 'SEGUNDO'], platos__num_disponible__gt=0),
        distinct=True,
    )).filter(principales_con_stock__gte=MIN_PRINCIPALES_CON_STOCK)

MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio',
         'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
DIAS_SEMANA = ['L', 'M', 'X', 'J', 'V', 'S', 'D']

# def menus_disponibles(request):
#     # Consultamos todos los platos de la base de datos (QuerySet API)
#     platos = Plato.objects.all()
    
#     # Enviamos los datos a la plantilla HTML
#     return render(request, 'catalogo/menus.html', {'platos': platos})

#SUSITUIR POR LA FUNCION ANTERIOR
class MenusDisponiblesView(ListView):
    # model define sobre qué tabla de la BD se hace la consulta (equivale a Plato.objects.all())
    model = Plato 
    
    # template_name sobrescribe la plantilla por defecto para usar la tuya
    template_name = 'Catalogo/menus.html' 
    
    # context_object_name define el nombre de la variable que recibirá el HTML
    context_object_name = 'platos'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Solo los platos con stock: así una sección sin platos muestra "Próximamente"
        platos = list(context['platos'].filter(num_disponible__gt=0))
        for plato in platos:
            # Máximo de unidades que se pueden pedir de cada plato
            plato.max_pedido = min(plato.num_disponible, PedidoMenu.MAX_POR_PLATO)
        context['secciones'] = [
            {'titulo': titulo, 'clave': clave, 'platos': [p for p in platos if p.categoria == clave]}
            for titulo, clave in [('Primeros', 'PRIMERO'), ('Segundos', 'SEGUNDO'),
                                  ('Postres', 'POSTRE'), ('Bebidas', 'BEBIDA')]
        ]
        # Los clientes (no la cocina) pueden pedir platos sueltos desde la carta
        usuario = self.request.user
        context['puede_pedir'] = usuario.is_authenticated and not usuario.is_staff
        context['hoy'] = timezone.localdate()
        context['error'] = self.request.GET.get('error')
        return context


def empieza(request):
    # Calendario del mes: los días con menú (de hoy en adelante) se pueden pulsar
    if request.user.is_staff:
        return redirect('gestion:panel_cocina')

    hoy = timezone.localdate()
    try:
        anio = int(request.GET.get('anio', hoy.year))
        mes = int(request.GET.get('mes', hoy.month))
        # Si alguien pone a mano un año fuera de rango, mostramos el mes actual
        # (con años extremos, el mes anterior o el siguiente se salen de lo que admite Python)
        if not 2000 <= anio <= 2100:
            raise ValueError
        primer_dia = date(anio, mes, 1)
    except ValueError:
        primer_dia = date(hoy.year, hoy.month, 1)

    # Mes anterior y siguiente para las flechas
    anterior = date(primer_dia.year - 1, 12, 1) if primer_dia.month == 1 else date(primer_dia.year, primer_dia.month - 1, 1)
    siguiente = date(primer_dia.year + 1, 1, 1) if primer_dia.month == 12 else date(primer_dia.year, primer_dia.month + 1, 1)

    # Solo se marcan los días cuyo menú se puede pedir (ver menus_pedibles)
    fechas_con_menu = set(
        menus_pedibles(MenuDia.objects.filter(fecha__year=primer_dia.year, fecha__month=primer_dia.month, fecha__gte=hoy))
        .values_list('fecha', flat=True)
    )

    # Semanas del mes (cada semana es una lista de 7 fechas, de lunes a domingo)
    semanas = []
    for semana in calendar.Calendar(firstweekday=0).monthdatescalendar(primer_dia.year, primer_dia.month):
        semanas.append([
            {
                'fecha': dia,
                'del_mes': dia.month == primer_dia.month,
                'con_menu': dia in fechas_con_menu,
                'hoy': dia == hoy,
            }
            for dia in semana
        ])

    proximos = menus_pedibles(MenuDia.objects.filter(fecha__gte=hoy))[:5]

    return render(request, 'Catalogo/empieza.html', {
        'titulo_mes': f"{MESES[primer_dia.month - 1]} {primer_dia.year}",
        'dias_semana': DIAS_SEMANA,
        'semanas': semanas,
        'anterior': anterior,
        'siguiente': siguiente,
        'mostrar_anterior': anterior >= date(hoy.year, hoy.month, 1),
        'proximos': proximos,
    })


def menu_dia(request, anio, mes, dia):
    # Menú de un día a precio cerrado: el cliente elige hasta 2 platos entre primeros y segundos,
    # 1 postre y 1 bebida. Los precios individuales de los platos no se muestran.
    if request.user.is_staff:
        return redirect('gestion:panel_cocina')

    try:
        fecha = date(anio, mes, dia)
    except ValueError:
        return redirect('catalogo:empieza')

    if fecha < timezone.localdate():
        return redirect('catalogo:empieza')

    menu = get_object_or_404(MenuDia, fecha=fecha)
    limites = {'principal': MenuDia.MAX_PRINCIPALES, 'postre': MenuDia.MAX_POSTRES, 'bebida': MenuDia.MAX_BEBIDAS}
    secciones = []
    for titulo, categoria, grupo, sin in [
        ('Primeros', 'PRIMERO', 'principal', 'Sin primero'),
        ('Segundos', 'SEGUNDO', 'principal', 'Sin segundo'),
        ('Postres', 'POSTRE', 'postre', 'Sin postre'),
        ('Bebidas', 'BEBIDA', 'bebida', 'Sin bebida'),
    ]:
        platos = list(menu.platos_de(categoria))
        for plato in platos:
            # No se pueden pedir más unidades de las que quedan ni más de lo que permite el menú
            plato.max_pedido = min(plato.num_disponible, limites[grupo])
        secciones.append({'titulo': titulo, 'clave': categoria, 'grupo': grupo, 'sin': sin, 'platos': platos})

    return render(request, 'Catalogo/menu_dia.html', {
        'menu': menu,
        'secciones': secciones,
        'limites': limites,
        'error': request.GET.get('error'),
    })
