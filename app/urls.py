from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('add/', views.add_item, name='add_item'),
    path('delete/', views.delete_item, name='delete_item'),
    path('delete-page/', views.delete_page, name='delete_page'),
]
