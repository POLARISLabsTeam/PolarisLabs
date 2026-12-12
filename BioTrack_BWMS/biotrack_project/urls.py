from django.urls import path
from django.views.generic import TemplateView
from core import views

urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
    path('api/health', views.health),
    path('api/state', views.state),
    path('api/summary', views.summary),
    path('api/login', views.login_api),
    path('api/audit', views.audit_api),
    path('api/sync', views.sync_api),
]
