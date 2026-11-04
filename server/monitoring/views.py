from django.urls import reverse_lazy
from django.views import generic

from monitoring.forms import SensorForm, ZoneForm
from monitoring.models import Zone


class ZoneList(generic.ListView):
    queryset = Zone.objects.prefetch_related("sensors")
    context_object_name = "zones"
    template_name = "zone_list.html"


class ZoneCreate(generic.CreateView):
    form_class = ZoneForm
    template_name = "create_zone.html"
    success_url = reverse_lazy("zone_list")


class SensorCreate(generic.CreateView):
    form_class = SensorForm
    template_name = "create_sensor.html"
    success_url = reverse_lazy("zone_list")
