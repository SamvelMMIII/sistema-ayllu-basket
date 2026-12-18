from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from cuentas.models import PerfilUsuario

from .models import (
    Apoderado,
    Categoria,
    HistoriaClub,
    HitoClub,
    Jugador,
    Mensualidad,
    RAMA_PERSONA_CHOICES,
    SolicitudInscripcion,
)
from .validaciones import calcular_edad, normalizar_rut


def _validar_datos_salud(form, datos):
    if datos.get("tiene_condicion_salud", False):
        if not datos.get("detalle_salud", "").strip():
            form.add_error("detalle_salud", "Describe la condición o cuidado que debemos considerar.")
        if not datos.get("contacto_emergencia_nombre", "").strip():
            form.add_error("contacto_emergencia_nombre", "Indica a quién contactar ante una emergencia.")
        if not datos.get("contacto_emergencia_telefono", "").strip():
            form.add_error("contacto_emergencia_telefono", "Ingresa un teléfono de emergencia.")
        if not datos.get("autoriza_uso_datos_salud", False):
            form.add_error("autoriza_uso_datos_salud", "Debes autorizar el uso de esta información para el cuidado del jugador.")
    else:
        datos["detalle_salud"] = ""
        datos["autoriza_uso_datos_salud"] = False
    return datos


class CategoriaForm(forms.ModelForm):
    entrenadores = forms.ModelMultipleChoiceField(
        queryset=PerfilUsuario.objects.filter(rol=PerfilUsuario.Rol.ENTRENADOR)
        .select_related("usuario")
        .order_by("usuario__last_name", "usuario__first_name"),
        required=False,
        label="Entrenadores a cargo",
        widget=forms.SelectMultiple(attrs={"class": "field", "size": 4}),
    )

    class Meta:
        model = Categoria
        fields = ["nombre_categoria", "rama", "edad_minima", "edad_maxima", "precio_mensualidad", "entrenadores"]
        widgets = {
            "nombre_categoria": forms.TextInput(attrs={"class": "field"}),
            "rama": forms.Select(attrs={"class": "field"}),
            "edad_minima": forms.NumberInput(attrs={"class": "field", "min": 1}),
            "edad_maxima": forms.NumberInput(attrs={"class": "field", "min": 1}),
            "precio_mensualidad": forms.NumberInput(attrs={"class": "field", "min": 1, "step": 1}),
        }
        labels = {
            "nombre_categoria": "Nombre de la categoría",
            "rama": "Rama",
            "edad_minima": "Edad mínima",
            "edad_maxima": "Edad máxima (opcional para TC)",
            "precio_mensualidad": "Mensualidad (CLP)",
        }

    def clean(self):
        datos = super().clean()
        precio = datos.get("precio_mensualidad")
        if precio is not None and precio <= 0:
            self.add_error(
                "precio_mensualidad",
                "El monto mensual debe ser mayor que $0.",
            )

        nombre = datos.get("nombre_categoria", "").strip()
        rama = datos.get("rama")
        edad_minima = datos.get("edad_minima")
        edad_maxima = datos.get("edad_maxima")

        if not nombre or not rama or edad_minima is None:
            return datos

        if edad_minima < 1:
            self.add_error(
                "edad_minima",
                "La edad mínima debe ser al menos 1.",
            )

        if edad_maxima is not None and edad_maxima < edad_minima:
            self.add_error(
                "edad_maxima",
                "La edad máxima debe ser igual o mayor que la mínima.",
            )

        categorias = Categoria.objects.all()
        if self.instance.pk:
            categorias = categorias.exclude(pk=self.instance.pk)

        if categorias.filter(nombre_categoria__iexact=nombre).exists():
            self.add_error(
                "nombre_categoria",
                "Ya existe una categoría con ese nombre.",
            )

        nombre_tc = nombre.casefold()
        es_damas_tc = nombre_tc == "damas tc"
        es_varones_tc = nombre_tc == "varones tc"
        es_tc = es_damas_tc or es_varones_tc

        if edad_maxima is None:
            if es_damas_tc:
                rama_tc = "damas"
            elif es_varones_tc:
                rama_tc = "varones"
            else:
                rama_tc = None
            if not es_tc or rama != rama_tc or edad_minima != 18:
                self.add_error(
                    "edad_maxima",
                    (
                        "Solo Damas TC o Varones TC puede quedar sin edad máxima; "
                        "su edad mínima debe ser 18."
                    ),
                )
        elif es_tc:
            self.add_error(
                "edad_maxima",
                "Las categorías TC no tienen una edad máxima.",
            )

        if (
            self.instance.pk
            and (
                self.instance.jugador_set.exists()
                or self.instance.partidos.exists()
            )
            and (
                rama != self.instance.rama
                or edad_minima != self.instance.edad_minima
                or edad_maxima != self.instance.edad_maxima
            )
        ):
            self.add_error(
                "edad_minima",
                (
                    "No cambies la rama o las edades mientras haya jugadores "
                    "o partidos asociados."
                ),
            )

        rangos_validos = (
            edad_maxima is not None
            and edad_maxima >= edad_minima
        )
        if rangos_validos:
            for categoria in categorias:
                ramas_se_superponen = (
                    rama == "mixta"
                    or categoria.rama == "mixta"
                    or rama == categoria.rama
                )
                if not ramas_se_superponen:
                    continue

                categoria_tc = (
                    categoria.nombre_categoria.casefold()
                    in ("damas tc", "varones tc")
                    and categoria.edad_minima == 18
                    and categoria.edad_maxima is None
                )
                if es_tc and edad_maxima is None:
                    continue
                if categoria_tc:
                    continue

                if categoria.edad_maxima is None:
                    rangos_se_superponen = categoria.edad_minima <= edad_maxima
                else:
                    rangos_se_superponen = (
                        edad_minima <= categoria.edad_maxima
                        and categoria.edad_minima <= edad_maxima
                    )

                if rangos_se_superponen:
                    self.add_error(
                        "edad_minima",
                        (
                            f"El rango se cruza con la categoría "
                            f"{categoria.nombre_categoria}."
                        ),
                    )
                    break
        return datos


class AsignarEntrenadorForm(forms.Form):
    entrenador = forms.ModelChoiceField(
        queryset=PerfilUsuario.objects.filter(
            rol=PerfilUsuario.Rol.ENTRENADOR,
            usuario__is_active=True,
        )
        .select_related("usuario")
        .order_by("usuario__last_name", "usuario__first_name"),
        label="Entrenador",
        widget=forms.Select(attrs={"class": "field"}),
    )
    todas_las_categorias = forms.BooleanField(
        required=False,
        label="Seleccionar todas las categorías",
    )
    categorias = forms.ModelMultipleChoiceField(
        queryset=Categoria.objects.order_by("edad_minima", "nombre_categoria"),
        required=False,
        label="Categorías",
        widget=forms.CheckboxSelectMultiple(
            attrs={"class": "category-checkbox-list"}
        ),
    )

    def clean(self):
        datos = super().clean()
        if not datos.get("todas_las_categorias") and not datos.get("categorias"):
            raise ValidationError(
                "Selecciona una o más categorías, o marca la opción para asignarlas todas."
            )
        return datos


class ApoderadoForm(forms.ModelForm):
    def clean_rut_apoderado(self):
        return normalizar_rut(self.cleaned_data["rut_apoderado"])

    class Meta:
        model = Apoderado
        fields = ["nombre_completo", "rut_apoderado", "telefono", "correo"]
        widgets = {
            "nombre_completo": forms.TextInput(
                attrs={"class": "field", "placeholder": "Nombre y apellido"}
            ),
            "rut_apoderado": forms.TextInput(
                attrs={"class": "field", "placeholder": "RUT con dígito verificador"}
            ),
            "telefono": forms.TextInput(
                attrs={"class": "field", "placeholder": "+56 9 1234 5678"}
            ),
            "correo": forms.EmailInput(
                attrs={"class": "field", "placeholder": "correo@ejemplo.cl"}
            ),
        }
        labels = {
            "nombre_completo": "Nombre completo",
            "rut_apoderado": "RUT",
            "telefono": "Teléfono",
            "correo": "Correo electrónico",
        }


class JugadorForm(forms.ModelForm):
    tiene_condicion_salud = forms.BooleanField(
        required=False,
        label="¿Hay una condición de salud o cuidado especial?",
    )
    detalle_salud = forms.CharField(
        required=False,
        label="Condición e indicaciones para el equipo",
        widget=forms.Textarea(attrs={"class": "field", "rows": 3}),
    )
    contacto_emergencia_nombre = forms.CharField(
        required=False,
        label="Nombre del contacto de emergencia",
        max_length=120,
        widget=forms.TextInput(attrs={"class": "field"}),
    )
    contacto_emergencia_telefono = forms.CharField(
        required=False,
        label="Teléfono de emergencia",
        max_length=20,
        widget=forms.TextInput(attrs={"class": "field", "type": "tel"}),
    )
    autoriza_uso_datos_salud = forms.BooleanField(
        required=False,
        label="Autorizo el uso de estos datos solo para cuidar la salud y seguridad del jugador.",
    )

    def clean_rut_jugador(self):
        return normalizar_rut(self.cleaned_data["rut_jugador"])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["apoderado"].empty_label = "Sin apoderado (jugador adulto)"

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha > timezone.localdate():
            raise ValidationError("La fecha de nacimiento no puede ser futura.")
        return fecha

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha_nacimiento")
        apoderado = datos.get("apoderado")
        if fecha and calcular_edad(fecha) < 18:
            if not apoderado:
                self.add_error(
                    "apoderado",
                    "Selecciona un apoderado para registrar a un jugador menor de edad.",
                )
            else:
                datos["correo_contacto"] = apoderado.correo
        elif fecha and not datos.get("correo_contacto"):
            self.add_error(
                "correo_contacto",
                "Ingresa un correo para enviar el enlace de activación.",
            )

        return _validar_datos_salud(self, datos)

    class Meta:
        model = Jugador
        fields = [
            "nombre_completo",
            "rut_jugador",
            "rama",
            "fecha_nacimiento",
            "telefono",
            "correo_contacto",
            "apoderado",
            "tiene_condicion_salud",
            "detalle_salud",
            "contacto_emergencia_nombre",
            "contacto_emergencia_telefono",
            "autoriza_uso_datos_salud",
        ]
        widgets = {
            "nombre_completo": forms.TextInput(
                attrs={"class": "field", "placeholder": "Nombre y apellido"}
            ),
            "rut_jugador": forms.TextInput(
                attrs={"class": "field", "placeholder": "RUT con dígito verificador"}
            ),
            "fecha_nacimiento": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"class": "field", "type": "date"},
            ),
            "telefono": forms.TextInput(
                attrs={
                    "class": "field",
                    "type": "tel",
                    "autocomplete": "tel",
                    "placeholder": "+56 9 1234 5678",
                }
            ),
            "correo_contacto": forms.EmailInput(
                attrs={"class": "field", "autocomplete": "email"}
            ),
            "apoderado": forms.Select(attrs={"class": "field"}),
        }
        labels = {
            "nombre_completo": "Nombre del jugador",
            "rut_jugador": "RUT del jugador",
            "rama": "Rama",
            "fecha_nacimiento": "Fecha de nacimiento",
            "telefono": "Teléfono del jugador",
            "correo_contacto": "Correo de contacto",
            "apoderado": "Apoderado responsable",
        }


class ActualizarJugadorForm(forms.ModelForm):
    tiene_condicion_salud = forms.BooleanField(
        required=False,
        label="¿Hay una condición de salud o cuidado especial?",
    )
    detalle_salud = forms.CharField(
        required=False,
        label="Condición e indicaciones para el equipo",
        widget=forms.Textarea(attrs={"class": "field", "rows": 3}),
    )
    contacto_emergencia_nombre = forms.CharField(
        required=False,
        label="Nombre del contacto de emergencia",
        max_length=120,
        widget=forms.TextInput(attrs={"class": "field"}),
    )
    contacto_emergencia_telefono = forms.CharField(
        required=False,
        label="Teléfono de emergencia",
        max_length=20,
        widget=forms.TextInput(attrs={"class": "field", "type": "tel"}),
    )
    autoriza_uso_datos_salud = forms.BooleanField(
        required=False,
        label="Autorizo el uso de estos datos solo para cuidar la salud y seguridad del jugador.",
    )

    def clean_rut_jugador(self):
        return normalizar_rut(self.cleaned_data["rut_jugador"])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["apoderado"].empty_label = "Sin apoderado (jugador adulto)"
        if self.instance.pk and self.instance.apoderado_id:
            self.initial["correo_contacto"] = self.instance.apoderado.correo
        elif self.instance.pk and not self.initial.get("correo_contacto"):
            perfil = getattr(self.instance, "perfil_usuario", None)
            if perfil:
                self.initial["correo_contacto"] = perfil.usuario.email

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha > timezone.localdate():
            raise ValidationError("La fecha de nacimiento no puede ser futura.")
        return fecha

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha_nacimiento")
        rama = datos.get("rama")
        categoria = datos.get("categoria")
        apoderado = datos.get("apoderado")

        if (
            apoderado
            and self.instance.apoderado_id != apoderado.pk
        ):
            datos["correo_contacto"] = apoderado.correo

        if fecha and calcular_edad(fecha) < 18 and not datos.get("apoderado"):
            self.add_error(
                "apoderado",
                "Selecciona un apoderado para mantener el registro de un menor.",
            )

        if fecha and rama and categoria:
            edad_temporada = timezone.localdate().year - fecha.year
            rama_valida = categoria.rama in (rama, "mixta")
            edad_valida = (
                edad_temporada >= categoria.edad_minima
                and (
                    categoria.edad_maxima is None
                    or edad_temporada <= categoria.edad_maxima
                )
            )
            if not rama_valida or not edad_valida:
                self.add_error(
                    "categoria",
                    (
                        "La categoría no corresponde a la rama y edad del "
                        "jugador para esta temporada."
                    ),
                )

        return _validar_datos_salud(self, datos)

    class Meta:
        model = Jugador
        fields = [
            "nombre_completo",
            "rut_jugador",
            "rama",
            "fecha_nacimiento",
            "telefono",
            "correo_contacto",
            "categoria",
            "apoderado",
            "tiene_condicion_salud",
            "detalle_salud",
            "contacto_emergencia_nombre",
            "contacto_emergencia_telefono",
            "autoriza_uso_datos_salud",
        ]
        widgets = {
            "nombre_completo": forms.TextInput(
                attrs={"class": "field", "autocomplete": "name"}
            ),
            "rut_jugador": forms.TextInput(
                attrs={"class": "field", "placeholder": "RUT con dígito verificador"}
            ),
            "fecha_nacimiento": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"class": "field", "type": "date"},
            ),
            "telefono": forms.TextInput(
                attrs={
                    "class": "field",
                    "type": "tel",
                    "autocomplete": "tel",
                    "placeholder": "+56 9 1234 5678",
                }
            ),
            "correo_contacto": forms.EmailInput(
                attrs={"class": "field", "autocomplete": "email"}
            ),
            "categoria": forms.Select(attrs={"class": "field"}),
            "apoderado": forms.Select(attrs={"class": "field"}),
        }
        labels = {
            "nombre_completo": "Nombre completo",
            "rut_jugador": "RUT del jugador",
            "rama": "Rama",
            "fecha_nacimiento": "Fecha de nacimiento",
            "telefono": "Teléfono del jugador",
            "correo_contacto": "Correo de contacto",
            "categoria": "Categoría",
            "apoderado": "Apoderado responsable",
        }


class SolicitudInscripcionForm(forms.ModelForm):
    tiene_condicion_salud = forms.BooleanField(
        required=False,
        label="¿Hay una condición de salud o cuidado especial?",
    )
    detalle_salud = forms.CharField(
        required=False,
        label="Condición e indicaciones para el equipo",
        widget=forms.Textarea(attrs={"class": "field", "rows": 3}),
    )
    contacto_emergencia_nombre = forms.CharField(
        required=False,
        label="Nombre del contacto de emergencia",
        max_length=120,
        widget=forms.TextInput(attrs={"class": "field"}),
    )
    contacto_emergencia_telefono = forms.CharField(
        required=False,
        label="Teléfono de emergencia",
        max_length=20,
        widget=forms.TextInput(attrs={"class": "field", "type": "tel"}),
    )
    autoriza_uso_datos_salud = forms.BooleanField(
        required=False,
        label="Autorizo el uso de estos datos solo para cuidar la salud y seguridad del jugador.",
    )

    rama = forms.ChoiceField(
        choices=RAMA_PERSONA_CHOICES,
        label="Rama",
        widget=forms.Select(attrs={"class": "field"}),
    )

    class Meta:
        model = SolicitudInscripcion
        fields = [
            "nombre_jugador",
            "rut_jugador",
            "fecha_nacimiento",
            "rama",
            "telefono_jugador",
            "correo_contacto",
            "nombre_apoderado",
            "rut_apoderado",
            "telefono_apoderado",
            "tiene_condicion_salud",
            "detalle_salud",
            "contacto_emergencia_nombre",
            "contacto_emergencia_telefono",
            "autoriza_uso_datos_salud",
        ]
        widgets = {
            "nombre_jugador": forms.TextInput(
                attrs={
                    "class": "field",
                    "autocomplete": "name",
                }
            ),
            "rut_jugador": forms.TextInput(
                attrs={
                    "class": "field",
                    "placeholder": "RUT con dígito verificador",
                }
            ),
            "fecha_nacimiento": forms.DateInput(
                attrs={
                    "class": "field",
                    "type": "date",
                }
            ),
            "rama": forms.Select(attrs={"class": "field"}),
            "telefono_jugador": forms.TextInput(
                attrs={
                    "class": "field",
                    "type": "tel",
                    "autocomplete": "tel",
                    "placeholder": "+56 9 1234 5678",
                }
            ),
            "correo_contacto": forms.EmailInput(
                attrs={
                    "class": "field",
                    "autocomplete": "email",
                }
            ),
            "nombre_apoderado": forms.TextInput(
                attrs={
                    "class": "field",
                    "autocomplete": "name",
                }
            ),
            "rut_apoderado": forms.TextInput(
                attrs={
                    "class": "field",
                    "placeholder": "RUT con dígito verificador",
                }
            ),
            "telefono_apoderado": forms.TextInput(
                attrs={
                    "class": "field",
                    "autocomplete": "tel",
                }
            ),
            "tiene_condicion_salud": forms.CheckboxInput(),
            "detalle_salud": forms.Textarea(attrs={"class": "field", "rows": 3}),
            "contacto_emergencia_nombre": forms.TextInput(attrs={"class": "field"}),
            "contacto_emergencia_telefono": forms.TextInput(attrs={"class": "field", "type": "tel"}),
            "autoriza_uso_datos_salud": forms.CheckboxInput(),
        }
        labels = {
            "contacto_emergencia_nombre": "Nombre del contacto de emergencia",
            "autoriza_uso_datos_salud": "Autorizo el uso de estos datos solo para cuidar la salud y seguridad del jugador.",
            "nombre_jugador": "Nombre completo del jugador",
            "rut_jugador": "RUT del jugador",
            "fecha_nacimiento": "Fecha de nacimiento",
            "rama": "Rama",
            "telefono_jugador": "Teléfono del jugador (opcional)",
            "correo_contacto": "Correo de contacto (apoderado si es menor)",
            "nombre_apoderado": "Nombre completo del apoderado",
            "rut_apoderado": "RUT del apoderado",
            "telefono_apoderado": "Teléfono del apoderado",
        }

    def clean_rut_jugador(self):
        rut = normalizar_rut(self.cleaned_data["rut_jugador"])
        if Jugador.objects.filter(rut_jugador=rut).exists():
            raise ValidationError("Ya existe un jugador con este RUT.")

        solicitud_pendiente = SolicitudInscripcion.objects.filter(
            rut_jugador=rut,
            estado=SolicitudInscripcion.Estado.PENDIENTE,
        ).exists()
        if solicitud_pendiente:
            raise ValidationError(
                "Ya existe una solicitud pendiente para este RUT."
            )
        return rut

    def clean_rut_apoderado(self):
        rut = self.cleaned_data.get("rut_apoderado", "").strip()
        if not rut:
            return ""
        return normalizar_rut(rut)

    def clean_fecha_nacimiento(self):
        fecha = self.cleaned_data["fecha_nacimiento"]
        if fecha > timezone.localdate():
            raise ValidationError(
                "La fecha de nacimiento no puede ser futura."
            )
        return fecha

    def clean(self):
        datos = super().clean()
        fecha = datos.get("fecha_nacimiento")
        if not fecha:
            return datos

        if calcular_edad(fecha) < 18:
            campos_apoderado = [
                "nombre_apoderado",
                "rut_apoderado",
                "telefono_apoderado",
            ]
            for campo in campos_apoderado:
                if not datos.get(campo):
                    self.add_error(
                        campo,
                        "Este dato es obligatorio para inscribir a un menor.",
                    )

        return _validar_datos_salud(self, datos)


class RechazoSolicitudForm(forms.Form):
    motivo_rechazo = forms.CharField(
        label="Motivo del rechazo",
        max_length=500,
        widget=forms.Textarea(
            attrs={
                "rows": 4,
                "placeholder": "Explica brevemente por qué se rechaza la solicitud.",
            }
        ),
    )


class ProgramarEntrevistaForm(forms.Form):
    fecha_entrevista = forms.DateTimeField(
        label="Fecha y hora de la entrevista",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"class": "field", "type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
    )

    def clean_fecha_entrevista(self):
        fecha = self.cleaned_data["fecha_entrevista"]
        if timezone.is_naive(fecha):
            fecha = timezone.make_aware(fecha, timezone.get_current_timezone())
        if fecha <= timezone.now():
            raise ValidationError("La entrevista debe programarse para una fecha futura.")
        return fecha

class HistoriaClubForm(forms.ModelForm):
    class Meta:
        model = HistoriaClub
        fields = ["titulo", "introduccion"]
        widgets = {
            "titulo": forms.TextInput(attrs={"class": "field"}),
            "introduccion": forms.Textarea(attrs={"class": "field", "rows": 4}),
        }
        labels = {
            "titulo": "Título de la sección",
            "introduccion": "Presentación del club",
        }


class HitoClubForm(forms.ModelForm):
    class Meta:
        model = HitoClub
        fields = ["titulo", "descripcion", "orden", "publicado"]
        widgets = {
            "titulo": forms.TextInput(attrs={"class": "field"}),
            "descripcion": forms.Textarea(attrs={"class": "field", "rows": 5}),
            "orden": forms.NumberInput(attrs={"class": "field", "min": 0}),
            "publicado": forms.CheckboxInput(),
        }
        labels = {
            "titulo": "Título del hito",
            "descripcion": "Descripción",
            "orden": "Orden de aparición",
            "publicado": "Mostrar en la página pública",
        }

class RegistrarPagoForm(forms.Form):
    monto = forms.DecimalField(
        label="Monto del pago (CLP)",
        min_value=1,
        max_digits=10,
        decimal_places=0,
        error_messages={
            "min_value": "El monto debe ser mayor que $0.",
            "max_digits": "El monto supera el máximo permitido.",
            "max_decimal_places": "Ingresa el monto en pesos enteros, sin decimales.",
        },
        widget=forms.NumberInput(
            attrs={"class": "field", "min": "1", "step": "1"}
        ),
    )
    medio_pago = forms.ChoiceField(
        label="Medio de pago",
        choices=Mensualidad.MEDIOS_PAGO,
        widget=forms.Select(attrs={"class": "field"}),
    )