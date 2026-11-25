from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("feed/", include("feed.urls")),
    path("social/", include("social.urls")),
    path("messages/", include("messaging.urls")),
    path("stories/", include("stories.urls")),
    path("notifications/", include("notifications.urls")),
    path("communities/", include("communities.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("api/", include("api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.BASE_DIR / "static")
