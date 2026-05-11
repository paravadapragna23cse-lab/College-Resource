from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('resources/', views.resource_list, name='resource_list'),
    path('resource/<int:pk>/', views.resource_detail, name='resource_detail'),
    path('upload/', views.resource_upload, name='resource_upload'),
    path('resource/<int:pk>/request/', views.resource_request, name='resource_request'),
    path('request-board/', views.request_board, name='request_board'),
    path('register/', views.register, name='register'),
    path('profile/', views.profile, name='profile'),
    path('sell/', views.sell_resources, name='sell_resources'),
    path('resource/<int:pk>/delete/', views.resource_delete, name='resource_delete'),
    path('user/<int:user_id>/resources/', views.user_resources, name='user_resources'),
    path('my-requests/', views.my_resource_requests, name='my_resource_requests'),
    path('request/<int:request_id>/update/', views.update_request_status, name='update_request_status'),
    path('request/<int:request_id>/details/', views.requester_details, name='requester_details'),
] 