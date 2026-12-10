# Ayllu Basket

Sistema web para la gestión del club, desarrollado con Django 5.2.

## Requisitos

- Python 3.12
- Pipenv

## Puesta en marcha

En PowerShell, desde la carpeta del proyecto:

~~~powershell
pipenv sync
Copy-Item .env.example .env
pipenv run python manage.py migrate
pipenv run python manage.py createsuperuser
pipenv run python manage.py runserver
~~~

Antes de iniciar, revisa .env y configura SECRET_KEY. El proyecto usa SQLite para el entorno local. Durante el desarrollo, los correos se muestran en la terminal del servidor.

## Accesos

- Inicio público: http://127.0.0.1:8000/
- Solicitud de inscripción: http://127.0.0.1:8000/inscripcion/solicitar/
- Administración de Django: http://127.0.0.1:8000/admin/

Las solicitudes de inscripción quedan pendientes hasta que el personal autorizado las revise. Los roles del club se administran desde Cuentas > Perfiles de usuario en Django Admin.

La base local y el archivo .env están excluidos de Git.