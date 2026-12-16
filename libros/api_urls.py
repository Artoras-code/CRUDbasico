from django.urls import path

from . import api_views

urlpatterns = [
    path("auth/token/", api_views.ObtenerTokenView.as_view(), name="api_token"),
    path("auth/logout/", api_views.CerrarSesionTokenView.as_view(), name="api_logout"),
    path("libros/", api_views.LibroListCreateAPIView.as_view(), name="api_libro_list"),
    path(
        "libros/<int:pk>/",
        api_views.LibroDetailAPIView.as_view(),
        name="api_libro_detail",
    ),
]
