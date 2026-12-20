from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap

from brunch.sitemaps import sitemaps
from django.urls import include, path

urlpatterns = [
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps()}, name="sitemap"),
    path("admin/", admin.site.urls),
    path("", include("brunch.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler403 = "brunch.permisiuni.eroare_403"
