from django import forms

from edge_admin.models import Sensor


class SensorForm(forms.ModelForm):
    class Meta:
        model = Sensor
        fields = "__all__"
