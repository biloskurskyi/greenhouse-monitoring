from django.urls import path

from edge_admin import views

urlpatterns = [
    path("", views.SensorList.as_view(), name="sensor_list"),
    path("sensors/create/", views.SensorCreate.as_view(), name="create_sensor"),
    path("sensors/<int:pk>/edit/", views.SensorUpdate.as_view(), name="edit_sensor"),
    path("sensors/<int:pk>/toggle/", views.SensorToggle.as_view(), name="toggle_sensor"),
    path("readings/", views.ReadingList.as_view(), name="reading_list"),
    path("state/", views.CurrentState.as_view(), name="current_state"),
]
