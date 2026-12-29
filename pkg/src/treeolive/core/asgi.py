# ramani: pkg/src/treeolive/core/asgi.py
"""ASGI entry point for Treeolive projects."""

from os import environ

from django.core.asgi import get_asgi_application

from ..conf import load_project_env, settings_module

load_project_env()
environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module())
application = get_asgi_application()
