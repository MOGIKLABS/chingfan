"""Web addresses for the scorebook."""

from django.urls import path

from . import extra_views, views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.LogIn.as_view(), name='login'),
    path('logout/', views.log_out, name='logout'),
    path('rules/', views.house_rules, name='house_rules'),
    path('nights/new/', views.night_new, name='night_new'),
    path('nights/<int:pk>/', views.night_table, name='night_table'),
    path('nights/<int:pk>/edit/', views.night_edit, name='night_edit'),
    path('nights/<int:pk>/delete/', views.night_delete, name='night_delete'),
    path('nights/<int:pk>/money/', views.night_money, name='night_money'),
    path(
        'nights/<int:pk>/accounts/',
        extra_views.night_accounts,
        name='night_accounts',
    ),
    path(
        'nights/<int:pk>/round/', extra_views.night_round, name='night_round'
    ),
    path('hands/guide/', extra_views.hand_guide, name='hand_guide'),
    path('nights/<int:pk>/hands/new/', views.hand_new, name='hand_new'),
    path('hands/<int:pk>/edit/', views.hand_edit, name='hand_edit'),
    path('hands/<int:pk>/delete/', views.hand_delete, name='hand_delete'),
]
