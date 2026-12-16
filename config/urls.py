from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from libros.api_views import healthz
from libros.views import LogoutSeguroView


urlpatterns = [
    # Comprobación de salud y revisión desplegada
    path("healthz/", healthz, name="healthz"),

    # Panel de administración
    path("admin/", admin.site.urls),

    # Inicio de sesión web
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html"
        ),
        name="login",
    ),

    # Cierre de sesión web seguro
    path(
        "logout/",
        LogoutSeguroView.as_view(),
        name="logout",
    ),

    # API REST segura
    path("api/", include("libros.api_urls")),

    # Rutas del CRUD web
    path("", include("libros.urls")),
]
