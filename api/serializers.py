"""
System Administration Module - api/serializers.py
DRF serializers and field-level validation.
No business logic or database queries here.
"""

import json

from django.contrib.auth.models import User
from rest_framework import serializers

from ..models import (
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
    UserTypeChoices,
    AccountRequestStatus,
    ModulePermissionType,
    ConfigType,
    NotificationTemplateType,
    ScheduledTaskStatus,
)


# ──────────────────────────────────────────────────────────────────────────────
# HELPER
# ──────────────────────────────────────────────────────────────────────────────

def _validate_json_field(value: str, field_name: str) -> str:
    """Validate that a TextField contains valid JSON."""
    if value:
        try:
            json.loads(value)
        except (json.JSONDecodeError, ValueError):
            raise serializers.ValidationError(
                {field_name: 'Must be valid JSON.'}
            )
    return value


# ──────────────────────────────────────────────────────────────────────────────
# USER
# ──────────────────────────────────────────────────────────────────────────────

class UserBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']
        read_only_fields = fields


# ──────────────────────────────────────────────────────────────────────────────
# ROLE & PERMISSION
# ──────────────────────────────────────────────────────────────────────────────

class ModulePermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ModulePermission
        fields = ['id', 'module_name', 'permission_type', 'description']

    def validate_permission_type(self, value: str) -> str:
        valid = [c[0] for c in ModulePermissionType.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Must be one of: {", ".join(valid)}.'
            )
        return value

    def validate_module_name(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError('Module name cannot be blank.')
        return value.strip()


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Role
        fields = [
            'id', 'name', 'description', 'designation',
            'allowed_modules', 'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def validate_allowed_modules(self, value: str) -> str:
        return _validate_json_field(value, 'allowed_modules')

    def validate_name(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError('Role name cannot be blank.')
        return value.strip()


class RoleModulePermissionSerializer(serializers.ModelSerializer):
    module_permission_detail = ModulePermissionSerializer(
        source='module_permission', read_only=True
    )

    class Meta:
        model  = RoleModulePermission
        fields = ['id', 'role', 'module_permission', 'module_permission_detail']
        read_only_fields = ['id']


class UserRoleSerializer(serializers.ModelSerializer):
    role_detail = RoleSerializer(source='role', read_only=True)
    user_detail = UserBriefSerializer(source='user', read_only=True)

    class Meta:
        model  = UserRole
        fields = [
            'id', 'user', 'user_detail', 'role', 'role_detail',
            'department', 'assigned_at', 'assigned_by',
            'valid_from', 'valid_until', 'is_active',
        ]
        read_only_fields = ['id', 'assigned_at']

    def validate(self, attrs):
        valid_from  = attrs.get('valid_from')
        valid_until = attrs.get('valid_until')
        if valid_from and valid_until and valid_from > valid_until:
            raise serializers.ValidationError(
                'valid_from must be before or equal to valid_until.'
            )
        return attrs


# ──────────────────────────────────────────────────────────────────────────────
# USER MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

class UserAccountRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model  = UserAccountRequest
        fields = [
            'id', 'requested_username', 'requested_email', 'requested_user_type',
            'first_name', 'last_name', 'department', 'reason',
            'supporting_documents', 'status', 'requested_at',
            'processed_by', 'processed_at', 'remarks',
        ]
        read_only_fields = ['id', 'status', 'requested_at', 'processed_by', 'processed_at']

    def validate_requested_user_type(self, value: str) -> str:
        valid = [c[0] for c in UserTypeChoices.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'User type must be one of: {", ".join(valid)}.'
            )
        return value

    def validate_requested_username(self, value: str) -> str:
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError('Username is already taken.')
        return value

    def validate_requested_email(self, value: str) -> str:
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('A user with this email already exists.')
        return value

    def validate_reason(self, value: str) -> str:
        if len(value.strip()) < 20:
            raise serializers.ValidationError(
                'Please provide a reason of at least 20 characters.'
            )
        return value.strip()


class AccountRequestProcessSerializer(serializers.Serializer):
    """Used when an admin approves or rejects an account request."""
    approved = serializers.BooleanField()
    remarks  = serializers.CharField(required=False, allow_blank=True, default='')


class UserAccountHistorySerializer(serializers.ModelSerializer):
    performed_by_detail = UserBriefSerializer(source='performed_by', read_only=True)

    class Meta:
        model  = UserAccountHistory
        fields = [
            'id', 'user', 'action', 'details',
            'performed_by', 'performed_by_detail', 'performed_at', 'ip_address',
        ]
        read_only_fields = fields


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT LOGGING
# ──────────────────────────────────────────────────────────────────────────────

class AuditLogSerializer(serializers.ModelSerializer):
    user_detail = UserBriefSerializer(source='user', read_only=True)

    class Meta:
        model  = AuditLog
        fields = [
            'id', 'user', 'user_detail', 'action', 'module',
            'model_name', 'object_id', 'description',
            'old_values', 'new_values', 'ip_address', 'user_agent', 'timestamp',
        ]
        read_only_fields = fields


class LoginHistorySerializer(serializers.ModelSerializer):
    user_detail = UserBriefSerializer(source='user', read_only=True)

    class Meta:
        model  = LoginHistory
        fields = [
            'id', 'user', 'user_detail', 'login_time', 'logout_time',
            'ip_address', 'user_agent', 'device_type',
            'session_key', 'successful', 'failure_reason',
        ]
        read_only_fields = fields


# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

class SystemConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model  = SystemConfiguration
        fields = [
            'id', 'key', 'value', 'config_type',
            'description', 'module', 'is_editable', 'updated_at', 'updated_by',
        ]
        read_only_fields = ['id', 'key', 'is_editable', 'updated_at']

    def validate_config_type(self, value: str) -> str:
        valid = [c[0] for c in ConfigType.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Must be one of: {", ".join(valid)}.'
            )
        return value

    def validate_value(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError('Config value cannot be blank.')
        return value


class ModuleConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ModuleConfiguration
        fields = [
            'id', 'module_name', 'is_enabled', 'maintenance_mode',
            'maintenance_message', 'allowed_user_types', 'custom_settings', 'updated_at',
        ]
        read_only_fields = ['id', 'updated_at']

    def validate_allowed_user_types(self, value: str) -> str:
        return _validate_json_field(value, 'allowed_user_types')

    def validate_custom_settings(self, value: str) -> str:
        return _validate_json_field(value, 'custom_settings')

    def validate_module_name(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError('Module name cannot be blank.')
        return value.strip()


# ──────────────────────────────────────────────────────────────────────────────
# NOTIFICATION
# ──────────────────────────────────────────────────────────────────────────────

class NotificationTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = NotificationTemplate
        fields = [
            'id', 'name', 'template_type', 'module',
            'subject', 'body', 'variables', 'is_active',
        ]
        read_only_fields = ['id']

    def validate_template_type(self, value: str) -> str:
        valid = [c[0] for c in NotificationTemplateType.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Must be one of: {", ".join(valid)}.'
            )
        return value

    def validate_body(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError('Template body cannot be empty.')
        return value

    def validate_variables(self, value: str) -> str:
        return _validate_json_field(value, 'variables')


class UserNotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model  = UserNotificationPreference
        fields = [
            'id', 'user', 'email_notifications',
            'sms_notifications', 'push_notifications', 'module_preferences',
        ]
        read_only_fields = ['id', 'user']

    def validate_module_preferences(self, value: str) -> str:
        return _validate_json_field(value, 'module_preferences')


# ──────────────────────────────────────────────────────────────────────────────
# SCHEDULED TASKS
# ──────────────────────────────────────────────────────────────────────────────

class ScheduledTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ScheduledTask
        fields = [
            'id', 'name', 'description', 'task_function', 'schedule',
            'status', 'last_run', 'next_run', 'last_status', 'last_error',
        ]
        read_only_fields = ['id', 'last_run', 'next_run', 'last_status', 'last_error']

    def validate_status(self, value: str) -> str:
        valid = [c[0] for c in ScheduledTaskStatus.choices]
        if value not in valid:
            raise serializers.ValidationError(
                f'Must be one of: {", ".join(valid)}.'
            )
        return value

    def validate_task_function(self, value: str) -> str:
        if '.' not in value:
            raise serializers.ValidationError(
                'task_function must be a dotted Python path (e.g., myapp.tasks.my_task).'
            )
        return value


class TaskExecutionLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = TaskExecutionLog
        fields = ['id', 'task', 'started_at', 'ended_at', 'status', 'output', 'error']
        read_only_fields = fields


# ──────────────────────────────────────────────────────────────────────────────
# API MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

class APIKeySerializer(serializers.ModelSerializer):
    """
    The raw `key` token is write-once and is only shown immediately after creation.
    On subsequent reads it is hidden for security.
    """
    user_detail = UserBriefSerializer(source='user', read_only=True)

    class Meta:
        model  = APIKey
        fields = [
            'id', 'name', 'key', 'user', 'user_detail',
            'allowed_modules', 'rate_limit',
            'is_active', 'created_at', 'expires_at', 'last_used',
        ]
        read_only_fields = ['id', 'key', 'created_at', 'last_used']
        extra_kwargs = {'key': {'write_only': False}}

    def validate_allowed_modules(self, value: str) -> str:
        return _validate_json_field(value, 'allowed_modules')

    def validate_rate_limit(self, value: int) -> int:
        if value < 1:
            raise serializers.ValidationError('Rate limit must be at least 1 request per hour.')
        return value

    def to_representation(self, instance):
        """Hide the key after creation."""
        data = super().to_representation(instance)
        request = self.context.get('request')
        # Only expose the key during initial creation (POST response)
        if request and request.method != 'POST':
            data['key'] = '***HIDDEN***'
        return data


class APIKeyCreateSerializer(serializers.Serializer):
    """Input serializer for creating an API key."""
    name            = serializers.CharField(max_length=100)
    allowed_modules = serializers.ListField(
        child=serializers.CharField(), required=False, default=list
    )
    rate_limit = serializers.IntegerField(min_value=1, default=1000)
    expires_at = serializers.DateTimeField(required=False, allow_null=True, default=None)

    def validate_name(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError('Name cannot be blank.')
        return value.strip()


class APIAccessLogSerializer(serializers.ModelSerializer):
    class Meta:
        model  = APIAccessLog
        fields = [
            'id', 'api_key', 'endpoint', 'method',
            'request_data', 'response_code', 'ip_address', 'timestamp',
        ]
        read_only_fields = fields
