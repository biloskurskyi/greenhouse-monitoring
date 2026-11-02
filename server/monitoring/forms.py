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
