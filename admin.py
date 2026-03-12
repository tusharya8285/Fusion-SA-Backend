"""
System Administration Module - admin.py
Django Admin registrations for all models.
"""

from django.contrib import admin

from .models import (
    Role,
    UserRole,
    ModulePermission,
    RoleModulePermission,
    UserAccountRequest,
    UserAccountHistory,
    AuditLog,
    LoginHistory,
    SystemConfiguration,
    ModuleConfiguration,
    NotificationTemplate,
    UserNotificationPreference,
    ScheduledTask,
    TaskExecutionLog,
    APIKey,
    APIAccessLog,
)


# ──────────────────────────────────────────────────────────────────────────────
# ROLE & PERMISSION
# ──────────────────────────────────────────────────────────────────────────────

@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display  = ('name', 'designation', 'is_active', 'created_at')
    list_filter   = ('is_active',)
    search_fields = ('name', 'description')
    filter_horizontal = ('permissions',)


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display  = ('user', 'role', 'department', 'is_active', 'assigned_at', 'assigned_by')
    list_filter   = ('is_active', 'role')
    search_fields = ('user__username', 'role__name')
    date_hierarchy = 'assigned_at'


@admin.register(ModulePermission)
class ModulePermissionAdmin(admin.ModelAdmin):
    list_display  = ('module_name', 'permission_type', 'description')
    list_filter   = ('permission_type',)
    search_fields = ('module_name',)


@admin.register(RoleModulePermission)
class RoleModulePermissionAdmin(admin.ModelAdmin):
    list_display = ('role', 'module_permission')
    list_filter  = ('role',)


# ──────────────────────────────────────────────────────────────────────────────
# USER MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

@admin.register(UserAccountRequest)
class UserAccountRequestAdmin(admin.ModelAdmin):
    list_display   = ('requested_username', 'requested_email', 'requested_user_type', 'status', 'requested_at')
    list_filter    = ('status', 'requested_user_type')
    search_fields  = ('requested_username', 'requested_email')
    date_hierarchy = 'requested_at'
    readonly_fields = ('requested_at', 'processed_at')


@admin.register(UserAccountHistory)
class UserAccountHistoryAdmin(admin.ModelAdmin):
    list_display   = ('user', 'action', 'performed_by', 'performed_at', 'ip_address')
    list_filter    = ('action',)
    search_fields  = ('user__username',)
    date_hierarchy = 'performed_at'
    readonly_fields = ('performed_at',)


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT LOGGING
# ──────────────────────────────────────────────────────────────────────────────

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display   = ('user', 'action', 'module', 'model_name', 'object_id', 'timestamp')
    list_filter    = ('action', 'module')
    search_fields  = ('user__username', 'module', 'description')
    date_hierarchy = 'timestamp'
    readonly_fields = (
        'user', 'action', 'module', 'model_name', 'object_id',
        'description', 'old_values', 'new_values',
        'ip_address', 'user_agent', 'timestamp',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    list_display   = ('user', 'login_time', 'logout_time', 'successful', 'ip_address', 'device_type')
    list_filter    = ('successful',)
    search_fields  = ('user__username', 'ip_address')
    date_hierarchy = 'login_time'
    readonly_fields = (
        'user', 'login_time', 'logout_time', 'ip_address',
        'user_agent', 'device_type', 'session_key',
        'successful', 'failure_reason',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

@admin.register(SystemConfiguration)
class SystemConfigurationAdmin(admin.ModelAdmin):
    list_display  = ('key', 'value', 'config_type', 'module', 'is_editable', 'updated_at')
    list_filter   = ('config_type', 'is_editable', 'module')
    search_fields = ('key', 'description')
    readonly_fields = ('updated_at',)


@admin.register(ModuleConfiguration)
class ModuleConfigurationAdmin(admin.ModelAdmin):
    list_display = ('module_name', 'is_enabled', 'maintenance_mode', 'updated_at')
    list_filter  = ('is_enabled', 'maintenance_mode')
    search_fields = ('module_name',)
    readonly_fields = ('updated_at',)


# ──────────────────────────────────────────────────────────────────────────────
# NOTIFICATION
# ──────────────────────────────────────────────────────────────────────────────

@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display  = ('name', 'template_type', 'module', 'is_active')
    list_filter   = ('template_type', 'is_active', 'module')
    search_fields = ('name', 'subject', 'body')


@admin.register(UserNotificationPreference)
class UserNotificationPreferenceAdmin(admin.ModelAdmin):
    list_display  = ('user', 'email_notifications', 'sms_notifications', 'push_notifications')
    search_fields = ('user__username',)


# ──────────────────────────────────────────────────────────────────────────────
# SCHEDULED TASKS
# ──────────────────────────────────────────────────────────────────────────────

@admin.register(ScheduledTask)
class ScheduledTaskAdmin(admin.ModelAdmin):
    list_display  = ('name', 'task_function', 'schedule', 'status', 'last_run', 'last_status')
    list_filter   = ('status',)
    search_fields = ('name', 'task_function')
    readonly_fields = ('last_run', 'next_run', 'last_status', 'last_error')


@admin.register(TaskExecutionLog)
class TaskExecutionLogAdmin(admin.ModelAdmin):
    list_display  = ('task', 'started_at', 'ended_at', 'status')
    list_filter   = ('status',)
    date_hierarchy = 'started_at'
    readonly_fields = ('task', 'started_at', 'ended_at', 'status', 'output', 'error')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


# ──────────────────────────────────────────────────────────────────────────────
# API MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display  = ('name', 'user', 'is_active', 'rate_limit', 'created_at', 'expires_at', 'last_used')
    list_filter   = ('is_active',)
    search_fields = ('name', 'user__username')
    readonly_fields = ('key', 'created_at', 'last_used')


@admin.register(APIAccessLog)
class APIAccessLogAdmin(admin.ModelAdmin):
    list_display  = ('api_key', 'method', 'endpoint', 'response_code', 'ip_address', 'timestamp')
    list_filter   = ('method', 'response_code')
    date_hierarchy = 'timestamp'
    readonly_fields = (
        'api_key', 'endpoint', 'method', 'request_data',
        'response_code', 'ip_address', 'timestamp',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
