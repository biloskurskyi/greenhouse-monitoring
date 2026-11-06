from django.urls import path

from monitoring import views

urlpatterns = [
    path("", views.ZoneList.as_view(), name="zone_list"),
    path("zones/create/", views.ZoneCreate.as_view(), name="create_zone"),
    path("sensors/create/", views.SensorCreate.as_view(), name="create_sensor"),
    path("summaries/", views.SummaryList.as_view(), name="summary_list"),
    path("summaries/cleanup/", views.SummaryCleanup.as_view(), name="summary_cleanup"),
]
