import json
import os
from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import DatabaseError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from rest_framework.authtoken.models import Token

from .forms import LibroForm
from .models import Libro


def datos(**cambios):
    """Datos válidos base para las pruebas."""
    base = {
        "titulo": "Cien años de soledad",
        "anio_publicacion": 1967,
        "isbn": "978-0307474728",
        "estado": "disponible",
    }
    base.update(cambios)
    return base


def crear_usuario(username, permisos=()):
    """Crea un usuario ficticio normal (no superusuario) con los permisos indicados."""
    usuario = get_user_model().objects.create_user(
        username=username,
        password="ClaveTemporal-Pruebas-2026!",
    )

    for codigo in permisos:
        permiso = Permission.objects.get(
            content_type__app_label="libros",
            codename=codigo,
        )
        usuario.user_permissions.add(permiso)

    return usuario


class ValidacionAnioTests(TestCase):

    def test_caso1_anio_dentro_del_rango_se_acepta(self):
        self.assertTrue(
            LibroForm(datos(anio_publicacion=1967)).is_valid()
        )

    def test_caso2_anio_bajo_el_minimo_se_rechaza(self):
        f = LibroForm(datos(anio_publicacion=1499))
        self.assertFalse(f.is_valid())
        self.assertIn("anio_publicacion", f.errors)

    def test_caso3_anio_minimo_exacto_se_acepta(self):
        self.assertTrue(
            LibroForm(datos(anio_publicacion=1500)).is_valid()
        )

    def test_caso3b_anio_maximo_exacto_se_acepta_y_el_siguiente_no(self):
        actual = date.today().year

        self.assertTrue(
            LibroForm(datos(anio_publicacion=actual)).is_valid()
        )
        self.assertFalse(
            LibroForm(datos(anio_publicacion=actual + 1)).is_valid()
        )


class ValidacionIsbnTests(TestCase):

    def test_caso4_isbn_legitimo_se_acepta(self):
        f = LibroForm(datos(isbn="978-0307474728"))
        self.assertTrue(f.is_valid())
        self.assertEqual(
            f.cleaned_data["isbn"],
            "9780307474728",
        )

    def test_caso5a_isbn_faltante_se_rechaza(self):
        f = LibroForm(datos(isbn=""))
        self.assertFalse(f.is_valid())
        self.assertIn("isbn", f.errors)

    def test_caso5b_isbn_con_letras_se_rechaza(self):
        f = LibroForm(datos(isbn="97803074ABCDE"))
        self.assertFalse(f.is_valid())
        self.assertIn("isbn", f.errors)

    def test_caso6_isbn_frontera_10_acepta_y_9_o_12_rechaza(self):
        self.assertTrue(
            LibroForm(datos(isbn="0306406152")).is_valid()
        )
        self.assertFalse(
            LibroForm(datos(isbn="030640615")).is_valid()
        )
        self.assertFalse(
            LibroForm(datos(isbn="978030747472")).is_valid()
        )


class VistaBackendTests(TestCase):
    """Comprueba las validaciones con un usuario autorizado."""

    def setUp(self):
        self.usuario = crear_usuario(
            "editor_prueba",
            permisos=("view_libro", "add_libro"),
        )
        self.client.force_login(self.usuario)

    def test_post_invalido_no_guarda_nada(self):
        resp = self.client.post(
            reverse("libro_create"),
            datos(anio_publicacion=1499, isbn="123"),
        )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Libro.objects.count(), 0)

    def test_post_valido_guarda_y_redirige(self):
        resp = self.client.post(
            reverse("libro_create"),
            datos(),
        )

        self.assertRedirects(
            resp,
            reverse("libro_list"),
        )
        self.assertEqual(Libro.objects.count(), 1)


class AutenticacionAutorizacionTests(TestCase):

    def setUp(self):
        self.libro = Libro.objects.create(**datos(isbn="9780307474728"))

    def test_anonimo_no_puede_ver_listado(self):
        respuesta = self.client.get(reverse("libro_list"))

        self.assertRedirects(
            respuesta,
            "/login/?next=/",
        )

    def test_anonimo_no_puede_crear(self):
        respuesta = self.client.post(
            reverse("libro_create"),
            datos(isbn="0306406152"),
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Libro.objects.count(), 1)

    def test_anonimo_no_puede_editar(self):
        respuesta = self.client.post(
            reverse("libro_update", args=[self.libro.pk]),
            datos(titulo="Título modificado"),
        )

        self.assertEqual(respuesta.status_code, 302)
        self.libro.refresh_from_db()
        self.assertEqual(
            self.libro.titulo,
            "Cien años de soledad",
        )

    def test_anonimo_no_puede_eliminar(self):
        respuesta = self.client.post(
            reverse("libro_delete", args=[self.libro.pk]),
        )

        self.assertEqual(respuesta.status_code, 302)
        self.assertTrue(
            Libro.objects.filter(pk=self.libro.pk).exists()
        )

    def test_usuario_sin_permisos_recibe_403(self):
        usuario = crear_usuario("sin_permisos")
        self.client.force_login(usuario)

        for nombre in ("libro_list", "libro_create"):
            with self.subTest(ruta=nombre):
                respuesta = self.client.get(reverse(nombre))
                self.assertEqual(respuesta.status_code, 403)

    def test_lector_puede_consultar_pero_no_crear(self):
        usuario = crear_usuario(
            "lector",
            permisos=("view_libro",),
        )
        self.client.force_login(usuario)

        self.assertEqual(
            self.client.get(reverse("libro_list")).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                reverse("libro_create"),
                datos(isbn="0306406152"),
            ).status_code,
            403,
        )
        self.assertEqual(Libro.objects.count(), 1)

    def test_usuario_sin_permiso_no_puede_editar(self):
        usuario = crear_usuario(
            "lector_edicion",
            permisos=("view_libro",),
        )
        self.client.force_login(usuario)

        respuesta = self.client.post(
            reverse("libro_update", args=[self.libro.pk]),
            datos(titulo="Cambio prohibido"),
        )

        self.assertEqual(respuesta.status_code, 403)
        self.libro.refresh_from_db()
        self.assertEqual(
            self.libro.titulo,
            "Cien años de soledad",
        )

    def test_usuario_sin_permiso_no_puede_eliminar(self):
        usuario = crear_usuario(
            "lector_eliminacion",
            permisos=("view_libro",),
        )
        self.client.force_login(usuario)

        respuesta = self.client.post(
            reverse("libro_delete", args=[self.libro.pk]),
        )

        self.assertEqual(respuesta.status_code, 403)
        self.assertTrue(
            Libro.objects.filter(pk=self.libro.pk).exists()
        )


class LoginLogoutTests(TestCase):

    def setUp(self):
        self.usuario = crear_usuario("usuario_login")
        self.clave = "ClaveTemporal-Pruebas-2026!"

    def test_login_correcto(self):
        respuesta = self.client.post(
            reverse("login"),
            {
                "username": "usuario_login",
                "password": self.clave,
            },
        )

        self.assertRedirects(
            respuesta,
            reverse("libro_list"),
            fetch_redirect_response=False,
        )
        self.assertEqual(
            int(self.client.session["_auth_user_id"]),
            self.usuario.pk,
        )

    def test_login_incorrecto(self):
        respuesta = self.client.post(
            reverse("login"),
            {
                "username": "usuario_login",
                "password": "incorrecta",
            },
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )
        self.assertContains(
            respuesta,
            "Usuario o contraseña incorrectos",
        )

    def test_logout_rechaza_get_y_acepta_post(self):
        self.client.force_login(self.usuario)

        respuesta_get = self.client.get(reverse("logout"))
        self.assertEqual(respuesta_get.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

        respuesta_post = self.client.post(reverse("logout"))

        self.assertRedirects(
            respuesta_post,
            reverse("login"),
        )
        self.assertNotIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_logout_requiere_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)

        respuesta = cliente.post(reverse("logout"))

        self.assertEqual(respuesta.status_code, 403)
        self.assertIn(
            "_auth_user_id",
            cliente.session,
        )


class ApiSeguridadTests(TestCase):
    """Pruebas automatizadas de la API REST: operación válida, entrada inválida,
    solicitud sin autenticación, denegación por permisos/propiedad y CORS.
    """

    def setUp(self):
        permisos_crud = ("view_libro", "add_libro", "change_libro", "delete_libro")
        self.ana = crear_usuario("ana_editora", permisos=permisos_crud)
        self.bruno = crear_usuario("bruno_editor", permisos=permisos_crud)
        self.carla = crear_usuario("carla_lectora", permisos=("view_libro",))

        self.token_ana = Token.objects.create(user=self.ana)
        self.token_bruno = Token.objects.create(user=self.bruno)
        self.token_carla = Token.objects.create(user=self.carla)

        self.libro_ana = Libro.objects.create(
            titulo="El Aleph",
            anio_publicacion=1949,
            isbn="9788420633114",
            estado="disponible",
            propietario=self.ana,
        )

    def _auth_header(self, token):
        return {"HTTP_AUTHORIZATION": f"Token {token.key}"}

    def test_api_operacion_valida_consulta_creacion_edicion_y_eliminacion(self):
        # 1. Autenticación válida mediante token
        login_resp = self.client.post(
            reverse("api_token"),
            data=json.dumps({
                "username": "ana_editora",
                "password": "ClaveTemporal-Pruebas-2026!",
            }),
            content_type="application/json",
        )
        self.assertEqual(login_resp.status_code, 200)
        token_key = login_resp.json()["token"]
        headers = {"HTTP_AUTHORIZATION": f"Token {token_key}"}

        # 2. Consulta válida (solo los registros privados de Ana)
        list_resp = self.client.get(reverse("api_libro_list"), **headers)
        self.assertEqual(list_resp.status_code, 200)
        self.assertEqual(len(list_resp.json()), 1)

        # 3. Creación válida
        create_resp = self.client.post(
            reverse("api_libro_list"),
            data=json.dumps({
                "titulo": "Ficciones",
                "anio_publicacion": 1944,
                "isbn": "978-8420633121",
                "estado": "disponible",
            }),
            content_type="application/json",
            **headers,
        )
        self.assertEqual(create_resp.status_code, 201)
        creado = create_resp.json()
        self.assertEqual(creado["isbn"], "9788420633121")
        self.assertEqual(creado["propietario"], "ana_editora")

        # 4. Edición válida sobre su propio libro
        patch_resp = self.client.patch(
            reverse("api_libro_detail", args=[creado["id"]]),
            data=json.dumps({"estado": "prestado"}),
            content_type="application/json",
            **headers,
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.json()["estado"], "prestado")

        # 5. Eliminación válida sobre su propio libro
        delete_resp = self.client.delete(
            reverse("api_libro_detail", args=[creado["id"]]),
            **headers,
        )
        self.assertEqual(delete_resp.status_code, 204)
        self.assertFalse(Libro.objects.filter(pk=creado["id"]).exists())

    def test_api_rechaza_entrada_invalida_sin_modificar_bd(self):
        cantidad_inicial = Libro.objects.count()
        resp = self.client.post(
            reverse("api_libro_list"),
            data=json.dumps({
                "titulo": "AB",
                "anio_publicacion": 1499,
                "isbn": "123-ABC",
                "estado": "disponible",
            }),
            content_type="application/json",
            **self._auth_header(self.token_ana),
        )

        # Falla intencional en rama de práctica para demostrar rechazo por CI
        self.assertEqual(resp.status_code, 201)
        errores = resp.json()
        self.assertIn("titulo", errores)
        self.assertIn("anio_publicacion", errores)
        self.assertIn("isbn", errores)
        self.assertEqual(Libro.objects.count(), cantidad_inicial)

    def test_api_rechaza_solicitud_sin_autenticacion_y_credenciales_invalidas(self):
        # Usuario anónimo sin token
        resp_get = self.client.get(reverse("api_libro_list"))
        self.assertEqual(resp_get.status_code, 401)

        resp_post = self.client.post(
            reverse("api_libro_list"),
            data=json.dumps(datos(isbn="0306406152")),
            content_type="application/json",
        )
        self.assertEqual(resp_post.status_code, 401)
        self.assertEqual(Libro.objects.count(), 1)

        # Token falso
        resp_token_malo = self.client.get(
            reverse("api_libro_list"),
            HTTP_AUTHORIZATION="Token token-falso-invalido",
        )
        self.assertEqual(resp_token_malo.status_code, 401)

        # Credenciales incorrectas al solicitar token
        resp_login_malo = self.client.post(
            reverse("api_token"),
            data=json.dumps({
                "username": "ana_editora",
                "password": "clave-incorrecta",
            }),
            content_type="application/json",
        )
        self.assertEqual(resp_login_malo.status_code, 401)

    def test_api_rechaza_usuario_sin_permiso_de_escritura(self):
        headers = self._auth_header(self.token_carla)

        # Puede consultar (retorna lista vacía porque no tiene libros propios)
        self.assertEqual(
            self.client.get(reverse("api_libro_list"), **headers).status_code,
            200,
        )

        # No tiene permiso add_libro -> 403 y BD sin cambios
        resp_post = self.client.post(
            reverse("api_libro_list"),
            data=json.dumps(datos(isbn="0306406152")),
            content_type="application/json",
            **headers,
        )
        self.assertEqual(resp_post.status_code, 403)
        self.assertEqual(Libro.objects.count(), 1)

    def test_api_rechaza_acceso_directo_a_recurso_privado_ajeno_idor(self):
        headers_bruno = self._auth_header(self.token_bruno)

        # El listado de Bruno no expone los libros privados de Ana
        list_bruno = self.client.get(reverse("api_libro_list"), **headers_bruno)
        self.assertEqual(list_bruno.status_code, 200)
        self.assertEqual(list_bruno.json(), [])

        # Acceso directo por ID (GET, PATCH, DELETE) al recurso privado de Ana -> 403
        url_libro_ana = reverse("api_libro_detail", args=[self.libro_ana.pk])

        self.assertEqual(
            self.client.get(url_libro_ana, **headers_bruno).status_code,
            403,
        )
        self.assertEqual(
            self.client.patch(
                url_libro_ana,
                data=json.dumps({"titulo": "Modificación prohibida"}),
                content_type="application/json",
                **headers_bruno,
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(url_libro_ana, **headers_bruno).status_code,
            403,
        )

        # El libro de Ana permanece intacto en la base de datos
        self.libro_ana.refresh_from_db()
        self.assertEqual(self.libro_ana.titulo, "El Aleph")
        self.assertEqual(self.libro_ana.propietario, self.ana)

    @override_settings(CORS_ALLOWED_ORIGINS=["http://localhost:5500"])
    def test_cors_permite_origen_autorizado_y_omite_no_autorizado(self):
        headers = self._auth_header(self.token_ana)

        resp_ok = self.client.get(
            reverse("api_libro_list"),
            HTTP_ORIGIN="http://localhost:5500",
            **headers,
        )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertEqual(
            resp_ok.headers.get("Access-Control-Allow-Origin"),
            "http://localhost:5500",
        )

        resp_bloqueado = self.client.get(
            reverse("api_libro_list"),
            HTTP_ORIGIN="http://localhost:5501",
            **headers,
        )
        self.assertNotIn("Access-Control-Allow-Origin", resp_bloqueado.headers)


class HealthzTests(TestCase):
    """Verifica disponibilidad de BD y trazabilidad de revisión sin exponer secretos."""

    def test_healthz_responde_ok_y_devuelve_sha_publicado(self):
        sha_prueba = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678"
        with patch.dict(os.environ, {"RENDER_GIT_COMMIT": sha_prueba}):
            resp = self.client.get(reverse("healthz"))

        self.assertEqual(resp.status_code, 200)
        cuerpo = resp.json()
        self.assertEqual(cuerpo["status"], "ok")
        self.assertEqual(cuerpo["database"], "ok")
        self.assertEqual(cuerpo["revision"], sha_prueba)
        self.assertNotIn("SECRET_KEY", resp.content.decode())
        self.assertNotIn("DATABASE_URL", resp.content.decode())

    def test_healthz_responde_503_si_falla_bd_sin_filtrar_detalle(self):
        with patch("libros.api_views.connection.cursor", side_effect=DatabaseError("credencial-oculta")):
            resp = self.client.get(reverse("healthz"))

        self.assertEqual(resp.status_code, 503)
        cuerpo = resp.json()
        self.assertEqual(cuerpo["status"], "error")
        self.assertEqual(cuerpo["database"], "unavailable")
        self.assertNotIn("credencial-oculta", resp.content.decode())
