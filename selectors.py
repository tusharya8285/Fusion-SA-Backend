"""
System Administration Module - selectors.py
All database read operations (.objects usage lives here only).
"""

from django.contrib.auth.models import User
from applications.globals.models import HoldsDesignation, DepartmentInfo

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
# ROLE SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def get_all_roles(active_only: bool = True):
    """Return all Role objects, optionally filtering to active ones."""
    qs = Role.objects.all()
    if active_only:
        qs = qs.filter(is_active=True)
    return qs.select_related('designation')


def get_role_by_id(role_id: int) -> Role:
    """Return a single Role by primary key."""
    return Role.objects.select_related('designation').get(pk=role_id)


def get_role_by_name(name: str) -> Role:
    """Return a single Role by its unique name."""
    return Role.objects.get(name=name)


def get_user_roles(user: User) -> list[dict]:
    """
    Return all effective roles for a user as a list of dicts.
    Sources: explicit UserRole assignments + roles linked via HoldsDesignation.
    """
    roles = []

    # 1. Direct UserRole assignments
    user_roles = (
        UserRole.objects
        .filter(user=user, is_active=True)
        .select_related('role', 'department')
    )
    for ur in user_roles:
        roles.append({
            'type':       'custom',
            'role':       ur.role,
            'department': ur.department,
        })

    # 2. Roles derived from designations held in globals
    designations = (
        HoldsDesignation.objects
        .filter(user=user)
        .select_related('designation')
    )
    for hd in designations:
        designation_roles = Role.objects.filter(
            designation=hd.designation,
            is_active=True,
        )
        for role in designation_roles:
            roles.append({
                'type':        'designation',
                'role':        role,
                'designation': hd.designation,
            })

    return roles


def get_user_role_assignments(user: User):
    """Return UserRole queryset for a given user."""
    return (
        UserRole.objects
        .filter(user=user)
        .select_related('role', 'department', 'assigned_by')
    )


# ──────────────────────────────────────────────────────────────────────────────
# PERMISSION SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def check_module_permission(user: User, module_name: str, permission_type: str) -> bool:
    """
    Return True if the user has the given permission on the given module.
    Checks custom UserRole assignments first, then designation-derived roles.
    """
    # Check via active UserRole entries
    user_roles = (
        UserRole.objects
        .filter(user=user, is_active=True)
        .select_related('role')
    )
    for ur in user_roles:
        if RoleModulePermission.objects.filter(
            role=ur.role,
            module_permission__module_name=module_name,
            module_permission__permission_type=permission_type,
        ).exists():
            return True

    # Check via HoldsDesignation → Role → RoleModulePermission
    designations = HoldsDesignation.objects.filter(user=user)
    for hd in designations:
        roles = Role.objects.filter(designation=hd.designation, is_active=True)
        for role in roles:
            if RoleModulePermission.objects.filter(
                role=role,
                module_permission__module_name=module_name,
                module_permission__permission_type=permission_type,
            ).exists():
                return True

    return False


def get_all_module_permissions():
    """Return all ModulePermission objects."""
    return ModulePermission.objects.all()


def get_module_permissions_by_role(role: Role):
    """Return all ModulePermissions linked to a given Role."""
    return (
        RoleModulePermission.objects
        .filter(role=role)
        .select_related('module_permission')
    )


# ──────────────────────────────────────────────────────────────────────────────
# USER MANAGEMENT SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def get_all_users():
    """Return all Django User objects with related ExtraInfo where possible."""
    return User.objects.select_related('extrainfo').all()


def get_user_by_id(user_id: int) -> User:
    return User.objects.select_related('extrainfo').get(pk=user_id)


def get_user_by_username(username: str) -> User:
    return User.objects.select_related('extrainfo').get(username=username)


def get_account_requests(status: str | None = None):
    """Return account requests, optionally filtered by status."""
    qs = UserAccountRequest.objects.select_related('department', 'processed_by')
    if status:
        qs = qs.filter(status=status)
    return qs


def get_account_request_by_id(request_id: int) -> UserAccountRequest:
    return UserAccountRequest.objects.select_related('department', 'processed_by').get(pk=request_id)


def get_account_history_for_user(user: User):
    """Return full account-change history for a user."""
    return (
        UserAccountHistory.objects
        .filter(user=user)
        .select_related('performed_by')
    )


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT LOG SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def get_audit_logs(
    user: User | None = None,
    module: str | None = None,
    action: str | None = None,
    limit: int = 100,
):
    """Return audit log entries with optional filters."""
    qs = AuditLog.objects.select_related('user')
    if user:
        qs = qs.filter(user=user)
    if module:
        qs = qs.filter(module=module)
    if action:
        qs = qs.filter(action=action)
    return qs[:limit]


def get_audit_log_by_id(log_id: int) -> AuditLog:
    return AuditLog.objects.select_related('user').get(pk=log_id)


def get_login_history(user: User | None = None, limit: int = 50):
    """Return login history, optionally filtered to a specific user."""
    qs = LoginHistory.objects.select_related('user')
    if user:
        qs = qs.filter(user=user)
    return qs[:limit]


# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM CONFIGURATION SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def get_all_system_configs(module: str | None = None):
    """Return SystemConfiguration entries, optionally scoped to a module."""
    qs = SystemConfiguration.objects.select_related('updated_by')
    if module:
        qs = qs.filter(module=module)
    return qs


def get_system_config_by_key(key: str) -> SystemConfiguration:
    return SystemConfiguration.objects.get(key=key)


def get_all_module_configs():
    return ModuleConfiguration.objects.all()


def get_module_config(module_name: str) -> ModuleConfiguration:
    return ModuleConfiguration.objects.get(module_name=module_name)


# ──────────────────────────────────────────────────────────────────────────────
# NOTIFICATION SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def get_notification_templates(active_only: bool = True):
    qs = NotificationTemplate.objects.all()
    if active_only:
        qs = qs.filter(is_active=True)
    return qs


def get_notification_template_by_id(template_id: int) -> NotificationTemplate:
    return NotificationTemplate.objects.get(pk=template_id)


def get_user_notification_preferences(user: User) -> UserNotificationPreference:
    return UserNotificationPreference.objects.get(user=user)


# ──────────────────────────────────────────────────────────────────────────────
# SCHEDULED TASK SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def get_all_scheduled_tasks(status: str | None = None):
    qs = ScheduledTask.objects.all()
    if status:
        qs = qs.filter(status=status)
    return qs


def get_scheduled_task_by_id(task_id: int) -> ScheduledTask:
    return ScheduledTask.objects.get(pk=task_id)


def get_task_execution_logs(task: ScheduledTask, limit: int = 50):
    return TaskExecutionLog.objects.filter(task=task)[:limit]


# ──────────────────────────────────────────────────────────────────────────────
# API KEY SELECTORS
# ──────────────────────────────────────────────────────────────────────────────

def get_api_keys(user: User | None = None, active_only: bool = True):
    qs = APIKey.objects.select_related('user')
    if active_only:
        qs = qs.filter(is_active=True)
    if user:
        qs = qs.filter(user=user)
    return qs


def get_api_key_by_id(key_id: int) -> APIKey:
    return APIKey.objects.select_related('user').get(pk=key_id)


def get_api_key_by_key(key: str) -> APIKey:
    return APIKey.objects.select_related('user').get(key=key)


def get_api_access_logs(api_key: APIKey | None = None, limit: int = 100):
    qs = APIAccessLog.objects.select_related('api_key')
    if api_key:
        qs = qs.filter(api_key=api_key)
    return qs[:limit]
