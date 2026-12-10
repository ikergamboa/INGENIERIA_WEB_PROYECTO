from django.contrib import admin
from .models import Cliente, Pedido, PedidoMenu, LineaPedidoMenu

# Register your models here.


class LineaPedidoMenuInline(admin.TabularInline):
    model = LineaPedidoMenu
    extra = 0


@admin.register(PedidoMenu)
class PedidoMenuAdmin(admin.ModelAdmin):
    list_display = ('id', 'tipo', 'fecha_entrega', 'cliente', 'combo', 'total')
    list_filter = ('tipo', 'fecha_entrega')
    inlines = [LineaPedidoMenuInline]


admin.site.register(Cliente)
admin.site.register(Pedido)
