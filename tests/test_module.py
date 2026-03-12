"""
System Administration Module - tests/test_module.py
Unit and integration tests covering models, services, selectors, and API endpoints.
"""

import json
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase, APIClient


# ──────────────────────────────────────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────────────────────────────────────

def make_admin(username='admin', password='adminpass'):
    user = User.objects.create_superuser(
        username=username, email=f'{username}@test.com', password=password
    )
    return user


def make_user(username='regularuser', password='pass1234'):
    return User.objects.create_user(
        username=username, email=f'{username}@test.com', password=password
    )


# ──────────────────────────────────────────────────────────────────────────────
# MODEL TESTS
# ──────────────────────────────────────────────────────────────────────────────

class RoleModelTest(TestCase):

    def test_create_role(self):
        from applications.system_admin.models import Role
        role = Role.objects.create(name='TestRole', description='A test role')
        self.assertEqual(role.name, 'TestRole')
        self.assertTrue(role.is_active)
        self.assertIsNotNone(role.created_at)

    def test_role_str(self):
        from applications.system_admin.models import Role
        role = Role.objects.create(name='AdminRole')
        self.assertEqual(str(role), 'AdminRole')

    def test_role_unique_name(self):
        from django.db import IntegrityError
        from applications.system_admin.models import Role
        Role.objects.create(name='UniqueRole')
        with self.assertRaises(IntegrityError):
            Role.objects.create(name='UniqueRole')


class UserRoleModelTest(TestCase):

    def setUp(self):
        from applications.system_admin.models import Role
        self.user = make_user('roleuser')
        self.admin = make_admin()
        self.role = Role.objects.create(name='SomeRole')

    def test_assign_role(self):
        from applications.system_admin.models import UserRole
        ur = UserRole.objects.create(
            user=self.user,
            role=self.role,
            assigned_by=self.admin,
        )
        self.assertTrue(ur.is_active)
        self.assertIsNotNone(ur.assigned_at)

    def test_unique_together(self):
        from django.db import IntegrityError
        from applications.system_admin.models import UserRole
        UserRole.objects.create(user=self.user, role=self.role, assigned_by=self.admin)
        with self.assertRaises(IntegrityError):
            UserRole.objects.create(user=self.user, role=self.role, assigned_by=self.admin)


class ModulePermissionModelTest(TestCase):

    def test_create_module_permission(self):
        from applications.system_admin.models import ModulePermission
        mp = ModulePermission.objects.create(module_name='library', permission_type='VIEW')
        self.assertEqual(str(mp), 'library — VIEW')

    def test_unique_together(self):
        from django.db import IntegrityError
        from applications.system_admin.models import ModulePermission
        ModulePermission.objects.create(module_name='library', permission_type='VIEW')
        with self.assertRaises(IntegrityError):
            ModulePermission.objects.create(module_name='library', permission_type='VIEW')


class AuditLogModelTest(TestCase):

    def test_create_audit_log(self):
        from applications.system_admin.models import AuditLog
        user = make_user('audituser')
        log = AuditLog.objects.create(
            user=user,
            action='CREATE',
            module='library',
            description='Created a book.',
        )
        self.assertEqual(log.action, 'CREATE')
        self.assertIsNotNone(log.timestamp)

    def test_ordering_is_most_recent_first(self):
        from applications.system_admin.models import AuditLog
        user = make_user('orderuser')
        AuditLog.objects.create(user=user, action='LOGIN',  module='auth', description='first')
        AuditLog.objects.create(user=user, action='LOGOUT', module='auth', description='second')
        logs = list(AuditLog.objects.filter(user=user))
        self.assertEqual(logs[0].action, 'LOGOUT')


class SystemConfigurationModelTest(TestCase):

    def test_create_config(self):
        from applications.system_admin.models import SystemConfiguration
        admin = make_admin('cfgadmin')
        cfg = SystemConfiguration.objects.create(
            key='max_upload_size',
            value='10',
            config_type='INTEGER',
            updated_by=admin,
        )
        self.assertEqual(cfg.key, 'max_upload_size')
        self.assertTrue(cfg.is_editable)


class APIKeyModelTest(TestCase):

    def test_create_api_key(self):
        from applications.system_admin.models import APIKey
        user = make_user('apiuser')
        key = APIKey.objects.create(name='TestKey', key='abc123xyz', user=user)
        self.assertTrue(key.is_active)
        self.assertEqual(str(key), 'TestKey (user=apiuser)')


# ──────────────────────────────────────────────────────────────────────────────
# SERVICE TESTS
# ──────────────────────────────────────────────────────────────────────────────

class CreateRoleServiceTest(TestCase):

    def test_create_role_success(self):
        from applications.system_admin.services import create_role
        role = create_role(name='Faculty', description='Faculty users')
        self.assertEqual(role.name, 'Faculty')
        self.assertEqual(json.loads(role.allowed_modules), [])

    def test_create_role_with_modules(self):
        from applications.system_admin.services import create_role
        role = create_role(name='LibAdmin', allowed_modules=['library', 'hostel'])
        self.assertIn('library', json.loads(role.allowed_modules))


class UpdateRoleServiceTest(TestCase):

    def setUp(self):
        from applications.system_admin.services import create_role
        self.role = create_role(name='OldName')

    def test_update_role_name(self):
        from applications.system_admin.services import update_role
        updated = update_role(self.role.id, name='NewName')
        self.assertEqual(updated.name, 'NewName')

    def test_update_nonexistent_role_raises(self):
        from applications.system_admin.services import update_role, RoleNotFoundError
        with self.assertRaises(RoleNotFoundError):
            update_role(99999, name='Ghost')


class AssignRoleServiceTest(TestCase):

    def setUp(self):
        from applications.system_admin.services import create_role
        self.user  = make_user('assignee')
        self.admin = make_admin('assignadmin')
        self.role  = create_role(name='Student')

    def test_assign_role_success(self):
        from applications.system_admin.services import assign_role_to_user
        ur = assign_role_to_user(
            user=self.user, role_id=self.role.id, assigned_by=self.admin
        )
        self.assertTrue(ur.is_active)

    def test_duplicate_assignment_raises(self):
        from applications.system_admin.services import assign_role_to_user, UserRoleAlreadyAssignedError
        assign_role_to_user(user=self.user, role_id=self.role.id, assigned_by=self.admin)
        with self.assertRaises(UserRoleAlreadyAssignedError):
            assign_role_to_user(user=self.user, role_id=self.role.id, assigned_by=self.admin)


class AccountRequestServiceTest(TestCase):

    def setUp(self):
        self.admin = make_admin('reqadmin')

    def test_create_account_request(self):
        from applications.system_admin.services import create_account_request
        req = create_account_request(
            requested_username='newstudent',
            requested_email='newstudent@test.com',
            requested_user_type='student',
            first_name='New',
            last_name='Student',
            reason='Joining the programme for the new academic year.',
        )
        self.assertEqual(req.status, 'PENDING')

    def test_approve_request(self):
        from applications.system_admin.services import create_account_request, process_account_request
        req = create_account_request(
            requested_username='student2',
            requested_email='student2@test.com',
            requested_user_type='student',
            first_name='S',
            last_name='T',
            reason='Joining for academic year purposes.',
        )
        processed = process_account_request(
            request_id=req.id, processed_by=self.admin, approved=True, remarks='Looks good.'
        )
        self.assertEqual(processed.status, 'APPROVED')

    def test_process_already_processed_raises(self):
        from applications.system_admin.services import (
            create_account_request, process_account_request,
            AccountRequestAlreadyProcessedError,
        )
        req = create_account_request(
            requested_username='student3',
            requested_email='student3@test.com',
            requested_user_type='faculty',
            first_name='F',
            last_name='A',
            reason='Joining faculty for the year.',
        )
        process_account_request(request_id=req.id, processed_by=self.admin, approved=True)
        with self.assertRaises(AccountRequestAlreadyProcessedError):
            process_account_request(request_id=req.id, processed_by=self.admin, approved=False)


class SystemConfigServiceTest(TestCase):

    def setUp(self):
        self.admin = make_admin('cfgsvcadmin')

    def test_create_and_update_config(self):
        from applications.system_admin.services import create_system_config, update_system_config
        create_system_config(
            key='session_timeout', value='30', config_type='INTEGER', updated_by=self.admin
        )
        updated = update_system_config(key='session_timeout', value='60', updated_by=self.admin)
        self.assertEqual(updated.value, '60')

    def test_update_readonly_config_raises(self):
        from applications.system_admin.services import create_system_config, update_system_config, ConfigurationNotEditableError
        from applications.system_admin.models import SystemConfiguration
        create_system_config(
            key='readonly_key', value='fixed', config_type='STRING', updated_by=self.admin, is_editable=False
        )
        with self.assertRaises(ConfigurationNotEditableError):
            update_system_config(key='readonly_key', value='changed', updated_by=self.admin)


class GenerateAPIKeyServiceTest(TestCase):

    def test_generate_api_key_creates_unique_token(self):
        from applications.system_admin.services import generate_api_key
        user  = make_user('apigen1')
        user2 = make_user('apigen2')
        key1 = generate_api_key(name='Key1', user=user)
        key2 = generate_api_key(name='Key2', user=user2)
        self.assertNotEqual(key1.key, key2.key)
        self.assertTrue(key1.is_active)

    def test_revoke_api_key(self):
        from applications.system_admin.services import generate_api_key, revoke_api_key
        user    = make_user('apirevo')
        api_key = generate_api_key(name='RevokeMe', user=user)
        revoked = revoke_api_key(api_key.id)
        self.assertFalse(revoked.is_active)


class AuditLogServiceTest(TestCase):

    def test_log_audit_action(self):
        from applications.system_admin.services import log_audit_action
        user = make_user('auditor')
        log  = log_audit_action(
            user=user,
            action='CREATE',
            module='library',
            description='Created a new book.',
            old_values={'title': 'Old'},
            new_values={'title': 'New'},
        )
        self.assertEqual(log.action, 'CREATE')
        self.assertIn('Old', log.old_values)


# ──────────────────────────────────────────────────────────────────────────────
# SELECTOR TESTS
# ──────────────────────────────────────────────────────────────────────────────

class SelectorTest(TestCase):

    def setUp(self):
        from applications.system_admin.services import create_role
        self.admin = make_admin('seltest')
        self.user  = make_user('seltestuser')
        self.role  = create_role(name='SelectorRole')

    def test_get_all_roles_active_only(self):
        from applications.system_admin.selectors import get_all_roles
        from applications.system_admin.services import create_role, deactivate_role
        inactive_role = create_role(name='InactiveRole')
        deactivate_role(inactive_role.id)
        active_roles = list(get_all_roles(active_only=True))
        names = [r.name for r in active_roles]
        self.assertIn('SelectorRole', names)
        self.assertNotIn('InactiveRole', names)

    def test_get_role_by_id(self):
        from applications.system_admin.selectors import get_role_by_id
        found = get_role_by_id(self.role.id)
        self.assertEqual(found.name, 'SelectorRole')

    def test_check_module_permission_false_by_default(self):
        from applications.system_admin.selectors import check_module_permission
        result = check_module_permission(self.user, 'library', 'DELETE')
        self.assertFalse(result)

    def test_check_module_permission_true_after_assignment(self):
        from applications.system_admin.services import assign_role_to_user, assign_module_permission_to_role
        from applications.system_admin.selectors import check_module_permission
        assign_module_permission_to_role(self.role.id, 'library', 'VIEW')
        assign_role_to_user(user=self.user, role_id=self.role.id, assigned_by=self.admin)
        result = check_module_permission(self.user, 'library', 'VIEW')
        self.assertTrue(result)

    def test_get_account_requests_filtered_by_status(self):
        from applications.system_admin.services import create_account_request
        from applications.system_admin.selectors import get_account_requests
        create_account_request(
            requested_username='filter_student',
            requested_email='filter@test.com',
            requested_user_type='student',
            first_name='F', last_name='S',
            reason='Testing filter query selector.',
        )
        pending = list(get_account_requests(status='PENDING'))
        self.assertTrue(len(pending) >= 1)
        approved = list(get_account_requests(status='APPROVED'))
        usernames = [r.requested_username for r in approved]
        self.assertNotIn('filter_student', usernames)

    def test_get_audit_logs_with_filters(self):
        from applications.system_admin.services import log_audit_action
        from applications.system_admin.selectors import get_audit_logs
        log_audit_action(self.user, 'CREATE', 'hostel', 'Created a room.')
        log_audit_action(self.admin, 'DELETE', 'library', 'Deleted a book.')
        hostel_logs = list(get_audit_logs(module='hostel'))
        self.assertTrue(all(l.module == 'hostel' for l in hostel_logs))


# ──────────────────────────────────────────────────────────────────────────────
# API (INTEGRATION) TESTS
# ──────────────────────────────────────────────────────────────────────────────

class RoleAPITest(APITestCase):

    def setUp(self):
        self.admin  = make_admin('apiadmin')
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

    def test_list_roles(self):
        response = self.client.get('/admin/api/roles/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_role(self):
        response = self.client.post('/admin/api/roles/', {'name': 'NewRole'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'NewRole')

    def test_create_role_missing_name_fails(self):
        response = self.client.post('/admin/api/roles/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_get_role_detail(self):
        from applications.system_admin.services import create_role
        role = create_role(name='DetailRole')
        response = self.client.get(f'/admin/api/roles/{role.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'DetailRole')

    def test_get_nonexistent_role_returns_404(self):
        response = self.client.get('/admin/api/roles/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_deactivate_role(self):
        from applications.system_admin.services import create_role
        role = create_role(name='ToDeactivate')
        response = self.client.delete(f'/admin/api/roles/{role.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class UserAPITest(APITestCase):

    def setUp(self):
        self.admin = make_admin('useradmin')
        self.client.force_authenticate(user=self.admin)

    def test_list_users(self):
        response = self.client.get('/admin/api/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_user_detail(self):
        user = make_user('targetuser')
        response = self.client.get(f'/admin/api/users/{user.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'targetuser')

    def test_get_nonexistent_user_returns_404(self):
        response = self.client.get('/admin/api/users/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class AccountRequestAPITest(APITestCase):

    def setUp(self):
        self.admin = make_admin('reqapiadmin')
        self.client.force_authenticate(user=self.admin)

    def test_create_account_request(self):
        data = {
            'requested_username': 'apiuser1',
            'requested_email': 'apiuser1@test.com',
            'requested_user_type': 'student',
            'first_name': 'Api',
            'last_name': 'User',
            'reason': 'I need an account to access the system resources.',
        }
        response = self.client.post('/admin/api/account-requests/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], 'PENDING')

    def test_list_account_requests(self):
        response = self.client.get('/admin/api/account-requests/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class AuditLogAPITest(APITestCase):

    def setUp(self):
        self.admin = make_admin('auditadmin')
        self.client.force_authenticate(user=self.admin)

    def test_list_audit_logs(self):
        response = self.client.get('/admin/api/audit-logs/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class SystemConfigAPITest(APITestCase):

    def setUp(self):
        self.admin = make_admin('cfgapiadmin')
        self.client.force_authenticate(user=self.admin)

    def test_list_configs(self):
        response = self.client.get('/admin/api/config/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_config(self):
        from applications.system_admin.services import create_system_config
        create_system_config(
            key='smtp_port', value='25', config_type='INTEGER', updated_by=self.admin
        )
        response = self.client.put('/admin/api/config/smtp_port/', {'value': '587'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['value'], '587')

    def test_update_nonexistent_config_returns_404(self):
        response = self.client.put('/admin/api/config/ghost_key/', {'value': 'x'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class APIKeyAPITest(APITestCase):

    def setUp(self):
        self.admin = make_admin('apikeyapiadmin')
        self.client.force_authenticate(user=self.admin)

    def test_create_api_key(self):
        data = {'name': 'MyIntegration', 'rate_limit': 500}
        response = self.client.post('/admin/api/api-keys/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('key', response.data)

    def test_revoke_api_key(self):
        from applications.system_admin.services import generate_api_key
        api_key = generate_api_key(name='ToRevoke', user=self.admin)
        response = self.client.delete(f'/admin/api/api-keys/{api_key.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class PermissionCheckAPITest(APITestCase):

    def setUp(self):
        self.admin = make_admin('permadmin')
        self.user  = make_user('permuser')
        self.client.force_authenticate(user=self.admin)

    def test_permission_check_false(self):
        data = {
            'user_id':         self.user.id,
            'module_name':     'hostel',
            'permission_type': 'ADMIN',
        }
        response = self.client.post('/admin/api/check-permission/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['has_permission'])

    def test_permission_check_missing_params(self):
        response = self.client.post('/admin/api/check-permission/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UnauthenticatedAccessTest(APITestCase):

    def test_unauthenticated_roles_returns_401(self):
        response = self.client.get('/admin/api/roles/')
        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])

    def test_unauthenticated_users_returns_401(self):
        response = self.client.get('/admin/api/users/')
        self.assertIn(response.status_code, [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN])
