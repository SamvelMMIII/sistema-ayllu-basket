from django import forms
from django.contrib import admin
from gestion.validaciones import calcular_edad, normalizar_rut
from .models import PerfilUsuario


class PerfilUsuarioAdminForm(forms.ModelForm):
    class Meta:
        model = PerfilUsuario
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["jugador"].label = "Ficha del jugador"
        self.fields["jugador"].help_text = (
            "Usa esta relación para una cuenta de jugador adulto."
        )
        self.fields["apoderado"].label = "Ficha del apoderado"
        self.fields["apoderado"].help_text = (
            "Usa esta relación para una cuenta de apoderado."
        )

    def clean_rut(self):
        rut = self.cleaned_data.get("rut")
        if not rut:
            return None
        return normalizar_rut(rut)

    def clean(self):
        datos = super().clean()
        rol = datos.get("rol")
        jugador = datos.get("jugador")
        apoderado = datos.get("apoderado")

        if rol == PerfilUsuario.Rol.JUGADOR:
            if not jugador:
                self.add_error("jugador", "Selecciona la ficha del jugador adulto.")
            elif calcular_edad(jugador.fecha_nacimiento) < 18:
                self.add_error(
                    "jugador",
                    "El rol Jugador solo se asigna a personas mayores de edad.",
                )
            else:
                datos["rut"] = jugador.rut_jugador

            if apoderado:
                self.add_error(
                    "apoderado",
                    "Una cuenta solo puede vincularse a una ficha.",
                )

        elif rol == PerfilUsuario.Rol.APODERADO:
            if not apoderado:
                perfil_nuevo_o_cambio = (
                    not self.instance.pk or self.instance.rol != rol
                )
                if perfil_nuevo_o_cambio:
                    self.add_error("apoderado", "Selecciona la ficha del apoderado.")
            else:
                datos["rut"] = apoderado.rut_apoderado

            if jugador:
                self.add_error(
                    "jugador",
                    "Una cuenta solo puede vincularse a una ficha.",
                )

        elif jugador or apoderado:
            self.add_error(
                "jugador",
                "Las cuentas del club no se vinculan a fichas de jugadores o apoderados.",
            )
            self.add_error(
                "apoderado",
                "Las cuentas del club no se vinculan a fichas personales.",
            )

        return datos


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    form = PerfilUsuarioAdminForm
    list_display = ("usuario", "rut", "telefono", "rol", "jugador", "apoderado")
    list_filter = ("rol",)
    search_fields = (
        "rut",
        "usuario__username",
        "usuario__email",
        "usuario__first_name",
        "usuario__last_name",
        "jugador__nombre_completo",
        "apoderado__nombre_completo",
    )

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser