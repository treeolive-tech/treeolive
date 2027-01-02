# ramani: pkg/src/treeolive/core/urls.py
from importlib import import_module
from importlib.util import find_spec

from django.apps import apps
from django.conf import settings
from django.http import HttpRequest, HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import include, path
from django.urls.resolvers import URLPattern, URLResolver

from ..conf import Settings, project_app_configs
from .utils.string import normalize_url_path


def _url_prefix(setting_name: str, default: str = "") -> str:
    """Return the `setting_name` URL prefix (or `default`) with a trailing slash, or `""` if empty.

    Examples::

        _url_prefix("ADMIN_URL", "admin")  # "admin/"
        _url_prefix("HOME_URL")  # ""
    """
    url = normalize_url_path(str(getattr(settings, setting_name, None) or default))
    return "" if url == "/" else url


def _redirect_home(request: HttpRequest) -> HttpResponseRedirect:
    """Redirect the home URL to `HOME_REDIRECT_URL`, a path, full URL or URL name.

    Examples::

        _redirect_home(request)  # HOME_REDIRECT_URL = "admin:index" -> 302 to "/admin/"
    """
    return redirect(settings.HOME_REDIRECT_URL)


def _app_urls() -> list[URLPattern | URLResolver]:
    """Include `<app>.urls` for every installed `app.*` config that defines `urlpatterns`.

    The app named by `settings.HOME_APP` is mounted at `HOME_URL` and placed last.

    Examples::

        _app_urls()  # [path("blog/", include("app.blog.urls")), path("", include("app.home.urls"))]
    """
    patterns: list[URLPattern | URLResolver] = []
    home: list[URLPattern | URLResolver] = []
    home_app: str = getattr(settings, "HOME_APP", None) or "app.home"

    for config in project_app_configs():
        module = f"{config.name}.urls"
        if not (find_spec(module) and hasattr(import_module(module), "urlpatterns")):
            continue
        if config.name == home_app:
            home.append(path(_url_prefix("HOME_URL"), include(module)))
        else:
            patterns.append(path(f"{config.label}/", include(module)))
    return [*patterns, *home]  # home may be a catch-all (""), so it goes last


# ----------------------------------------------------------

urlpatterns: list[URLPattern | URLResolver] = []

# ----------------------------------------------------------

if settings.DEBUG:
    from django.conf.urls.static import static

    if Settings.debug_app_enabled(
        "django_browser_reload", debug=settings.DEBUG
    ) and apps.is_installed("django_browser_reload"):
        urlpatterns.append(
            path(
                _url_prefix("RELOAD_URL", "__reload__"),
                include("django_browser_reload.urls"),
            )
        )
    urlpatterns.extend(static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT))

# ----------------------------------------------------------

if apps.is_installed("django.contrib.admin"):
    from django.contrib import admin

    urlpatterns.append(path(_url_prefix("ADMIN_URL", "admin"), admin.site.urls))

# ----------------------------------------------------------

if getattr(settings, "HOME_REDIRECT_URL", None):
    # Before the app URLs, so it wins over the home app's own "" route
    urlpatterns.append(path(_url_prefix("HOME_URL"), _redirect_home, name="home"))
urlpatterns.extend(_app_urls())
