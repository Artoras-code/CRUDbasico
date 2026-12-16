from django.contrib import admin

from .models import Libro


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = (
        "titulo",
        "anio_publicacion",
        "isbn",
        "estado",
        "propietario",
        "creado",
    )
    list_filter = ("estado", "propietario")
    search_fields = ("titulo", "isbn")
