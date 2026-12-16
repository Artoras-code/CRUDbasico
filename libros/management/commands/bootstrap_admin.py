import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Crea un superusuario inicial leyendo credenciales desde variables de "
        "entorno temporales (BOOTSTRAP_ADMIN_USERNAME, BOOTSTRAP_ADMIN_PASSWORD, "
        "BOOTSTRAP_ADMIN_EMAIL). Retirar esas variables tras confirmar el acceso."
    )

    def handle(self, *args, **options):
        username = os.environ.get("BOOTSTRAP_ADMIN_USERNAME", "").strip()
        password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD", "")
        email = os.environ.get("BOOTSTRAP_ADMIN_EMAIL", "").strip()

        if not username or not password:
            self.stdout.write(
                "Bootstrap omitido: variables temporales no configuradas."
            )
            return

        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(
                f"Bootstrap omitido: el usuario '{username}' ya existe."
            )
            return

        User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Administrador '{username}' creado. Recuerda eliminar las "
                "variables temporales BOOTSTRAP_ADMIN_* del entorno."
            )
        )
