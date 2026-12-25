from django.urls import path

from . import apply

urlpatterns = [
    path("api/platform/apply/", apply.apply),
    path("api/platform/status/", apply.status),
    path("api/platform/reply/", apply.reply),
]
