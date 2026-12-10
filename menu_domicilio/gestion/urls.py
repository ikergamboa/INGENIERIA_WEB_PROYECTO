from django.urls import path
from . import views


app_name = 'gestion'

urlpatterns = [
    path('cocina/', views.panel_cocina, name='panel_cocina'),
    path('registro/', views.registro, name='registro'),
    path('registro/exito/', views.registro_exito, name='registro_exito'),
    path('login/', views.iniciar_sesion, name='login'),
    path('logout/', views.cerrar_sesion, name='logout'),
    path('cocina/crear/', views.crear_plato, name='crear_plato'),
    path('cocina/editar/<int:plato_id>/', views.editar_plato, name='editar_plato'),
    path('cocina/borrar/<int:plato_id>/', views.borrar_plato, name='borrar_plato'),
    # AJAX (JSON) del panel de cocina
    path('cocina/api/platos/<int:plato_id>/stock/', views.api_stock_plato, name='api_stock_plato'),
    path('cocina/api/platos/<int:plato_id>/', views.api_borrar_plato, name='api_borrar_plato'),
    path('cocina/menus/', views.menus_cocina, name='menus_cocina'),
    path('cocina/menus/crear/', views.crear_menu, name='crear_menu'),
    path('cocina/menus/editar/<int:menu_id>/', views.editar_menu, name='editar_menu'),
    path('cocina/menus/borrar/<int:menu_id>/', views.borrar_menu, name='borrar_menu'),
    path('cocina/pedidos/', views.pedidos_cocina, name='pedidos_cocina'),
    path('cocina/cuadro-de-mando/', views.cuadro_mando, name='cuadro_mando'),
]