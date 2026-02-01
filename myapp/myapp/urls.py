from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenVerifyView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Аутентификация
    path('accounts/', include('accounts.urls')),
    
    # Управление доступом (только для администраторов)
    path('api/auth/', include('authorization.urls')),
    
    # Бизнес-объекты
    path('api/business/', include('business.urls')),
    
    # JWT
    path('api/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
]