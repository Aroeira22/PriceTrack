# core/urls.py
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
from .forms import EmailAuthenticationForm # Importando o novo formulário de login

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('registro/', views.registro, name='registro'),
    path('login/', auth_views.LoginView.as_view(
            template_name='login.html',
            authentication_form=EmailAuthenticationForm # Especifica o formulário a ser usado
        ), name='login'),
    path('alerta/<int:alert_id>/', views.alert_detail, name='alert_detail'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
]
