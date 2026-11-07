from django import forms

from monitoring.models import Sensor, Zone


class ZoneForm(forms.ModelForm):
    class Meta:
        model = Zone
        fields = "__all__"


class SensorForm(forms.ModelForm):
    class Meta:
        model = Sensor
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        min_value = cleaned_data.get("min_value")
        max_value = cleaned_data.get("max_value")
        if min_value is not None and max_value is not None and min_value >= max_value:
            raise forms.ValidationError("Нижня межа норми має бути меншою за верхню.")
        return cleaned_data


class SummaryFilterForm(forms.Form):
    sensor = forms.ModelChoiceField(label="Датчик", queryset=Sensor.objects.all(), to_field_name="code")
    start = forms.DateTimeField(label="Від", widget=forms.DateTimeInput(attrs={"type": "datetime-local"}))
    end = forms.DateTimeField(label="До", widget=forms.DateTimeInput(attrs={"type": "datetime-local"}))

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("start")
        end = cleaned_data.get("end")
        if start and end and start >= end:
            raise forms.ValidationError("Початок періоду має бути раніше за кінець.")
        return cleaned_data


class SummaryCleanupForm(forms.Form):
    keep_days = forms.IntegerField(label="Залишити днів", min_value=1, max_value=365)
