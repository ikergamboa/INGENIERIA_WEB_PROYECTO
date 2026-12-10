from django.urls import path
#from . import views
from .views import MenusDisponiblesView, empieza, menu_dia

app_name = 'catalogo'

urlpatterns = [
 #path('menus/', views.menus_disponibles, name='menus_disponibles'),
 #SUSITUIR POR LA LINEA ANTERIOR
 path('menus/', MenusDisponiblesView.as_view(), name='menus_disponibles'),
 path('empieza/', empieza, name='empieza'),
 path('empieza/<int:anio>/<int:mes>/<int:dia>/', menu_dia, name='menu_dia'),
]