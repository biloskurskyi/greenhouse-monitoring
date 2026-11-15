from django.urls import path

from monitoring import views

urlpatterns = [
    path("", views.ZoneList.as_view(), name="zone_list"),
    path("zones/create/", views.ZoneCreate.as_view(), name="create_zone"),
    path("sensors/create/", views.SensorCreate.as_view(), name="create_sensor"),
    path("summaries/", views.SummaryList.as_view(), name="summary_list"),
    path("summaries/cleanup/", views.SummaryCleanup.as_view(), name="summary_cleanup"),
    path("analytics/", views.AnalyticsView.as_view(), name="analytics"),
    path("analytics/<slug:code>/chart.png", views.SensorChart.as_view(), name="sensor_chart"),
    path("status/", views.SensorStatus.as_view(), name="sensor_status"),
]
