from django.urls import path

from . import views
from .checklist import atualizar_checklist

urlpatterns = [
    path('checklist/<str:tipo>/<int:pk>/', atualizar_checklist, name='atualizar_checklist'),
    path('', views.index, name = 'index')
]