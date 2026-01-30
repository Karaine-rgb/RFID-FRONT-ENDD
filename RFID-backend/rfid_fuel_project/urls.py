from django.contrib import admin
from django.urls import path, include
from rest_framework.authtoken.views import obtain_auth_token

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # React uses this for login: axios.post('http://127.0.0.1:8000/api-token-auth/')
    path('api-token-auth/', obtain_auth_token, name='api_token_auth'),
    
    # Routes everything else to your fuel_system app
    path('', include('fuel_system.urls')), 
]