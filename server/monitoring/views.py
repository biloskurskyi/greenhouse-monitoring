from datetime import timedelta

from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.views import View, generic

from monitoring import analytics, mongo
from monitoring.forms import SensorForm, SummaryCleanupForm, SummaryFilterForm, ZoneForm
from monitoring.models import Sensor, Zone

ONLINE_SECONDS = 30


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


class SummaryList(generic.TemplateView):
    template_name = "summary_list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = SummaryFilterForm(self.request.GET or None)
        context["form"] = form
        context["cleanup_form"] = SummaryCleanupForm(initial={"keep_days": 30})
        context["total"] = mongo.count_summaries()
        context["latest"] = [
            (sensor, mongo.get_latest_summary(sensor.code)) for sensor in Sensor.objects.select_related("zone")
        ]
        if form.is_valid():
            data = form.cleaned_data
            context["summaries"] = mongo.find_summaries(data["sensor"].code, data["start"], data["end"])
        return context


class SummaryCleanup(generic.FormView):
    form_class = SummaryCleanupForm
    template_name = "summary_cleanup.html"
    success_url = reverse_lazy("summary_list")

    def form_valid(self, form):
        mongo.delete_summaries_before(timezone.now() - timedelta(days=form.cleaned_data["keep_days"]))
        return redirect(self.success_url)


class AnalyticsView(generic.TemplateView):
    template_name = "analytics.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        sensors = Sensor.objects.select_related("zone")
        context["results"] = [analytics.analyze_sensor(sensor) for sensor in sensors]
        return context


class SensorChart(View):
    def get(self, request, code):
        sensor = get_object_or_404(Sensor, code=code)
        return HttpResponse(analytics.build_chart(sensor), content_type="image/png")


def describe_status(sensor, now):
    summary = mongo.get_latest_summary(sensor.code)
    if summary is None or "last_measured_at" not in summary:
        return {"sensor": sensor, "online": False}
    age = (now - summary["last_measured_at"]).total_seconds()
    value = summary["last_value"]
    return {
        "sensor": sensor,
        "online": age <= ONLINE_SECONDS,
        "value": value,
        "in_norm": sensor.min_value <= value <= sensor.max_value,
        "measured_at": summary["last_measured_at"],
    }


class SensorStatus(generic.TemplateView):
    template_name = "sensor_status.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        now = timezone.now()
        sensors = Sensor.objects.select_related("zone")
        context["statuses"] = [describe_status(sensor, now) for sensor in sensors]
        return context
