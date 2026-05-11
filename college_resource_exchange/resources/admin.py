from django.contrib import admin
from .models import UserProfile, Resource, ResourceRequest, RequestBoardPost

admin.site.register(UserProfile)
admin.site.register(Resource)

@admin.register(ResourceRequest)
class ResourceRequestAdmin(admin.ModelAdmin):
    list_display = ('resource', 'requester', 'status', 'created_at')
    search_fields = ('resource__title', 'requester__username')
    list_filter = ('status', 'created_at', 'resource')

admin.site.register(RequestBoardPost)