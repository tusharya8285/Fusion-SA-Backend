"""
System Administration Module - models.py
All database schemas, constants (TextChoices / IntegerChoices).
"""

from django.db import models
from django.contrib.auth.models import User, Permission
from applications.globals.models import ExtraInfo, Designation, DepartmentInfo


# ──────────────────────────────────────────────────────────────────────────────
# CHOICES  (TextChoices / IntegerChoices)
# ──────────────────────────────────────────────────────────────────────────────

class UserTypeChoices(models.TextChoices):
    STUDENT = 'student', 'Student'
    FACULTY = 'faculty', 'Faculty'
    STAFF   = 'staff',   'Staff'


class AccountRequestStatus(models.TextChoices):
    PENDING  = 'PENDING',  'Pending'
    APPROVED = 'APPROVED', 'Approved'
    REJECTED = 'REJECTED', 'Rejected'


class AccountActionType(models.TextChoices):
    CREATED          = 'CREATED',          'Created'
    UPDATED          = 'UPDATED',          'Updated'
    ACTIVATED        = 'ACTIVATED',        'Activated'
    DEACTIVATED      = 'DEACTIVATED',      'Deactivated'
    PASSWORD_RESET   = 'PASSWORD_RESET',   'Password Reset'
    ROLE_CHANGED     = 'ROLE_CHANGED',     'Role Changed'
    DELETED          = 'DELETED',          'Deleted'


class AuditActionType(models.TextChoices):
    LOGIN   = 'LOGIN',   'Login'
    LOGOUT  = 'LOGOUT',  'Logout'
    CREATE  = 'CREATE',  'Create'
    READ    = 'READ',    'Read'
    UPDATE  = 'UPDATE',  'Update'
    DELETE  = 'DELETE',  'Delete'
    EXPORT  = 'EXPORT',  'Export'
    IMPORT  = 'IMPORT',  'Import'
    APPROVE = 'APPROVE', 'Approve'
    REJECT  = 'REJECT',  'Reject'


class ModulePermissionType(models.TextChoices):
    VIEW    = 'VIEW',    'View'
    CREATE  = 'CREATE',  'Create'
    EDIT    = 'EDIT',    'Edit'
    DELETE  = 'DELETE',  'Delete'
    APPROVE = 'APPROVE', 'Approve'
    ADMIN   = 'ADMIN',   'Admin'


class ConfigType(models.TextChoices):
    STRING  = 'STRING',  'String'
    INTEGER = 'INTEGER', 'Integer'
    BOOLEAN = 'BOOLEAN', 'Boolean'
    JSON    = 'JSON',    'JSON'


class NotificationTemplateType(models.TextChoices):
    EMAIL = 'EMAIL', 'Email'
    SMS   = 'SMS',   'SMS'
    PUSH  = 'PUSH',  'Push Notification'


class ScheduledTaskStatus(models.TextChoices):
    ACTIVE   = 'ACTIVE',   'Active'
    PAUSED   = 'PAUSED',   'Paused'
    DISABLED = 'DISABLED', 'Disabled'


# ──────────────────────────────────────────────────────────────────────────────
# ROLE & PERMISSION
# ──────────────────────────────────────────────────────────────────────────────

class Role(models.Model):
    """Custom roles beyond Django groups."""

    name        = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    # Link to globals Designation
    designation = models.ForeignKey(
        Designation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='roles',
    )

    # Stored as JSON list of module names
    allowed_modules = models.TextField(blank=True)

    permissions = models.ManyToManyField(Permission, blank=True)

    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class UserRole(models.Model):
    """Maps a User to a Role, optionally scoped to a Department."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='custom_roles',
    )
    role = models.ForeignKey(Role, on_delete=models.CASCADE)

    department = models.ForeignKey(
        DepartmentInfo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='role_assignments_made',
    )

    valid_from  = models.DateField(null=True, blank=True)
    valid_until = models.DateField(null=True, blank=True)
    is_active   = models.BooleanField(default=True)

    class Meta:
        unique_together = ['user', 'role', 'department']
        ordering = ['-assigned_at']

    def __str__(self):
        return f'{self.user.username} → {self.role.name}'


# ──────────────────────────────────────────────────────────────────────────────
# MODULE ACCESS
# ──────────────────────────────────────────────────────────────────────────────

class ModulePermission(models.Model):
    """Module-level permission definitions."""

    module_name     = models.CharField(max_length=100)
    permission_type = models.CharField(
        max_length=20,
        choices=ModulePermissionType.choices,
    )
    description = models.TextField(blank=True)

    class Meta:
        unique_together = ['module_name', 'permission_type']
        ordering = ['module_name', 'permission_type']

    def __str__(self):
        return f'{self.module_name} — {self.permission_type}'


class RoleModulePermission(models.Model):
    """Junction table: Role ↔ ModulePermission."""

    role              = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='module_permissions',
    )
    module_permission = models.ForeignKey(
        ModulePermission,
        on_delete=models.CASCADE,
    )

    class Meta:
        unique_together = ['role', 'module_permission']

    def __str__(self):
        return f'{self.role.name} | {self.module_permission}'


# ──────────────────────────────────────────────────────────────────────────────
# USER MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

class UserAccountRequest(models.Model):
    """Requests for new user accounts."""

    requested_username  = models.CharField(max_length=150)
    requested_email     = models.EmailField()
    requested_user_type = models.CharField(
        max_length=20,
        choices=UserTypeChoices.choices,
    )
    first_name = models.CharField(max_length=150)
    last_name  = models.CharField(max_length=150)

    department = models.ForeignKey(
        DepartmentInfo,
        on_delete=models.SET_NULL,
        null=True,
    )

    reason               = models.TextField()
    supporting_documents = models.FileField(
        upload_to='admin/account_requests/',
        blank=True,
    )

    status = models.CharField(
        max_length=20,
        choices=AccountRequestStatus.choices,
        default=AccountRequestStatus.PENDING,
    )

    requested_at = models.DateTimeField(auto_now_add=True)
    processed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='processed_account_requests',
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    remarks      = models.TextField(blank=True)

    class Meta:
        ordering = ['-requested_at']

    def __str__(self):
        return f'{self.requested_username} ({self.status})'


class UserAccountHistory(models.Model):
    """Tracks every change made to a user account."""

    user   = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='account_history',
    )
    action = models.CharField(
        max_length=20,
        choices=AccountActionType.choices,
    )

    # JSON-serialised details
    details = models.TextField(blank=True)

    performed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='admin_actions',
    )
    performed_at = models.DateTimeField(auto_now_add=True)
    ip_address   = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-performed_at']

    def __str__(self):
        return f'{self.user.username} — {self.action} at {self.performed_at}'


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT LOGGING
# ──────────────────────────────────────────────────────────────────────────────

class AuditLog(models.Model):
    """System-wide audit trail."""

    user   = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='audit_logs',
    )
    action = models.CharField(
        max_length=20,
        choices=AuditActionType.choices,
    )

    module     = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100, blank=True)
    object_id  = models.CharField(max_length=100, blank=True)

    description = models.TextField()
    old_values  = models.TextField(blank=True)  # JSON
    new_values  = models.TextField(blank=True)  # JSON

    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['module', 'timestamp']),
        ]

    def __str__(self):
        return f'{self.action} by {self.user} on {self.module} at {self.timestamp}'


class LoginHistory(models.Model):
    """Records every login attempt."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='login_history',
    )

    login_time  = models.DateTimeField()
    logout_time = models.DateTimeField(null=True, blank=True)

    ip_address   = models.GenericIPAddressField(null=True, blank=True)
    user_agent   = models.TextField(blank=True)
    device_type  = models.CharField(max_length=50, blank=True)
    session_key  = models.CharField(max_length=100, blank=True)

    successful     = models.BooleanField(default=True)
    failure_reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ['-login_time']

    def __str__(self):
        return f'{self.user.username} login at {self.login_time}'


# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

class SystemConfiguration(models.Model):
    """System-wide key-value configuration store."""

    key         = models.CharField(max_length=100, unique=True)
    value       = models.TextField()
    config_type = models.CharField(
        max_length=20,
        choices=ConfigType.choices,
        default=ConfigType.STRING,
    )

    description = models.TextField(blank=True)
    module      = models.CharField(max_length=100, blank=True)

    is_editable = models.BooleanField(default=True)
    updated_at  = models.DateTimeField(auto_now=True)
    updated_by  = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='config_updates',
    )

    class Meta:
        ordering = ['module', 'key']

    def __str__(self):
        return f'{self.key} = {self.value}'


class ModuleConfiguration(models.Model):
    """Per-module enable/disable and custom settings."""

    module_name          = models.CharField(max_length=100, unique=True)
    is_enabled           = models.BooleanField(default=True)
    maintenance_mode     = models.BooleanField(default=False)
    maintenance_message  = models.TextField(blank=True)

    # JSON list of user-type strings
    allowed_user_types = models.TextField(blank=True)

    # Arbitrary JSON key-value overrides
    custom_settings = models.TextField(blank=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['module_name']

    def __str__(self):
        return f'{self.module_name} (enabled={self.is_enabled})'


# ──────────────────────────────────────────────────────────────────────────────
# NOTIFICATION SETTINGS
# ──────────────────────────────────────────────────────────────────────────────

class NotificationTemplate(models.Model):
    """Reusable email/SMS/push templates."""

    name          = models.CharField(max_length=100, unique=True)
    template_type = models.CharField(
        max_length=20,
        choices=NotificationTemplateType.choices,
    )
    module  = models.CharField(max_length=100)
    subject = models.CharField(max_length=300, blank=True)
    body    = models.TextField()

    # JSON list of variable names expected in the template
    variables = models.TextField(blank=True)

    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['module', 'name']

    def __str__(self):
        return f'{self.name} ({self.template_type})'


class UserNotificationPreference(models.Model):
    """Per-user notification channel preferences."""

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='notification_preferences',
    )

    email_notifications = models.BooleanField(default=True)
    sms_notifications   = models.BooleanField(default=False)
    push_notifications  = models.BooleanField(default=True)

    # JSON dict: {module_name: {email: bool, sms: bool, push: bool}}
    module_preferences = models.TextField(blank=True)

    def __str__(self):
        return f'Notification prefs for {self.user.username}'


# ──────────────────────────────────────────────────────────────────────────────
# SCHEDULED TASKS
# ──────────────────────────────────────────────────────────────────────────────

class ScheduledTask(models.Model):
    """Cron-style background tasks managed through the admin."""

    name          = models.CharField(max_length=100)
    description   = models.TextField(blank=True)
    task_function = models.CharField(max_length=200)   # dotted Python path
    schedule      = models.CharField(max_length=100)   # cron expression

    status = models.CharField(
        max_length=20,
        choices=ScheduledTaskStatus.choices,
        default=ScheduledTaskStatus.ACTIVE,
    )

    last_run   = models.DateTimeField(null=True, blank=True)
    next_run   = models.DateTimeField(null=True, blank=True)
    last_status = models.CharField(max_length=50, blank=True)
    last_error  = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.status})'


class TaskExecutionLog(models.Model):
    """Execution history for each ScheduledTask run."""

    task = models.ForeignKey(
        ScheduledTask,
        on_delete=models.CASCADE,
        related_name='execution_logs',
    )

    started_at = models.DateTimeField()
    ended_at   = models.DateTimeField(null=True, blank=True)
    status     = models.CharField(max_length=50)
    output     = models.TextField(blank=True)
    error      = models.TextField(blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.task.name} run at {self.started_at} — {self.status}'


# ──────────────────────────────────────────────────────────────────────────────
# API MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

class APIKey(models.Model):
    """API keys issued to external integrations."""

    name = models.CharField(max_length=100)
    key  = models.CharField(max_length=100, unique=True)

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='api_keys',
    )

    # JSON list of module names this key may access
    allowed_modules = models.TextField(blank=True)
    rate_limit      = models.IntegerField(default=1000)  # requests / hour

    is_active  = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    last_used  = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} (user={self.user.username})'


class APIAccessLog(models.Model):
    """Per-request log for API key usage."""

    api_key = models.ForeignKey(
        APIKey,
        on_delete=models.SET_NULL,
        null=True,
        related_name='access_logs',
    )

    endpoint      = models.CharField(max_length=500)
    method        = models.CharField(max_length=10)
    request_data  = models.TextField(blank=True)
    response_code = models.IntegerField()
    ip_address    = models.GenericIPAddressField(null=True, blank=True)
    timestamp     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.method} {self.endpoint} → {self.response_code}'
