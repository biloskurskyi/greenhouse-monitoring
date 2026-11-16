from django.conf import settings
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View, generic

from edge_admin import realtime
from edge_admin.forms import SensorForm
from edge_admin.models import Reading, Sensor

READINGS_ON_PAGE = 50


class SensorList(generic.ListView):
    model = Sensor
    context_object_name = "sensors"
    template_name = "sensor_list.html"
    extra_context = {"zone_code": settings.ZONE_CODE}


class SensorCreate(generic.CreateView):
    form_class = SensorForm
    template_name = "sensor_form.html"
    success_url = reverse_lazy("sensor_list")


class SensorUpdate(generic.UpdateView):
    model = Sensor
    form_class = SensorForm
    template_name = "sensor_form.html"
    success_url = reverse_lazy("sensor_list")


class SensorToggle(View):
    def post(self, request, pk):
        sensor = get_object_or_404(Sensor, pk=pk)
        sensor.enabled = not sensor.enabled
        sensor.save(update_fields=["enabled"])
        return redirect("sensor_list")


class ReadingList(generic.ListView):
    queryset = Reading.objects.select_related("sensor")[:READINGS_ON_PAGE]
    context_object_name = "readings"
    template_name = "reading_list.html"
    extra_context = {"total": Reading.objects.count, "pending": Reading.objects.filter(published=False).count}


class CurrentState(generic.TemplateView):
    template_name = "current_state.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["zone_code"] = settings.ZONE_CODE
        context["states"] = realtime.describe_node(Sensor.objects.filter(enabled=True))
        context["window_minutes"] = realtime.WINDOW_MINUTES
        return context
