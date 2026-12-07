from django.urls import path
from . import views


app_name = 'pedidos'

urlpatterns = [
    path('mis-pedidos/', views.mis_pedidos, name='mis_pedidos'),
    path('mis-pedidos/<int:pedido_id>/', views.detalle_pedido, name='detalle_pedido'),
    path('hacer/<int:plato_id>/', views.hacer_pedido, name='hacer_pedido'),
]
