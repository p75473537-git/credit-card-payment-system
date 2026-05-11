from django.contrib import admin
from django.urls import path
from django.http import JsonResponse

def home(request):
    return JsonResponse({'message': 'Django server is running!', 'status': 'success', 'server': 'Credit Card Payment System'})

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
]
