import os

from django.contrib.auth import authenticate
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Libro
from .serializers import LibroSerializer


class TienePermisoLibroYPropietario(BasePermission):
    """Exige permiso Django según método HTTP y propiedad sobre el registro."""

    PERMISOS_POR_METODO = {
        "GET": "libros.view_libro",
        "HEAD": "libros.view_libro",
        "OPTIONS": "libros.view_libro",
        "POST": "libros.add_libro",
        "PUT": "libros.change_libro",
        "PATCH": "libros.change_libro",
        "DELETE": "libros.delete_libro",
    }

    message = "No tienes permiso para acceder o modificar este registro privado."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        permiso = self.PERMISOS_POR_METODO.get(request.method)
        if not permiso:
            return False
        return request.user.has_perm(permiso)

    def has_object_permission(self, request, view, obj):
        return obj.propietario_id == request.user.id


class ObtenerTokenView(APIView):
    """Autenticación de la API mediante credenciales y entrega de Token."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = (request.data.get("username") or "").strip()
        password = request.data.get("password") or ""

        if not username or not password:
            return Response(
                {"detail": "Debes ingresar usuario y contraseña."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request=request, username=username, password=password)
        if user is None or not user.is_active:
            return Response(
                {"detail": "Credenciales inválidas."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        token, _ = Token.objects.get_or_create(user=user)
        permisos_libros = sorted(
            p for p in user.get_all_permissions() if p.startswith("libros.")
        )
        return Response(
            {
                "token": token.key,
                "username": user.username,
                "permisos": permisos_libros,
            },
            status=status.HTTP_200_OK,
        )


class CerrarSesionTokenView(APIView):
    """Revoca el token activo del usuario autenticado."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.auth is not None:
            request.auth.delete()
        return Response(
            {"detail": "Token revocado correctamente."},
            status=status.HTTP_200_OK,
        )


class LibroListCreateAPIView(APIView):
    """Lista los libros privados del usuario autenticado y crea nuevos registros."""

    permission_classes = [IsAuthenticated, TienePermisoLibroYPropietario]

    def get(self, request):
        libros = Libro.objects.filter(propietario=request.user)
        serializer = LibroSerializer(libros, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = LibroSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        serializer.save(propietario=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class LibroDetailAPIView(APIView):
    """Consulta, modifica o elimina un libro privado verificando su propietario."""

    permission_classes = [IsAuthenticated, TienePermisoLibroYPropietario]

    def _obtener_libro(self, request, pk):
        libro = get_object_or_404(Libro, pk=pk)
        self.check_object_permissions(request, libro)
        return libro

    def get(self, request, pk):
        libro = self._obtener_libro(request, pk)
        serializer = LibroSerializer(libro)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk):
        libro = self._obtener_libro(request, pk)
        serializer = LibroSerializer(libro, data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        libro = self._obtener_libro(request, pk)
        serializer = LibroSerializer(libro, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, pk):
        libro = self._obtener_libro(request, pk)
        libro.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@require_GET
def healthz(request):
    """Verifica disponibilidad de la base de datos y revisión publicada sin datos sensibles."""
    revision = (
        os.environ.get("RENDER_GIT_COMMIT")
        or os.environ.get("APP_REVISION")
        or "local"
    )
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return JsonResponse(
            {
                "status": "error",
                "database": "unavailable",
                "revision": revision,
            },
            status=503,
        )

    return JsonResponse(
        {
            "status": "ok",
            "database": "ok",
            "revision": revision,
        },
        status=200,
    )
