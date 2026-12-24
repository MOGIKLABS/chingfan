"""Web addresses for the scorebook."""

from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.LogIn.as_view(), name='login'),
    path('logout/', views.log_out, name='logout'),
]
