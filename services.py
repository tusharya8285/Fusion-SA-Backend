"""
System Administration Module - services.py
All business logic, write/update/delete operations, and custom exceptions.
No .objects usage — import from selectors.py for any reads needed here.
"""

import json
import secrets
from datetime import date

from django.contrib.auth.models import User
from django.utils import timezone

from applications.globals.models import DepartmentInfo, Designation

from .models import (
    AuditActionType,
    AccountActionType,
    AccountRequestStatus,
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
    ScheduledTaskStatus,
    TaskExecutionLog,
    APIKey,
    APIAccessLog,
)
from .selectors import (
    get_role_by_id,
    get_account_request_by_id,
    get_system_config_by_key,
    get_module_config,
    get_user_notification_preferences,
    get_scheduled_task_by_id,
    get_api_key_by_id,
)


# ──────────────────────────────────────────────────────────────────────────────
# CUSTOM EXCEPTIONS
# ──────────────────────────────────────────────────────────────────────────────

class SystemAdminError(Exception):
    """Base exception for the System Administration module."""


class RoleNotFoundError(SystemAdminError):
    """Raised when a requested Role does not exist."""


class UserRoleAlreadyAssignedError(SystemAdminError):
    """Raised when attempting to assign a role that is already active for a user."""


class AccountRequestNotFoundError(SystemAdminError):
    """Raised when a UserAccountRequest cannot be found."""


class AccountRequestAlreadyProcessedError(SystemAdminError):
    """Raised when trying to process an already-processed account request."""


class ConfigurationNotFoundError(SystemAdminError):
    """Raised when a SystemConfiguration key does not exist."""


class ConfigurationNotEditableError(SystemAdminError):
    """Raised when attempting to modify a read-only configuration."""


class APIKeyNotFoundError(SystemAdminError):
    """Raised when an APIKey cannot be found."""


class InvalidModulePermissionError(SystemAdminError):
    """Raised when an invalid module/permission combination is specified."""


class ScheduledTaskNotFoundError(SystemAdminError):
    """Raised when a ScheduledTask cannot be found."""


# ──────────────────────────────────────────────────────────────────────────────
# ROLE SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def create_role(
    name: str,
    description: str = '',
    designation: Designation | None = None,
    allowed_modules: list | None = None,
) -> Role:
    """Create a new Role."""
    role = Role.objects.create(
        name=name,
        description=description,
        designation=designation,
        allowed_modules=json.dumps(allowed_modules or []),
    )
    return role


def update_role(role_id: int, **fields) -> Role:
    """
    Update an existing Role.
    Accepted fields: name, description, designation, allowed_modules, is_active.
    """
    try:
        role = get_role_by_id(role_id)
    except Role.DoesNotExist:
        raise RoleNotFoundError(f'Role with id={role_id} not found.')

    if 'allowed_modules' in fields and isinstance(fields['allowed_modules'], list):
        fields['allowed_modules'] = json.dumps(fields['allowed_modules'])

    for attr, value in fields.items():
        setattr(role, attr, value)

    role.save()
    return role


def deactivate_role(role_id: int) -> Role:
    """Mark a Role as inactive."""
    return update_role(role_id, is_active=False)


def assign_module_permission_to_role(role_id: int, module_name: str, permission_type: str) -> RoleModulePermission:
    """Grant a module permission to a role, creating ModulePermission if necessary."""
    try:
        role = get_role_by_id(role_id)
    except Role.DoesNotExist:
        raise RoleNotFoundError(f'Role with id={role_id} not found.')

    module_perm, _ = ModulePermission.objects.get_or_create(
        module_name=module_name,
        permission_type=permission_type,
    )
    rmp, _ = RoleModulePermission.objects.get_or_create(
        role=role,
        module_permission=module_perm,
    )
    return rmp


def revoke_module_permission_from_role(role_id: int, module_name: str, permission_type: str) -> None:
    """Remove a module permission from a role."""
    try:
        role = get_role_by_id(role_id)
    except Role.DoesNotExist:
        raise RoleNotFoundError(f'Role with id={role_id} not found.')

    RoleModulePermission.objects.filter(
        role=role,
        module_permission__module_name=module_name,
        module_permission__permission_type=permission_type,
    ).delete()


# ──────────────────────────────────────────────────────────────────────────────
# USER ROLE ASSIGNMENT SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def assign_role_to_user(
    user: User,
    role_id: int,
    assigned_by: User,
    department: DepartmentInfo | None = None,
    valid_from: date | None = None,
    valid_until: date | None = None,
) -> UserRole:
    """Assign a Role to a User."""
    try:
        role = get_role_by_id(role_id)
    except Role.DoesNotExist:
        raise RoleNotFoundError(f'Role with id={role_id} not found.')

    if UserRole.objects.filter(user=user, role=role, department=department, is_active=True).exists():
        raise UserRoleAlreadyAssignedError(
            f'User {user.username} already has role {role.name} in this department.'
        )

    return UserRole.objects.create(
        user=user,
        role=role,
        department=department,
        assigned_by=assigned_by,
        valid_from=valid_from,
        valid_until=valid_until,
        is_active=True,
    )


def revoke_role_from_user(user_role_id: int) -> None:
    """Deactivate a UserRole assignment."""
    UserRole.objects.filter(pk=user_role_id).update(is_active=False)


# ──────────────────────────────────────────────────────────────────────────────
# USER ACCOUNT REQUEST SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def create_account_request(
    requested_username: str,
    requested_email: str,
    requested_user_type: str,
    first_name: str,
    last_name: str,
    reason: str,
    department: DepartmentInfo | None = None,
) -> UserAccountRequest:
    """Submit a new account request."""
    return UserAccountRequest.objects.create(
        requested_username=requested_username,
        requested_email=requested_email,
        requested_user_type=requested_user_type,
        first_name=first_name,
        last_name=last_name,
        reason=reason,
        department=department,
    )


def process_account_request(
    request_id: int,
    processed_by: User,
    approved: bool,
    remarks: str = '',
) -> UserAccountRequest:
    """Approve or reject a pending account request."""
    try:
        account_request = get_account_request_by_id(request_id)
    except UserAccountRequest.DoesNotExist:
        raise AccountRequestNotFoundError(f'Account request id={request_id} not found.')

    if account_request.status != AccountRequestStatus.PENDING:
        raise AccountRequestAlreadyProcessedError(
            f'Account request id={request_id} has already been {account_request.status}.'
        )

    account_request.status = AccountRequestStatus.APPROVED if approved else AccountRequestStatus.REJECTED
    account_request.processed_by = processed_by
    account_request.processed_at = timezone.now()
    account_request.remarks = remarks
    account_request.save(update_fields=['status', 'processed_by', 'processed_at', 'remarks'])
    return account_request


# ──────────────────────────────────────────────────────────────────────────────
# USER ACCOUNT HISTORY SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def record_account_action(
    user: User,
    action: str,
    performed_by: User,
    details: dict | None = None,
    ip_address: str | None = None,
) -> UserAccountHistory:
    """Record a change to a user account."""
    return UserAccountHistory.objects.create(
        user=user,
        action=action,
        performed_by=performed_by,
        details=json.dumps(details or {}),
        ip_address=ip_address,
    )


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT LOG SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def log_audit_action(
    user: User,
    action: str,
    module: str,
    description: str,
    model_name: str = '',
    object_id=None,
    old_values: dict | None = None,
    new_values: dict | None = None,
    request=None,
) -> AuditLog:
    """Create a system-wide audit log entry."""
    return AuditLog.objects.create(
        user=user,
        action=action,
        module=module,
        model_name=model_name,
        object_id=str(object_id) if object_id else '',
        description=description,
        old_values=json.dumps(old_values) if old_values else '',
        new_values=json.dumps(new_values) if new_values else '',
        ip_address=request.META.get('REMOTE_ADDR') if request else None,
        user_agent=(request.META.get('HTTP_USER_AGENT', '')[:500] if request else ''),
    )


def record_login(
    user: User,
    login_time,
    ip_address: str | None = None,
    user_agent: str = '',
    device_type: str = '',
    session_key: str = '',
    successful: bool = True,
    failure_reason: str = '',
) -> LoginHistory:
    """Record a login attempt."""
    return LoginHistory.objects.create(
        user=user,
        login_time=login_time,
        ip_address=ip_address,
        user_agent=user_agent,
        device_type=device_type,
        session_key=session_key,
        successful=successful,
        failure_reason=failure_reason,
    )


def record_logout(session_key: str) -> None:
    """Stamp the logout time on the matching LoginHistory record."""
    LoginHistory.objects.filter(
        session_key=session_key,
        logout_time__isnull=True,
    ).update(logout_time=timezone.now())


# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM CONFIGURATION SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def update_system_config(key: str, value: str, updated_by: User) -> SystemConfiguration:
    """Update the value of an editable configuration key."""
    try:
        config = get_system_config_by_key(key)
    except SystemConfiguration.DoesNotExist:
        raise ConfigurationNotFoundError(f'Configuration key "{key}" not found.')

    if not config.is_editable:
        raise ConfigurationNotEditableError(f'Configuration key "{key}" is read-only.')

    config.value = value
    config.updated_by = updated_by
    config.save(update_fields=['value', 'updated_by', 'updated_at'])
    return config


def create_system_config(
    key: str,
    value: str,
    config_type: str,
    updated_by: User,
    description: str = '',
    module: str = '',
    is_editable: bool = True,
) -> SystemConfiguration:
    """Create a new system-wide configuration entry."""
    return SystemConfiguration.objects.create(
        key=key,
        value=value,
        config_type=config_type,
        description=description,
        module=module,
        is_editable=is_editable,
        updated_by=updated_by,
    )


def update_module_config(
    module_name: str,
    is_enabled: bool | None = None,
    maintenance_mode: bool | None = None,
    maintenance_message: str | None = None,
    allowed_user_types: list | None = None,
    custom_settings: dict | None = None,
) -> ModuleConfiguration:
    """Update (or create) a ModuleConfiguration entry."""
    config, _ = ModuleConfiguration.objects.get_or_create(module_name=module_name)

    if is_enabled is not None:
        config.is_enabled = is_enabled
    if maintenance_mode is not None:
        config.maintenance_mode = maintenance_mode
    if maintenance_message is not None:
        config.maintenance_message = maintenance_message
    if allowed_user_types is not None:
        config.allowed_user_types = json.dumps(allowed_user_types)
    if custom_settings is not None:
        config.custom_settings = json.dumps(custom_settings)

    config.save()
    return config


# ──────────────────────────────────────────────────────────────────────────────
# NOTIFICATION SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def create_notification_template(
    name: str,
    template_type: str,
    module: str,
    body: str,
    subject: str = '',
    variables: list | None = None,
) -> NotificationTemplate:
    """Create a new notification template."""
    return NotificationTemplate.objects.create(
        name=name,
        template_type=template_type,
        module=module,
        subject=subject,
        body=body,
        variables=json.dumps(variables or []),
    )


def update_user_notification_preferences(
    user: User,
    email_notifications: bool | None = None,
    sms_notifications: bool | None = None,
    push_notifications: bool | None = None,
    module_preferences: dict | None = None,
) -> UserNotificationPreference:
    """Create or update a user's notification preferences."""
    pref, _ = UserNotificationPreference.objects.get_or_create(user=user)

    if email_notifications is not None:
        pref.email_notifications = email_notifications
    if sms_notifications is not None:
        pref.sms_notifications = sms_notifications
    if push_notifications is not None:
        pref.push_notifications = push_notifications
    if module_preferences is not None:
        pref.module_preferences = json.dumps(module_preferences)

    pref.save()
    return pref


# ──────────────────────────────────────────────────────────────────────────────
# SCHEDULED TASK SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def create_scheduled_task(
    name: str,
    task_function: str,
    schedule: str,
    description: str = '',
) -> ScheduledTask:
    """Register a new scheduled task."""
    return ScheduledTask.objects.create(
        name=name,
        task_function=task_function,
        schedule=schedule,
        description=description,
    )


def update_task_status(task_id: int, status: str) -> ScheduledTask:
    """Change the status of a ScheduledTask (ACTIVE / PAUSED / DISABLED)."""
    try:
        task = get_scheduled_task_by_id(task_id)
    except ScheduledTask.DoesNotExist:
        raise ScheduledTaskNotFoundError(f'ScheduledTask id={task_id} not found.')

    task.status = status
    task.save(update_fields=['status'])
    return task


def log_task_execution(
    task_id: int,
    started_at,
    ended_at=None,
    status: str = 'SUCCESS',
    output: str = '',
    error: str = '',
) -> TaskExecutionLog:
    """Persist the result of a task run."""
    try:
        task = get_scheduled_task_by_id(task_id)
    except ScheduledTask.DoesNotExist:
        raise ScheduledTaskNotFoundError(f'ScheduledTask id={task_id} not found.')

    task.last_run = started_at
    task.last_status = status
    task.last_error = error
    task.save(update_fields=['last_run', 'last_status', 'last_error'])

    return TaskExecutionLog.objects.create(
        task=task,
        started_at=started_at,
        ended_at=ended_at,
        status=status,
        output=output,
        error=error,
    )


# ──────────────────────────────────────────────────────────────────────────────
# API KEY SERVICES
# ──────────────────────────────────────────────────────────────────────────────

def generate_api_key(
    name: str,
    user: User,
    allowed_modules: list | None = None,
    rate_limit: int = 1000,
    expires_at=None,
) -> APIKey:
    """Create a new API key with a cryptographically random token."""
    raw_key = secrets.token_hex(32)
    return APIKey.objects.create(
        name=name,
        key=raw_key,
        user=user,
        allowed_modules=json.dumps(allowed_modules or []),
        rate_limit=rate_limit,
        expires_at=expires_at,
    )


def revoke_api_key(key_id: int) -> APIKey:
    """Deactivate an API key."""
    try:
        api_key = get_api_key_by_id(key_id)
    except APIKey.DoesNotExist:
        raise APIKeyNotFoundError(f'APIKey id={key_id} not found.')

    api_key.is_active = False
    api_key.save(update_fields=['is_active'])
    return api_key


def log_api_access(
    api_key: APIKey,
    endpoint: str,
    method: str,
    response_code: int,
    ip_address: str | None = None,
    request_data: str = '',
) -> APIAccessLog:
    """Record a single API request against an APIKey."""
    api_key.last_used = timezone.now()
    api_key.save(update_fields=['last_used'])

    return APIAccessLog.objects.create(
        api_key=api_key,
        endpoint=endpoint,
        method=method,
        response_code=response_code,
        ip_address=ip_address,
        request_data=request_data,
    )
