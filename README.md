# Ayllu Basket

Sistema web para gestionar jugadores, inscripciones, pagos y actividades deportivas del club. Desarrollado con Django 5.2.

## Requisitos

- Python 3.12
- Pipenv

## Instalación local

Desde PowerShell, en la carpeta del proyecto:

```powershell
pipenv sync
Copy-Item .env.example .env
pipenv run python manage.py migrate
pipenv run python manage.py createsuperuser
pipenv run python manage.py runserver
```

Configura `SECRET_KEY` en `.env` antes de iniciar. El proyecto usa SQLite local y, durante el desarrollo, los correos aparecen en la terminal de `runserver`.

## Módulos

- `cuentas`: acceso, perfiles y notificaciones.
- `gestion`: jugadores, categorías e inscripciones.
- `deportiva`: ligas, temporadas, entrenamientos y asistencia.
- `pagos`: mensualidades, historial y Webpay Plus.

## Accesos

- Sitio público: http://127.0.0.1:8000/
- Solicitud de inscripción: http://127.0.0.1:8000/inscripcion/solicitar/
- Administración Django: http://127.0.0.1:8000/admin/

Los roles del club se administran desde **Cuentas > Perfiles de usuario** en Django Admin.