# ramani: pkg/src/treeolive/core/wsgi.py
"""WSGI entry point for Treeolive projects."""

from os import environ

from django.core.wsgi import get_wsgi_application

from ..conf import load_project_env, settings_module

load_project_env()
environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module())
application = get_wsgi_application()
