from django.db import models
from django.contrib.auth.models import User

class GBVIncidentReport(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('action_taken', 'Action Taken'),
        ('closed', 'Closed'),
    ]
    
    INCIDENT_TYPE_CHOICES = [
        ('physical', 'Physical Violence'),
        ('sexual', 'Sexual Violence'),
        ('emotional', 'Emotional/Psychological Abuse'),
        ('economic', 'Economic Abuse'),
        ('harassment', 'Harassment'),
        ('other', 'Other'),
    ]
    
    URGENCY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical - Immediate Attention Required'),
    ]
    
    # Reporter Information (Optional - can be anonymous)
    reporter_name = models.CharField(max_length=200, blank=True, help_text="Optional - can remain anonymous")
    reporter_contact = models.CharField(max_length=100, blank=True)
    reporter_relationship = models.CharField(max_length=200, blank=True, help_text="Relationship to survivor")
    is_anonymous = models.BooleanField(default=False)
    
    # Incident Details
    incident_type = models.CharField(max_length=50, choices=INCIDENT_TYPE_CHOICES, blank=True)
    incident_date = models.DateField(null=True, blank=True)
    incident_time = models.TimeField(null=True, blank=True)
    incident_location = models.TextField(blank=True)
    
    # Survivor Information (Protected)
    survivor_age_range = models.CharField(max_length=50, blank=True)
    survivor_gender = models.CharField(max_length=50, blank=True)
    
    # Incident Description
    incident_description = models.TextField(blank=True, help_text="What happened")
    perpetrator_description = models.TextField(blank=True, help_text="Description of perpetrator if known")
    witnesses_present = models.TextField(blank=True, help_text="Were there any witnesses")
    
    # Current Situation
    immediate_safety_concern = models.TextField(blank=True, help_text="Is survivor currently safe")
    medical_attention_needed = models.TextField(blank=True, help_text="Does survivor need medical attention")
    police_contacted = models.TextField(blank=True, help_text="Have police been contacted")
    
    # Support & Action
    support_requested = models.TextField(blank=True, help_text="What kind of support is needed")
    additional_information = models.TextField(blank=True, help_text="Any other relevant information")
    
    # System Fields
    urgency_level = models.CharField(max_length=20, choices=URGENCY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    
    # Input Method Tracking
    INPUT_METHOD_CHOICES = [
        ('voice', 'Voice Input'),
        ('manual', 'Manual Text Input'),
    ]
    input_method = models.CharField(max_length=10, choices=INPUT_METHOD_CHOICES, default='voice')

    # Voice Input Tracking
    current_field = models.CharField(max_length=50, default='incident_type')
    fields_completed = models.JSONField(default=list, blank=True)
    
    # Confidentiality
    confidential = models.BooleanField(default=True)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'GBV Incident Report'
        verbose_name_plural = 'GBV Incident Reports'
    
    def __str__(self):
        return f"GBV Report #{self.id} - {self.incident_type} - {self.created_at.strftime('%Y-%m-%d')}"
    
    def get_completion_percentage(self):
        total_fields = 13  # Critical fields
        completed = len(self.fields_completed) if self.fields_completed else 0
        return int((completed / total_fields) * 100)
    
    def get_next_field(self):
        field_order = [
            'is_anonymous',
            'incident_type',
            'incident_date',
            'incident_time',
            'incident_location',
            'incident_description',
            'survivor_age_range',
            'survivor_gender',
            'perpetrator_description',
            'witnesses_present',
            'immediate_safety_concern',
            'medical_attention_needed',
            'police_contacted',
            'support_requested',
            'additional_information'
        ]
        
        for field in field_order:
            if field not in (self.fields_completed or []):
                return field
        return None


class VoiceSession(models.Model):
    report = models.ForeignKey(GBVIncidentReport, on_delete=models.CASCADE, related_name='voice_sessions')
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(default=0)
    fields_filled = models.JSONField(default=list, blank=True)
    
    class Meta:
        ordering = ['-started_at']
    
    def __str__(self):
        return f"Session for Report #{self.report.id} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"


class VoiceInput(models.Model):
    report = models.ForeignKey(GBVIncidentReport, on_delete=models.CASCADE, related_name='voice_inputs')
    session = models.ForeignKey(VoiceSession, on_delete=models.CASCADE, related_name='inputs', null=True)
    field_name = models.CharField(max_length=50)
    prompt_text = models.TextField()
    user_response = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['timestamp']
    
    def __str__(self):
        return f"{self.field_name} - {self.timestamp.strftime('%H:%M:%S')}"


# Keep original models for backwards compatibility
class VoiceInteraction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    user_text = models.TextField(help_text="Text transcribed from user's voice")
    bot_response = models.TextField(help_text="Response generated by the system")
    timestamp = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, null=True, blank=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Voice Interaction'
        verbose_name_plural = 'Voice Interactions'
    
    def __str__(self):
        return f"Interaction at {self.timestamp.strftime('%Y-%m-%d %H:%M')}"


class UserVoicePreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    preferred_voice = models.CharField(
        max_length=50,
        default='Google US English',
        help_text="Preferred text-to-speech voice"
    )
    speech_rate = models.FloatField(default=1.0, help_text="Speech rate (0.5 to 2.0)")
    auto_speak = models.BooleanField(default=True, help_text="Automatically speak responses")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Voice Preference'
        verbose_name_plural = 'User Voice Preferences'
    
    def __str__(self):
        return f"Voice preferences for {self.user.username}"

class Report(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('reviewed', 'Reviewed'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    # Report Identification
    report_title = models.CharField(max_length=200, blank=True)
    report_date = models.DateField(null=True, blank=True)
    department = models.CharField(max_length=100, blank=True)
    
    # Report Content
    executive_summary = models.TextField(blank=True)
    objectives = models.TextField(blank=True)
    methodology = models.TextField(blank=True)
    findings = models.TextField(blank=True)
    recommendations = models.TextField(blank=True)
    conclusion = models.TextField(blank=True)
    
    # Metadata
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Voice Input Tracking
    current_field = models.CharField(max_length=50, default='report_title')
    fields_completed = models.JSONField(default=list, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Report'
        verbose_name_plural = 'Reports'
    
    def __str__(self):
        return f"{self.report_title or 'Untitled Report'} - {self.created_at.strftime('%Y-%m-%d')}"
    
    def get_completion_percentage(self):
        total_fields = 9  # Total required fields
        completed = len(self.fields_completed) if self.fields_completed else 0
        return int((completed / total_fields) * 100)
    
    def get_next_field(self):
        field_order = [
            'report_title',
            'department',
            'report_date',
            'executive_summary',
            'objectives',
            'methodology',
            'findings',
            'recommendations',
            'conclusion'
        ]
        
        for field in field_order:
            if field not in (self.fields_completed or []):
                return field
        return None


class VoiceSessionReport(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name='voice_sessions_report')
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(default=0)
    fields_filled = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"Session for {self.report} - {self.started_at.strftime('%Y-%m-%d %H:%M')}"


class VoiceInputReport(models.Model):
    report = models.ForeignKey(Report, on_delete=models.CASCADE, related_name='voice_inputs_report')
    session = models.ForeignKey(VoiceSessionReport, on_delete=models.CASCADE, related_name='inputs', null=True)
    field_name = models.CharField(max_length=50)
    prompt_text = models.TextField()
    user_response = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.field_name} - {self.timestamp.strftime('%H:%M:%S')}"
