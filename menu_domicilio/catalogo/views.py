#from django.http import HttpResponse
#from django.shortcuts import render
import calendar
from datetime import date

from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.generic import ListView

from .models import Plato, MenuDia
from pedidos.models import PedidoMenu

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
        platos = context['platos'].filter(num_disponible__gt=0)
        context['secciones'] = [
            {'titulo': 'Primeros', 'clave': 'PRIMERO', 'platos': platos.filter(categoria='PRIMERO')},
            {'titulo': 'Segundos', 'clave': 'SEGUNDO', 'platos': platos.filter(categoria='SEGUNDO')},
            {'titulo': 'Postres',  'clave': 'POSTRE',  'platos': platos.filter(categoria='POSTRE')},
            {'titulo': 'Bebidas',  'clave': 'BEBIDA',  'platos': platos.filter(categoria='BEBIDA')},
        ]
        return context


def empieza(request):
    # Calendario del mes: los días con menú (de hoy en adelante) se pueden pulsar
    if request.user.is_staff:
        return redirect('gestion:panel_cocina')

    hoy = timezone.localdate()
    try:
        anio = int(request.GET.get('anio', hoy.year))
        mes = int(request.GET.get('mes', hoy.month))
        primer_dia = date(anio, mes, 1)
    except ValueError:
        primer_dia = date(hoy.year, hoy.month, 1)

    # Mes anterior y siguiente para las flechas
    anterior = date(primer_dia.year - 1, 12, 1) if primer_dia.month == 1 else date(primer_dia.year, primer_dia.month - 1, 1)
    siguiente = date(primer_dia.year + 1, 1, 1) if primer_dia.month == 12 else date(primer_dia.year, primer_dia.month + 1, 1)

    fechas_con_menu = set(
        MenuDia.objects.filter(fecha__year=primer_dia.year, fecha__month=primer_dia.month, fecha__gte=hoy)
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

    proximos = MenuDia.objects.filter(fecha__gte=hoy)[:5]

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
    # Menú de un día: el cliente elige los platos y bebidas que quiera y cuántos de cada uno
    if request.user.is_staff:
        return redirect('gestion:panel_cocina')

    try:
        fecha = date(anio, mes, dia)
    except ValueError:
        return redirect('catalogo:empieza')

    if fecha < timezone.localdate():
        return redirect('catalogo:empieza')

    menu = get_object_or_404(MenuDia, fecha=fecha)
    secciones = []
    for titulo, categoria, sin in [('Primeros', 'PRIMERO', 'Sin primero'), ('Segundos', 'SEGUNDO', 'Sin segundo'),
                                   ('Postres', 'POSTRE', 'Sin postre'), ('Bebidas', 'BEBIDA', 'Sin bebida')]:
        platos = list(menu.platos_de(categoria))
        for plato in platos:
            # No se pueden pedir más unidades de las que quedan ni más del máximo por plato
            plato.max_pedido = min(plato.num_disponible, PedidoMenu.MAX_POR_PLATO)
        secciones.append({'titulo': titulo, 'clave': categoria, 'sin': sin, 'platos': platos})

    return render(request, 'Catalogo/menu_dia.html', {
        'menu': menu,
        'secciones': secciones,
        'error': request.GET.get('error'),
    })
