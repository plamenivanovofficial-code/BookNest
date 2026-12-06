from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

from apps.core.views import AboutView, HomeView

admin.site.site_header = "BookNest · администрация"
admin.site.site_title = "BookNest"

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("about/", AboutView.as_view(), name="about"),
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("catalog/", include("apps.catalog.urls")),
    path("lending/", include("apps.lending.urls")),
    path("community/", include("apps.community.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("api/", include("apps.api.urls")),
    path("api-auth/", include("rest_framework.urls")),
]

if settings.DEBUG or settings.SERVE_MEDIA:
    # Without a cloud storage, uploaded files are served by Django itself.
    urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT})]
