from django.contrib import admin

from .models import LeaderboardEntry, StudyGroup, StudyGroupJoinRequest, StudyGroupMembership, StudyMaterial


@admin.register(StudyMaterial)
class StudyMaterialAdmin(admin.ModelAdmin):
    list_display = ('title', 'uploader', 'uploaded_at')
    search_fields = ('title', 'uploader__username')
    list_filter = ('uploaded_at',)


class StudyGroupMembershipInline(admin.TabularInline):
    model = StudyGroupMembership
    extra = 0


@admin.register(StudyGroup)
class StudyGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'creator', 'created_at')
    search_fields = ('name', 'creator__username')
    inlines = [StudyGroupMembershipInline]


@admin.register(StudyGroupJoinRequest)
class StudyGroupJoinRequestAdmin(admin.ModelAdmin):
    list_display = ('group', 'user', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('group__name', 'user__username')


@admin.register(LeaderboardEntry)
class LeaderboardEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'score', 'updated_at')
    search_fields = ('user__username',)
