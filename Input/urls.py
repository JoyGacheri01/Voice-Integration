from django.urls import path
from . import views


urlpatterns = [
path('', views.home, name='home'),

path('api/process-voice/', views.process_voice_input, name='process_voice'),
path('api/save-data/', views.save_voice_data, name='save_data'),
path('reports/', views.report_list, name='report_list'),
path('reports/create/', views.create_report, name='create_report'),
path('reports/<int:report_id>/voice/', views.voice_report, name='voice_report'),
path('reports/<int:report_id>/view/', views.view_report, name='view_report'),
    path('reports/<int:report_id>/start-session/', views.start_voice_session, name='start_session'),
    path('reports/<int:report_id>/save-input/', views.save_voice_input, name='save_input'),
    path('reports/<int:report_id>/save-manual-input/', views.save_manual_input, name='save_manual_input'),
    path('reports/<int:report_id>/set-input-method/', views.set_input_method, name='set_input_method'),
path('reports/<int:report_id>/status/', views.get_report_status, name='report_status'),
path('reports/<int:report_id>/manual/', views.manual_report, name='manual_report'),
]
