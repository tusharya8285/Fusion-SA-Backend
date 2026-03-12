"""
System Administration Module - api/urls.py
All URL routing for the System Admin API.
"""

from django.urls import path

from .views import (
    # Roles
    RoleListCreateView,
    RoleDetailView,
    RolePermissionView,
    # Users
    UserListView,
    UserDetailView,
    UserRoleListCreateView,
    UserRoleRevokeView,
    # Account Requests
    AccountRequestListCreateView,
    AccountRequestProcessView,
    # Audit
    AuditLogListView,
    LoginHistoryListView,
    # System Configuration
    SystemConfigListCreateView,
    SystemConfigDetailView,
    ModuleConfigListView,
    ModuleConfigDetailView,
    # Scheduled Tasks
    ScheduledTaskListCreateView,
    ScheduledTaskDetailView,
    TaskExecutionLogListView,
    # API Keys
    APIKeyListCreateView,
    APIKeyRevokeView,
    APIAccessLogListView,
    # Notifications
    NotificationTemplateListCreateView,
    UserNotificationPreferenceView,
    # Utility
    PermissionCheckView,
)

app_name = 'system_admin'

urlpatterns = [

    # ── Roles ──────────────────────────────────────────────────────────────────
    path('roles/',                          RoleListCreateView.as_view(),    name='role-list-create'),
    path('roles/<int:role_id>/',            RoleDetailView.as_view(),        name='role-detail'),
    path('roles/<int:role_id>/permissions/',RolePermissionView.as_view(),    name='role-permissions'),

    # ── Users ──────────────────────────────────────────────────────────────────
    path('users/',                                          UserListView.as_view(),           name='user-list'),
    path('users/<int:user_id>/',                            UserDetailView.as_view(),         name='user-detail'),
    path('users/<int:user_id>/roles/',                      UserRoleListCreateView.as_view(), name='user-role-list-create'),
    path('users/<int:user_id>/roles/<int:user_role_id>/',   UserRoleRevokeView.as_view(),     name='user-role-revoke'),
    path('users/<int:user_id>/notification-preferences/',   UserNotificationPreferenceView.as_view(), name='user-notification-pref'),

    # ── Account Requests ───────────────────────────────────────────────────────
    path('account-requests/',                           AccountRequestListCreateView.as_view(), name='account-request-list-create'),
    path('account-requests/<int:request_id>/process/',  AccountRequestProcessView.as_view(),    name='account-request-process'),

    # ── Audit ──────────────────────────────────────────────────────────────────
    path('audit-logs/',     AuditLogListView.as_view(),     name='audit-log-list'),
    path('login-history/',  LoginHistoryListView.as_view(),  name='login-history-list'),

    # ── System Configuration ───────────────────────────────────────────────────
    path('config/',                 SystemConfigListCreateView.as_view(), name='config-list-create'),
    path('config/<str:key>/',       SystemConfigDetailView.as_view(),     name='config-detail'),
    path('modules/',                ModuleConfigListView.as_view(),       name='module-config-list'),
    path('modules/<str:module_name>/', ModuleConfigDetailView.as_view(),  name='module-config-detail'),

    # ── Scheduled Tasks ────────────────────────────────────────────────────────
    path('tasks/',                          ScheduledTaskListCreateView.as_view(), name='task-list-create'),
    path('tasks/<int:task_id>/',            ScheduledTaskDetailView.as_view(),     name='task-detail'),
    path('tasks/<int:task_id>/logs/',       TaskExecutionLogListView.as_view(),    name='task-execution-logs'),

    # ── API Keys ───────────────────────────────────────────────────────────────
    path('api-keys/',                           APIKeyListCreateView.as_view(),  name='api-key-list-create'),
    path('api-keys/<int:key_id>/',              APIKeyRevokeView.as_view(),      name='api-key-revoke'),
    path('api-keys/<int:key_id>/logs/',         APIAccessLogListView.as_view(),  name='api-key-access-logs'),

    # ── Notifications ──────────────────────────────────────────────────────────
    path('notification-templates/', NotificationTemplateListCreateView.as_view(), name='notification-template-list-create'),

    # ── Utilities ──────────────────────────────────────────────────────────────
    path('check-permission/', PermissionCheckView.as_view(), name='check-permission'),
]
