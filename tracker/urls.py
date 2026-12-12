from django.urls import path
from . import views
urlpatterns = [
    path('', views.home, name='home'), path('login/', views.login_view, name='login'), path('logout/', views.logout_view, name='logout'),
    path('dashboard/<str:role>/', views.dashboard, name='dashboard'), path('waste/', views.entries, name='entries'),
    path('waste/new/', views.add_entry, name='add_entry'), path('collections/', views.tasks, name='tasks'),
    path('collections/new/', views.new_request, name='new_request'), path('collections/<int:pk>/', views.task, name='task'),
    path('inventory/', views.inventory, name='inventory'), path('bins/<int:pk>/qr/', views.bin_qr, name='bin_qr'),
    path('manage/<str:kind>/', views.directory, name='directory'), path('issues/', views.issues, name='issues'),
    path('issues/<int:pk>/resolve/', views.resolve_issue, name='resolve_issue'), path('reports/', views.reports, name='reports'),
]
