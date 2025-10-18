from django.contrib import admin
from .models import GBVIncidentReport

@admin.register(GBVIncidentReport)
class GBVIncidentReportAdmin(admin.ModelAdmin):
    list_display = ['id', 'incident_type', 'urgency_level', 'status', 'created_at']
    list_filter = ['urgency_level', 'status', 'incident_type']
    search_fields = ['incident_description']