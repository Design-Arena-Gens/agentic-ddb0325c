from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    LoginForm,
    RegistrationForm,
    StudyGroupForm,
    StudyMaterialForm,
)
from .models import (
    LeaderboardEntry,
    StudyGroup,
    StudyGroupJoinRequest,
    StudyGroupMembership,
    StudyMaterial,
)


def _adjust_score(user, delta):
    entry, _ = LeaderboardEntry.objects.get_or_create(user=user)
    entry.score = max(0, entry.score + delta)
    entry.save(update_fields=['score', 'updated_at'])


class UserLoginView(LoginView):
    authentication_form = LoginForm
    template_name = 'auth/login.html'
    redirect_authenticated_user = True


def register(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                LeaderboardEntry.objects.get_or_create(user=user)
                login(request, user)
            messages.success(request, 'Account created successfully. Welcome!')
            return redirect('home')
    else:
        form = RegistrationForm()
    return render(request, 'auth/register.html', {'form': form})


@login_required
def home(request):
    recent_materials = StudyMaterial.objects.select_related('uploader')[:5]
    user_groups = (
        StudyGroup.objects.filter(memberships__user=request.user)
        .distinct()
        .prefetch_related('memberships__user')
    )
    top_accounts = LeaderboardEntry.objects.select_related('user')[:5]
    uploaders = (
        StudyMaterial.objects.select_related('uploader')
        .values('uploader__username')
        .distinct()
    )
    context = {
        'recent_materials': recent_materials,
        'user_groups': user_groups,
        'top_accounts': top_accounts,
        'uploaders': uploaders,
    }
    return render(request, 'core/home.html', context)


@login_required
def study_materials(request):
    materials = StudyMaterial.objects.select_related('uploader')
    form = StudyMaterialForm()
    if request.method == 'POST':
        form = StudyMaterialForm(request.POST, request.FILES)
        if form.is_valid():
            material = form.save(commit=False)
            material.uploader = request.user
            material.save()
            _adjust_score(request.user, 10)
            messages.success(request, 'Study material uploaded successfully.')
            return redirect('study_materials')
        messages.error(request, 'Unable to upload material. Please fix the errors below.')
    return render(request, 'core/study_materials.html', {'materials': materials, 'form': form})


@login_required
def study_groups(request):
    groups = list(
        StudyGroup.objects.all()
        .select_related('creator')
        .prefetch_related('memberships__user')
    )
    group_form = StudyGroupForm()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create_group':
            group_form = StudyGroupForm(request.POST)
            if group_form.is_valid():
                with transaction.atomic():
                    group = group_form.save(commit=False)
                    group.creator = request.user
                    group.save()
                    StudyGroupMembership.objects.get_or_create(group=group, user=request.user)
                    _adjust_score(request.user, 5)
                messages.success(request, 'Study group created successfully.')
                return redirect('study_groups')
            messages.error(request, 'Unable to create group. Please fix highlighted errors.')
        elif action == 'request_join':
            group_id = request.POST.get('group_id')
            group = get_object_or_404(StudyGroup, id=group_id)
            join_request, created = StudyGroupJoinRequest.objects.get_or_create(
                group=group,
                user=request.user,
            )
            if created:
                messages.info(request, f'Join request sent to {group.name}.')
            else:
                messages.warning(request, 'You have already requested to join this group.')
            return redirect('study_groups')

    pending_requests = (
        StudyGroupJoinRequest.objects.filter(group__creator=request.user, status=StudyGroupJoinRequest.Status.PENDING)
        .select_related('group', 'user')
    )
    memberships = set(
        StudyGroupMembership.objects.filter(user=request.user).values_list('group_id', flat=True)
    )
    join_requests = {
        req.group_id: req
        for req in StudyGroupJoinRequest.objects.filter(user=request.user)
    }

    for group in groups:
        group.is_member = group.id in memberships
        group.user_join_request = join_requests.get(group.id)

    context = {
        'groups': groups,
        'group_form': group_form,
        'pending_requests': pending_requests,
    }
    return render(request, 'core/study_groups.html', context)


@login_required
@require_POST
def approve_join_request(request, pk):
    join_request = get_object_or_404(
        StudyGroupJoinRequest.objects.select_related('group', 'user'),
        pk=pk,
        group__creator=request.user,
        status=StudyGroupJoinRequest.Status.PENDING,
    )
    with transaction.atomic():
        join_request.status = StudyGroupJoinRequest.Status.APPROVED
        join_request.save(update_fields=['status'])
        StudyGroupMembership.objects.get_or_create(group=join_request.group, user=join_request.user)
        _adjust_score(join_request.user, 3)
    messages.success(request, f'{join_request.user.username} has been added to {join_request.group.name}.')
    return redirect('study_groups')


@login_required
@require_POST
def reject_join_request(request, pk):
    join_request = get_object_or_404(
        StudyGroupJoinRequest.objects.select_related('group', 'user'),
        pk=pk,
        group__creator=request.user,
        status=StudyGroupJoinRequest.Status.PENDING,
    )
    join_request.status = StudyGroupJoinRequest.Status.REJECTED
    join_request.save(update_fields=['status'])
    messages.info(request, f'Request from {join_request.user.username} has been rejected.')
    return redirect('study_groups')


@login_required
def leaderboard(request):
    entries = LeaderboardEntry.objects.select_related('user')
    return render(request, 'core/leaderboard.html', {'entries': entries})


@login_required
def profile(request):
    memberships = (
        StudyGroupMembership.objects.filter(user=request.user)
        .select_related('group')
        .order_by('group__name')
    )
    materials = StudyMaterial.objects.filter(uploader=request.user)
    leaderboard_entry, _ = LeaderboardEntry.objects.get_or_create(user=request.user)

    context = {
        'memberships': memberships,
        'materials': materials,
        'leaderboard_entry': leaderboard_entry,
    }
    return render(request, 'core/profile.html', context)
