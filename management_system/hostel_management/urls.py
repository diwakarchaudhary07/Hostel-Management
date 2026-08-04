from django.urls import path

from .views import *

urlpatterns = [
    path('', user_login, name='home'),
    path('dashboard/', dashboard, name='dashboard'),
    path('login/', user_login, name='login'),
    path('logout/', user_logout, name='logout'),
    path('register/', register, name='register'),
    path('forgot-password/', forgot_password, name='forgot_password'),
    path('verify-email/<uidb64>/<token>/', verify_email, name='verify_email'),
    path('reset-password/<uidb64>/<token>/', reset_password, name='reset_password'),
    path('accounts/reset/<uidb64>/<token>/', reset_password, name='password_reset_confirm'),
]