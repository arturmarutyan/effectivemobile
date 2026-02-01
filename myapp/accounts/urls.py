from django.urls import path
from .views import (
    RegisterView, LoginView, LogoutView, 
    UserProfileView, DeleteAccountView
)
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('profile/', UserProfileView.as_view(), name='profile'),
    path('delete-account/', DeleteAccountView.as_view(), name='delete_account'),
    
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]