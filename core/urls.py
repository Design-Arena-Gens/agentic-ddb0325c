from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import (
    UserLoginView,
    approve_join_request,
    home,
    leaderboard,
    profile,
    register,
    reject_join_request,
    study_groups,
    study_materials,
)

urlpatterns = [
    path('', UserLoginView.as_view(), name='login'),
    path('register/', register, name='register'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('home/', home, name='home'),
    path('materials/', study_materials, name='study_materials'),
    path('groups/', study_groups, name='study_groups'),
    path('leaderboard/', leaderboard, name='leaderboard'),
    path('profile/', profile, name='profile'),
    path('groups/requests/<int:pk>/approve/', approve_join_request, name='approve_join_request'),
    path('groups/requests/<int:pk>/reject/', reject_join_request, name='reject_join_request'),
]
