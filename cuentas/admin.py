from django import forms
from django.contrib import admin
from gestion.validaciones import normalizar_rut
from .models import PerfilUsuario


class PerfilUsuarioAdminForm(forms.ModelForm):
    class Meta:
        model = PerfilUsuario
        fields = "__all__"

    def clean_rut(self):
        rut = self.cleaned_data.get("rut")
        if not rut:
            return None
        return normalizar_rut(rut)


@admin.register(PerfilUsuario)
class PerfilUsuarioAdmin(admin.ModelAdmin):
    form = PerfilUsuarioAdminForm
    list_display = ("usuario", "rut", "telefono", "rol")
    list_filter = ("rol",)
    search_fields = (
        "rut",
        "usuario__username",
        "usuario__email",
        "usuario__first_name",
        "usuario__last_name",
    )