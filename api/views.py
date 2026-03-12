"""
System Administration Module - api/views.py
Thin API views: handle Request/Response only.
All business logic → services.py | All queries → selectors.py
"""

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from ..selectors import (
    get_all_roles,
    get_role_by_id,
    get_user_roles,
    get_user_role_assignments,
    get_all_module_permissions,
    check_module_permission,
    get_all_users,
    get_user_by_id,
    get_account_requests,
    get_account_request_by_id,
    get_account_history_for_user,
    get_audit_logs,
    get_audit_log_by_id,
    get_login_history,
    get_all_system_configs,
    get_system_config_by_key,
    get_all_module_configs,
    get_module_config,
    get_notification_templates,
    get_notification_template_by_id,
    get_user_notification_preferences,
    get_all_scheduled_tasks,
    get_scheduled_task_by_id,
    get_task_execution_logs,
    get_api_keys,
    get_api_key_by_id,
    get_api_access_logs,
)
from ..services import (
    create_role,
    update_role,
    deactivate_role,
    assign_module_permission_to_role,
    revoke_module_permission_from_role,
    assign_role_to_user,
    revoke_role_from_user,
    create_account_request,
    process_account_request,
    log_audit_action,
    update_system_config,
    create_system_config,
    update_module_config,
    create_notification_template,
    update_user_notification_preferences,
    create_scheduled_task,
    update_task_status,
    generate_api_key,
    revoke_api_key,
    RoleNotFoundError,
    UserRoleAlreadyAssignedError,
    AccountRequestNotFoundError,
    AccountRequestAlreadyProcessedError,
    ConfigurationNotFoundError,
    ConfigurationNotEditableError,
    APIKeyNotFoundError,
    ScheduledTaskNotFoundError,
)
from .serializers import (
    RoleSerializer,
    UserRoleSerializer,
    ModulePermissionSerializer,
    UserBriefSerializer,
    UserAccountRequestSerializer,
    AccountRequestProcessSerializer,
    UserAccountHistorySerializer,
    AuditLogSerializer,
    LoginHistorySerializer,
    SystemConfigurationSerializer,
    ModuleConfigurationSerializer,
    NotificationTemplateSerializer,
    UserNotificationPreferenceSerializer,
    ScheduledTaskSerializer,
    TaskExecutionLogSerializer,
    APIKeySerializer,
    APIKeyCreateSerializer,
    APIAccessLogSerializer,
)


# ──────────────────────────────────────────────────────────────────────────────
# ROLE VIEWS
# ──────────────────────────────────────────────────────────────────────────────

class RoleListCreateView(APIView):
    """GET /admin/api/roles/  |  POST /admin/api/roles/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        roles = get_all_roles(active_only=False)
        serializer = RoleSerializer(roles, many=True)
        return Response(serializer.data)

    def post(self, request: Request) -> Response:
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        role = create_role(
            name=d['name'],
            description=d.get('description', ''),
            designation=d.get('designation'),
            allowed_modules=d.get('allowed_modules'),
        )
        return Response(RoleSerializer(role).data, status=status.HTTP_201_CREATED)


class RoleDetailView(APIView):
    """GET/PUT/DELETE /admin/api/roles/<role_id>/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, role_id: int) -> Response:
        try:
            role = get_role_by_id(role_id)
        except Exception:
            return Response({'detail': 'Role not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(RoleSerializer(role).data)

    def put(self, request: Request, role_id: int) -> Response:
        serializer = RoleSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        try:
            role = update_role(role_id, **serializer.validated_data)
        except RoleNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        return Response(RoleSerializer(role).data)

    def delete(self, request: Request, role_id: int) -> Response:
        try:
            deactivate_role(role_id)
        except RoleNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class RolePermissionView(APIView):
    """POST /admin/api/roles/<role_id>/permissions/  |  DELETE with query params"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request: Request, role_id: int) -> Response:
        module_name     = request.data.get('module_name')
        permission_type = request.data.get('permission_type')
        if not module_name or not permission_type:
            return Response(
                {'detail': 'module_name and permission_type are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            rmp = assign_module_permission_to_role(role_id, module_name, permission_type)
        except RoleNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        from .serializers import RoleModulePermissionSerializer
        return Response(
            RoleModulePermissionSerializer(rmp).data,
            status=status.HTTP_201_CREATED,
        )

    def delete(self, request: Request, role_id: int) -> Response:
        module_name     = request.query_params.get('module_name')
        permission_type = request.query_params.get('permission_type')
        if not module_name or not permission_type:
            return Response(
                {'detail': 'module_name and permission_type are required as query params.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            revoke_module_permission_from_role(role_id, module_name, permission_type)
        except RoleNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ──────────────────────────────────────────────────────────────────────────────
# USER VIEWS
# ──────────────────────────────────────────────────────────────────────────────

class UserListView(APIView):
    """GET /admin/api/users/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        users = get_all_users()
        serializer = UserBriefSerializer(users, many=True)
        return Response(serializer.data)


class UserDetailView(APIView):
    """GET /admin/api/users/<user_id>/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, user_id: int) -> Response:
        try:
            user = get_user_by_id(user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(UserBriefSerializer(user).data)


class UserRoleListCreateView(APIView):
    """GET/POST /admin/api/users/<user_id>/roles/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, user_id: int) -> Response:
        try:
            user = get_user_by_id(user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        assignments = get_user_role_assignments(user)
        return Response(UserRoleSerializer(assignments, many=True).data)

    def post(self, request: Request, user_id: int) -> Response:
        try:
            user = get_user_by_id(user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = UserRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            user_role = assign_role_to_user(
                user=user,
                role_id=d['role'].id,
                assigned_by=request.user,
                department=d.get('department'),
                valid_from=d.get('valid_from'),
                valid_until=d.get('valid_until'),
            )
        except RoleNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except UserRoleAlreadyAssignedError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(UserRoleSerializer(user_role).data, status=status.HTTP_201_CREATED)


class UserRoleRevokeView(APIView):
    """DELETE /admin/api/users/<user_id>/roles/<user_role_id>/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def delete(self, request: Request, user_id: int, user_role_id: int) -> Response:
        revoke_role_from_user(user_role_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


# ──────────────────────────────────────────────────────────────────────────────
# ACCOUNT REQUESTS
# ──────────────────────────────────────────────────────────────────────────────

class AccountRequestListCreateView(APIView):
    """GET /admin/api/account-requests/  |  POST (public — anyone can request)"""
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        status_filter = request.query_params.get('status')
        requests = get_account_requests(status=status_filter)
        return Response(UserAccountRequestSerializer(requests, many=True).data)

    def post(self, request: Request) -> Response:
        serializer = UserAccountRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        account_request = create_account_request(
            requested_username=d['requested_username'],
            requested_email=d['requested_email'],
            requested_user_type=d['requested_user_type'],
            first_name=d['first_name'],
            last_name=d['last_name'],
            reason=d['reason'],
            department=d.get('department'),
        )
        return Response(
            UserAccountRequestSerializer(account_request).data,
            status=status.HTTP_201_CREATED,
        )


class AccountRequestProcessView(APIView):
    """POST /admin/api/account-requests/<request_id>/process/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def post(self, request: Request, request_id: int) -> Response:
        serializer = AccountRequestProcessSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            account_request = process_account_request(
                request_id=request_id,
                processed_by=request.user,
                approved=d['approved'],
                remarks=d.get('remarks', ''),
            )
        except AccountRequestNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except AccountRequestAlreadyProcessedError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
        return Response(UserAccountRequestSerializer(account_request).data)


# ──────────────────────────────────────────────────────────────────────────────
# AUDIT LOGS
# ──────────────────────────────────────────────────────────────────────────────

class AuditLogListView(APIView):
    """GET /admin/api/audit-logs/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        user_id = request.query_params.get('user_id')
        module  = request.query_params.get('module')
        action  = request.query_params.get('action')
        limit   = int(request.query_params.get('limit', 100))

        user = None
        if user_id:
            try:
                user = get_user_by_id(int(user_id))
            except User.DoesNotExist:
                return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        logs = get_audit_logs(user=user, module=module, action=action, limit=limit)
        return Response(AuditLogSerializer(logs, many=True).data)


class LoginHistoryListView(APIView):
    """GET /admin/api/login-history/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        user_id = request.query_params.get('user_id')
        limit   = int(request.query_params.get('limit', 50))

        user = None
        if user_id:
            try:
                user = get_user_by_id(int(user_id))
            except User.DoesNotExist:
                return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        history = get_login_history(user=user, limit=limit)
        return Response(LoginHistorySerializer(history, many=True).data)


# ──────────────────────────────────────────────────────────────────────────────
# SYSTEM CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────────

class SystemConfigListCreateView(APIView):
    """GET/POST /admin/api/config/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        module  = request.query_params.get('module')
        configs = get_all_system_configs(module=module)
        return Response(SystemConfigurationSerializer(configs, many=True).data)

    def post(self, request: Request) -> Response:
        serializer = SystemConfigurationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        config = create_system_config(
            key=request.data.get('key'),
            value=d['value'],
            config_type=d['config_type'],
            updated_by=request.user,
            description=d.get('description', ''),
            module=d.get('module', ''),
            is_editable=d.get('is_editable', True),
        )
        return Response(SystemConfigurationSerializer(config).data, status=status.HTTP_201_CREATED)


class SystemConfigDetailView(APIView):
    """GET/PUT /admin/api/config/<key>/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, key: str) -> Response:
        try:
            config = get_system_config_by_key(key)
        except Exception:
            return Response({'detail': 'Config key not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(SystemConfigurationSerializer(config).data)

    def put(self, request: Request, key: str) -> Response:
        value = request.data.get('value')
        if value is None:
            return Response({'detail': 'value is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            config = update_system_config(key=key, value=value, updated_by=request.user)
        except ConfigurationNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except ConfigurationNotEditableError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_403_FORBIDDEN)
        return Response(SystemConfigurationSerializer(config).data)


class ModuleConfigListView(APIView):
    """GET /admin/api/modules/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        configs = get_all_module_configs()
        return Response(ModuleConfigurationSerializer(configs, many=True).data)


class ModuleConfigDetailView(APIView):
    """GET/PUT /admin/api/modules/<module_name>/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, module_name: str) -> Response:
        try:
            config = get_module_config(module_name)
        except Exception:
            return Response({'detail': 'Module config not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ModuleConfigurationSerializer(config).data)

    def put(self, request: Request, module_name: str) -> Response:
        serializer = ModuleConfigurationSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        config = update_module_config(
            module_name=module_name,
            is_enabled=d.get('is_enabled'),
            maintenance_mode=d.get('maintenance_mode'),
            maintenance_message=d.get('maintenance_message'),
            allowed_user_types=None,   # handled via raw JSON field
            custom_settings=None,
        )
        return Response(ModuleConfigurationSerializer(config).data)


# ──────────────────────────────────────────────────────────────────────────────
# SCHEDULED TASKS
# ──────────────────────────────────────────────────────────────────────────────

class ScheduledTaskListCreateView(APIView):
    """GET/POST /admin/api/tasks/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        task_status = request.query_params.get('status')
        tasks = get_all_scheduled_tasks(status=task_status)
        return Response(ScheduledTaskSerializer(tasks, many=True).data)

    def post(self, request: Request) -> Response:
        serializer = ScheduledTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        task = create_scheduled_task(
            name=d['name'],
            task_function=d['task_function'],
            schedule=d['schedule'],
            description=d.get('description', ''),
        )
        return Response(ScheduledTaskSerializer(task).data, status=status.HTTP_201_CREATED)


class ScheduledTaskDetailView(APIView):
    """GET/PUT /admin/api/tasks/<task_id>/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, task_id: int) -> Response:
        try:
            task = get_scheduled_task_by_id(task_id)
        except Exception:
            return Response({'detail': 'Task not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(ScheduledTaskSerializer(task).data)

    def put(self, request: Request, task_id: int) -> Response:
        new_status = request.data.get('status')
        if not new_status:
            return Response({'detail': 'status is required.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            task = update_task_status(task_id=task_id, status=new_status)
        except ScheduledTaskNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        return Response(ScheduledTaskSerializer(task).data)


class TaskExecutionLogListView(APIView):
    """GET /admin/api/tasks/<task_id>/logs/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, task_id: int) -> Response:
        try:
            task = get_scheduled_task_by_id(task_id)
        except Exception:
            return Response({'detail': 'Task not found.'}, status=status.HTTP_404_NOT_FOUND)
        limit = int(request.query_params.get('limit', 50))
        logs = get_task_execution_logs(task, limit=limit)
        return Response(TaskExecutionLogSerializer(logs, many=True).data)


# ──────────────────────────────────────────────────────────────────────────────
# API KEY MANAGEMENT
# ──────────────────────────────────────────────────────────────────────────────

class APIKeyListCreateView(APIView):
    """GET/POST /admin/api/api-keys/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        user_id     = request.query_params.get('user_id')
        active_only = request.query_params.get('active_only', 'true').lower() == 'true'
        user = None
        if user_id:
            try:
                user = get_user_by_id(int(user_id))
            except User.DoesNotExist:
                return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        keys = get_api_keys(user=user, active_only=active_only)
        return Response(APIKeySerializer(keys, many=True, context={'request': request}).data)

    def post(self, request: Request) -> Response:
        serializer = APIKeyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        api_key = generate_api_key(
            name=d['name'],
            user=request.user,
            allowed_modules=d.get('allowed_modules', []),
            rate_limit=d.get('rate_limit', 1000),
            expires_at=d.get('expires_at'),
        )
        return Response(
            APIKeySerializer(api_key, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class APIKeyRevokeView(APIView):
    """DELETE /admin/api/api-keys/<key_id>/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def delete(self, request: Request, key_id: int) -> Response:
        try:
            revoke_api_key(key_id)
        except APIKeyNotFoundError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class APIAccessLogListView(APIView):
    """GET /admin/api/api-keys/<key_id>/logs/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request, key_id: int) -> Response:
        try:
            api_key = get_api_key_by_id(key_id)
        except Exception:
            return Response({'detail': 'API key not found.'}, status=status.HTTP_404_NOT_FOUND)
        limit = int(request.query_params.get('limit', 100))
        logs  = get_api_access_logs(api_key=api_key, limit=limit)
        return Response(APIAccessLogSerializer(logs, many=True).data)


# ──────────────────────────────────────────────────────────────────────────────
# NOTIFICATION
# ──────────────────────────────────────────────────────────────────────────────

class NotificationTemplateListCreateView(APIView):
    """GET/POST /admin/api/notification-templates/"""
    permission_classes = [IsAuthenticated, IsAdminUser]

    def get(self, request: Request) -> Response:
        templates = get_notification_templates(active_only=False)
        return Response(NotificationTemplateSerializer(templates, many=True).data)

    def post(self, request: Request) -> Response:
        serializer = NotificationTemplateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        template = create_notification_template(
            name=d['name'],
            template_type=d['template_type'],
            module=d['module'],
            body=d['body'],
            subject=d.get('subject', ''),
            variables=d.get('variables'),
        )
        return Response(NotificationTemplateSerializer(template).data, status=status.HTTP_201_CREATED)


class UserNotificationPreferenceView(APIView):
    """GET/PUT /admin/api/users/<user_id>/notification-preferences/"""
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, user_id: int) -> Response:
        try:
            user = get_user_by_id(user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
        try:
            prefs = get_user_notification_preferences(user)
        except Exception:
            return Response(
                {'detail': 'No preferences found. Use PUT to create.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(UserNotificationPreferenceSerializer(prefs).data)

    def put(self, request: Request, user_id: int) -> Response:
        try:
            user = get_user_by_id(user_id)
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        serializer = UserNotificationPreferenceSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        prefs = update_user_notification_preferences(
            user=user,
            email_notifications=d.get('email_notifications'),
            sms_notifications=d.get('sms_notifications'),
            push_notifications=d.get('push_notifications'),
        )
        return Response(UserNotificationPreferenceSerializer(prefs).data)


# ──────────────────────────────────────────────────────────────────────────────
# PERMISSION CHECK (utility endpoint)
# ──────────────────────────────────────────────────────────────────────────────

class PermissionCheckView(APIView):
    """
    POST /admin/api/check-permission/
    Body: { user_id, module_name, permission_type }
    Returns: { has_permission: bool }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        user_id         = request.data.get('user_id')
        module_name     = request.data.get('module_name')
        permission_type = request.data.get('permission_type')

        if not all([user_id, module_name, permission_type]):
            return Response(
                {'detail': 'user_id, module_name, and permission_type are required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            user = get_user_by_id(int(user_id))
        except User.DoesNotExist:
            return Response({'detail': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        has_perm = check_module_permission(user, module_name, permission_type)
        return Response({'has_permission': has_perm})
