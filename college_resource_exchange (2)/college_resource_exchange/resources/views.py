from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from .models import Resource, ResourceRequest, RequestBoardPost, UserProfile
from .forms import ResourceForm, ResourceRequestForm, RequestBoardPostForm, UserRegisterForm, UserProfileForm
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import HttpResponseForbidden

# Beautiful homepage
def home(request):
    # Get some featured resources for the homepage
    featured_resources = Resource.objects.all().order_by('-created_at')[:6]
    stats = {
        'total_resources': Resource.objects.count(),
        'selling_resources': Resource.objects.filter(action_type='Sell').count(),
        'donation_resources': Resource.objects.filter(action_type='Donate').count(),
        'exchange_resources': Resource.objects.filter(action_type='Exchange').count(),
    }
    return render(request, 'resources/home.html', {
        'featured_resources': featured_resources,
        'stats': stats
    })

# List all resources (separate page)
def resource_list(request):
    action_filter = request.GET.get('action_type', '')
    if action_filter:
        resources = Resource.objects.filter(action_type=action_filter).order_by('-created_at')
    else:
        resources = Resource.objects.all().order_by('-created_at')
    return render(request, 'resources/resource_list.html', {'resources': resources, 'action_filter': action_filter})

# Resource detail view
def resource_detail(request, pk):
    resource = get_object_or_404(Resource, pk=pk)
    
    # Check if current user has already requested this resource
    user_request = None
    if request.user.is_authenticated:
        user_request = ResourceRequest.objects.filter(resource=resource, requester=request.user).first()
    
    context = {
        'resource': resource,
        'user_request': user_request,
    }
    return render(request, 'resources/resource_detail.html', context)

# Upload a new resource
@login_required
def resource_upload(request):
    if request.method == 'POST':
        form = ResourceForm(request.POST, request.FILES)
        if form.is_valid():
            resource = form.save(commit=False)
            resource.owner = request.user
            resource.save()
            return redirect('resource_list')
    else:
        form = ResourceForm()
    return render(request, 'resources/resource_upload.html', {'form': form})

# Request a resource
@login_required
def resource_request(request, pk):
    resource = get_object_or_404(Resource, pk=pk)
    
    # Prevent users from requesting their own resources
    if request.user == resource.owner:
        messages.error(request, 'You cannot request your own resource.')
        return redirect('resource_detail', pk=pk)
    
    # Check if user has already requested this resource
    existing_request = ResourceRequest.objects.filter(resource=resource, requester=request.user).first()
    if existing_request:
        messages.warning(request, f'You have already requested this resource. Status: {existing_request.status}')
        return redirect('resource_detail', pk=pk)
    
    if request.method == 'POST':
        form = ResourceRequestForm(request.POST)
        if form.is_valid():
            req = form.save(commit=False)
            req.resource = resource
            req.requester = request.user
            req.save()
            messages.success(request, f'Your request has been sent to {resource.owner.username}! They will review it and get back to you.')
            return redirect('resource_detail', pk=pk)
    else:
        form = ResourceRequestForm()
    return render(request, 'resources/resource_request.html', {'form': form, 'resource': resource})

# Request board (list and post requests)
def request_board(request):
    if request.method == 'POST':
        if request.user.is_authenticated:
            form = RequestBoardPostForm(request.POST)
            if form.is_valid():
                post = form.save(commit=False)
                post.user = request.user
                post.save()
                return redirect('request_board')
        else:
            return redirect('login')
    else:
        form = RequestBoardPostForm()
    posts = RequestBoardPost.objects.all().order_by('-created_at')
    return render(request, 'resources/request_board.html', {'form': form, 'posts': posts})

# User registration
def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        profile_form = UserProfileForm(request.POST)
        if form.is_valid() and profile_form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            profile = profile_form.save(commit=False)
            profile.user = user
            # Set mobile number from the registration form if provided
            if form.cleaned_data.get('mobile_number'):
                profile.mobile_number = form.cleaned_data['mobile_number']
            profile.save()
            login(request, user)
            return redirect('resource_list')
    else:
        form = UserRegisterForm()
        profile_form = UserProfileForm()
    return render(request, 'resources/register.html', {'form': form, 'profile_form': profile_form})

# User profile (view and edit)
@login_required
def profile(request):
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=user_profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=user_profile)
    
    context = {
        'form': form,
        'user_profile': user_profile,
    }
    return render(request, 'resources/profile.html', context)

# Sell resources page
def sell_resources(request):
    selling_resources = Resource.objects.filter(action_type='Sell').order_by('-created_at')
    return render(request, 'resources/sell_resources.html', {'resources': selling_resources})

def resource_delete(request, pk):
    resource = get_object_or_404(Resource, pk=pk)
    if not request.user.is_authenticated or request.user != resource.owner:
        return HttpResponseForbidden("You are not allowed to delete this resource.")
    if request.method == 'POST':
        resource.delete()
        messages.success(request, 'Resource deleted successfully.')
        return redirect('resource_list')
    return render(request, 'resources/resource_confirm_delete.html', {'resource': resource})

# Handle resource request actions (accept/decline)
@login_required
def handle_request(request, request_id, action):
    resource_request = get_object_or_404(ResourceRequest, pk=request_id)
    
    # Check if the current user owns the resource
    if resource_request.resource.owner != request.user:
        messages.error(request, 'You are not authorized to perform this action.')
        return redirect('all_resource_requests')
    
    if action == 'accept':
        resource_request.status = 'Accepted'
        messages.success(request, f'Request from {resource_request.requester.username} has been accepted.')
    elif action == 'decline':
        resource_request.status = 'Declined'
        messages.success(request, f'Request from {resource_request.requester.username} has been declined.')
    else:
        messages.error(request, 'Invalid action.')
        return redirect('all_resource_requests')
    
    resource_request.save()
    return redirect('all_resource_requests')

# View request details
@login_required
def request_detail(request, request_id):
    resource_request = get_object_or_404(ResourceRequest, pk=request_id)
    
    # Check if the current user is either the resource owner or the requester
    if resource_request.resource.owner != request.user and resource_request.requester != request.user:
        messages.error(request, 'You are not authorized to view this request.')
        return redirect('profile')
    
    # Get the profile of the other person (requester if you're owner, owner if you're requester)
    if resource_request.resource.owner == request.user:
        # You're the owner, get requester's profile
        user_profile = UserProfile.objects.filter(user=resource_request.requester).first()
    else:
        # You're the requester, get owner's profile
        user_profile = UserProfile.objects.filter(user=resource_request.resource.owner).first()
    
    return render(request, 'resources/request_detail.html', {
        'resource_request': resource_request,
        'user_profile': user_profile
    })

# Manage resource requests for a specific resource
@login_required
def manage_resource_requests(request, resource_id):
    resource = get_object_or_404(Resource, pk=resource_id)
    
    # Check if the current user owns the resource
    if resource.owner != request.user:
        messages.error(request, 'You are not authorized to manage requests for this resource.')
        return redirect('resource_list')
    
    # Get all requests for this resource
    requests = ResourceRequest.objects.filter(resource=resource).order_by('-created_at')
    
    return render(request, 'resources/manage_resource_requests.html', {
        'resource': resource,
        'requests': requests
    })

# Centralized dashboard for managing all resource requests
@login_required
def all_resource_requests(request):
    # Get all resources owned by the user
    user_resources = Resource.objects.filter(owner=request.user)
    
    # Get all requests for user's resources
    all_requests = ResourceRequest.objects.filter(resource__owner=request.user).order_by('-created_at')
    
    # Group requests by status
    pending_requests = all_requests.filter(status='Pending')
    accepted_requests = all_requests.filter(status='Accepted')
    declined_requests = all_requests.filter(status='Declined')
    
    # Get request statistics
    total_requests = all_requests.count()
    total_resources_with_requests = user_resources.filter(resourcerequest__isnull=False).distinct().count()
    
    context = {
        'all_requests': all_requests,
        'pending_requests': pending_requests,
        'accepted_requests': accepted_requests,
        'declined_requests': declined_requests,
        'total_requests': total_requests,
        'total_resources_with_requests': total_resources_with_requests,
        'user_resources': user_resources,
    }
    
    return render(request, 'resources/all_resource_requests.html', context)
