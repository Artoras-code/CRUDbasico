import re
from datetime import date

from rest_framework import serializers

from .forms import ANIO_MIN, TITULO_MAX, TITULO_MIN
from .models import Libro


class LibroSerializer(serializers.ModelSerializer):
    """Serializador con validación del servidor equivalente a LibroForm."""

    isbn = serializers.CharField(max_length=17)
    propietario = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Libro
        fields = [
            "id",
            "titulo",
            "anio_publicacion",
            "isbn",
            "estado",
            "propietario",
            "creado",
        ]
        read_only_fields = ["id", "propietario", "creado"]

    def get_propietario(self, obj):
        return obj.propietario.username if obj.propietario else None

    def validate_titulo(self, value):
        titulo = " ".join(value.split())
        if not (TITULO_MIN <= len(titulo) <= TITULO_MAX):
            raise serializers.ValidationError(
                f"El título debe tener entre {TITULO_MIN} y {TITULO_MAX} caracteres."
            )
        return titulo

    def validate_anio_publicacion(self, value):
        anio_max = date.today().year
        if not (ANIO_MIN <= value <= anio_max):
            raise serializers.ValidationError(
                f"El año debe estar entre {ANIO_MIN} y {anio_max}."
            )
        return value

    def validate_isbn(self, value):
        isbn = re.sub(r"[\s-]", "", value)
        if not isbn.isdigit() or len(isbn) not in (10, 13):
            raise serializers.ValidationError(
                "El ISBN debe tener 10 o 13 dígitos (se permiten guiones)."
            )

        duplicados = Libro.objects.filter(isbn=isbn)
        if self.instance is not None:
            duplicados = duplicados.exclude(pk=self.instance.pk)
        if duplicados.exists():
            raise serializers.ValidationError(
                "Ya existe un libro registrado con este ISBN."
            )

        return isbn
