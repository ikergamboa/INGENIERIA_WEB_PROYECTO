from django.urls import path
from . import views


app_name = 'pedidos'

urlpatterns = [
    path('mis-pedidos/', views.mis_pedidos, name='mis_pedidos'),
    path('mis-pedidos/<int:pedido_id>/', views.detalle_pedido, name='detalle_pedido'),
    path('hacer/<int:plato_id>/', views.hacer_pedido, name='hacer_pedido'),
    path('menu/<int:menu_id>/', views.detalle_menu, name='detalle_menu'),
    path('pedir/<int:anio>/<int:mes>/<int:dia>/', views.pedir_menu, name='pedir_menu'),
    path('carta/pedir/', views.pedir_carta, name='pedir_carta'),
]
