import getpass
import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management.base import BaseCommand, CommandError

from libros.models import Libro


class Command(BaseCommand):
    help = (
        "Crea dos usuarios normales ficticios (ana_editora y bruno_editor) y un "
        "usuario de solo lectura (carla_lectora) con libros de prueba para "
        "demostrar P1-P4 sin utilizar superusuario."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            dest="password",
            help="Contraseña temporal para los usuarios ficticios (o usar env DEMO_USERS_PASSWORD).",
        )

    def handle(self, *args, **options):
        password = options.get("password") or os.environ.get("DEMO_USERS_PASSWORD")
        if not password:
            password = getpass.getpass(
                "Contraseña temporal para usuarios ficticios (mín. 10 caracteres): "
            )

        if len(password) < 10:
            raise CommandError("La contraseña debe tener al menos 10 caracteres.")

        User = get_user_model()
        permisos_crud = ("view_libro", "add_libro", "change_libro", "delete_libro")
        definiciones = [
            ("ana_editora", permisos_crud),
            ("bruno_editor", permisos_crud),
            ("carla_lectora", ("view_libro",)),
        ]

        usuarios = {}
        for username, codenames in definiciones:
            usuario, creado = User.objects.get_or_create(
                username=username,
                defaults={"is_staff": False, "is_superuser": False},
            )
            usuario.is_staff = False
            usuario.is_superuser = False
            usuario.set_password(password)
            usuario.save()

            perms = Permission.objects.filter(
                content_type__app_label="libros",
                codename__in=codenames,
            )
            usuario.user_permissions.set(perms)
            usuarios[username] = usuario
            estado = "creado" if creado else "actualizado"
            self.stdout.write(f"Usuario normal '{username}' {estado} ({', '.join(codenames)}).")

        datos_iniciales = [
            (
                usuarios["ana_editora"],
                {
                    "titulo": "El Aleph (Privado de Ana)",
                    "anio_publicacion": 1949,
                    "isbn": "9788420633114",
                    "estado": "disponible",
                },
            ),
            (
                usuarios["bruno_editor"],
                {
                    "titulo": "Pedro Páramo (Privado de Bruno)",
                    "anio_publicacion": 1955,
                    "isbn": "9788437604183",
                    "estado": "prestado",
                },
            ),
        ]

        for propietario, datos in datos_iniciales:
            libro, creado = Libro.objects.get_or_create(
                isbn=datos["isbn"],
                defaults={**datos, "propietario": propietario},
            )
            if not creado and libro.propietario is None:
                libro.propietario = propietario
                libro.save(update_fields=["propietario"])
            self.stdout.write(
                f"Libro #{libro.pk} '{libro.titulo}' -> propietario: {libro.propietario.username}"
            )
