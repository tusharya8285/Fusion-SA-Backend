# Generated migration for System Administration Module
# Migration: 0001_initial

import django.db.models.deletion
import django.db.models.indexes
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('globals', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [

        # ── Role ──────────────────────────────────────────────────────────────
        migrations.CreateModel(
            name='Role',
            fields=[
                ('id',              models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name',            models.CharField(max_length=100, unique=True)),
                ('description',     models.TextField(blank=True)),
                ('allowed_modules', models.TextField(blank=True)),
                ('is_active',       models.BooleanField(default=True)),
                ('created_at',      models.DateTimeField(auto_now_add=True)),
                ('designation',     models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='roles',
                    to='globals.designation',
                )),
                ('permissions',     models.ManyToManyField(blank=True, to='auth.permission')),
            ],
            options={
                'ordering': ['name'],
            },
        ),

        # ── ModulePermission ──────────────────────────────────────────────────
        migrations.CreateModel(
            name='ModulePermission',
            fields=[
                ('id',              models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('module_name',     models.CharField(max_length=100)),
                ('permission_type', models.CharField(
                    max_length=20,
                    choices=[
                        ('VIEW',    'View'),
                        ('CREATE',  'Create'),
                        ('EDIT',    'Edit'),
                        ('DELETE',  'Delete'),
                        ('APPROVE', 'Approve'),
                        ('ADMIN',   'Admin'),
                    ],
                )),
                ('description',     models.TextField(blank=True)),
            ],
            options={
                'ordering': ['module_name', 'permission_type'],
            },
        ),
        migrations.AlterUniqueTogether(
            name='modulepermission',
            unique_together={('module_name', 'permission_type')},
        ),

        # ── RoleModulePermission ──────────────────────────────────────────────
        migrations.CreateModel(
            name='RoleModulePermission',
            fields=[
                ('id',               models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role',             models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='module_permissions',
                    to='system_admin.role',
                )),
                ('module_permission', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to='system_admin.modulepermission',
                )),
            ],
        ),
        migrations.AlterUniqueTogether(
            name='rolemodulepermission',
            unique_together={('role', 'module_permission')},
        ),

        # ── UserRole ──────────────────────────────────────────────────────────
        migrations.CreateModel(
            name='UserRole',
            fields=[
                ('id',          models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('assigned_at', models.DateTimeField(auto_now_add=True)),
                ('valid_from',  models.DateField(blank=True, null=True)),
                ('valid_until', models.DateField(blank=True, null=True)),
                ('is_active',   models.BooleanField(default=True)),
                ('user',        models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='custom_roles',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('role',        models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    to='system_admin.role',
                )),
                ('department',  models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    to='globals.departmentinfo',
                )),
                ('assigned_by', models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='role_assignments_made',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-assigned_at'],
            },
        ),
        migrations.AlterUniqueTogether(
            name='userrole',
            unique_together={('user', 'role', 'department')},
        ),

        # ── UserAccountRequest ────────────────────────────────────────────────
        migrations.CreateModel(
            name='UserAccountRequest',
            fields=[
                ('id',                    models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('requested_username',    models.CharField(max_length=150)),
                ('requested_email',       models.EmailField(max_length=254)),
                ('requested_user_type',   models.CharField(
                    max_length=20,
                    choices=[('student', 'Student'), ('faculty', 'Faculty'), ('staff', 'Staff')],
                )),
                ('first_name',            models.CharField(max_length=150)),
                ('last_name',             models.CharField(max_length=150)),
                ('reason',                models.TextField()),
                ('supporting_documents',  models.FileField(blank=True, upload_to='admin/account_requests/')),
                ('status',                models.CharField(
                    max_length=20,
                    choices=[('PENDING', 'Pending'), ('APPROVED', 'Approved'), ('REJECTED', 'Rejected')],
                    default='PENDING',
                )),
                ('requested_at',          models.DateTimeField(auto_now_add=True)),
                ('processed_at',          models.DateTimeField(blank=True, null=True)),
                ('remarks',               models.TextField(blank=True)),
                ('department',            models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    to='globals.departmentinfo',
                )),
                ('processed_by',          models.ForeignKey(
                    blank=True, null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='processed_account_requests',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-requested_at'],
            },
        ),

        # ── UserAccountHistory ────────────────────────────────────────────────
        migrations.CreateModel(
            name='UserAccountHistory',
            fields=[
                ('id',           models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action',       models.CharField(
                    max_length=20,
                    choices=[
                        ('CREATED',        'Created'),
                        ('UPDATED',        'Updated'),
                        ('ACTIVATED',      'Activated'),
                        ('DEACTIVATED',    'Deactivated'),
                        ('PASSWORD_RESET', 'Password Reset'),
                        ('ROLE_CHANGED',   'Role Changed'),
                        ('DELETED',        'Deleted'),
                    ],
                )),
                ('details',      models.TextField(blank=True)),
                ('performed_at', models.DateTimeField(auto_now_add=True)),
                ('ip_address',   models.GenericIPAddressField(blank=True, null=True)),
                ('user',         models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='account_history',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('performed_by', models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='admin_actions',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-performed_at'],
            },
        ),

        # ── AuditLog ──────────────────────────────────────────────────────────
        migrations.CreateModel(
            name='AuditLog',
            fields=[
                ('id',          models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('action',      models.CharField(
                    max_length=20,
                    choices=[
                        ('LOGIN',   'Login'),
                        ('LOGOUT',  'Logout'),
                        ('CREATE',  'Create'),
                        ('READ',    'Read'),
                        ('UPDATE',  'Update'),
                        ('DELETE',  'Delete'),
                        ('EXPORT',  'Export'),
                        ('IMPORT',  'Import'),
                        ('APPROVE', 'Approve'),
                        ('REJECT',  'Reject'),
                    ],
                )),
                ('module',      models.CharField(max_length=100)),
                ('model_name',  models.CharField(blank=True, max_length=100)),
                ('object_id',   models.CharField(blank=True, max_length=100)),
                ('description', models.TextField()),
                ('old_values',  models.TextField(blank=True)),
                ('new_values',  models.TextField(blank=True)),
                ('ip_address',  models.GenericIPAddressField(blank=True, null=True)),
                ('user_agent',  models.TextField(blank=True)),
                ('timestamp',   models.DateTimeField(auto_now_add=True)),
                ('user',        models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='audit_logs',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-timestamp'],
            },
        ),
        migrations.AddIndex(
            model_name='auditlog',
            index=models.Index(fields=['user', 'timestamp'], name='sysadmin_audit_user_ts_idx'),
        ),
        migrations.AddIndex(
            model_name='auditlog',
            index=models.Index(fields=['module', 'timestamp'], name='sysadmin_audit_module_ts_idx'),
        ),

        # ── LoginHistory ──────────────────────────────────────────────────────
        migrations.CreateModel(
            name='LoginHistory',
            fields=[
                ('id',             models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('login_time',     models.DateTimeField()),
                ('logout_time',    models.DateTimeField(blank=True, null=True)),
                ('ip_address',     models.GenericIPAddressField(blank=True, null=True)),
                ('user_agent',     models.TextField(blank=True)),
                ('device_type',    models.CharField(blank=True, max_length=50)),
                ('session_key',    models.CharField(blank=True, max_length=100)),
                ('successful',     models.BooleanField(default=True)),
                ('failure_reason', models.CharField(blank=True, max_length=200)),
                ('user',           models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='login_history',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-login_time'],
            },
        ),

        # ── SystemConfiguration ───────────────────────────────────────────────
        migrations.CreateModel(
            name='SystemConfiguration',
            fields=[
                ('id',          models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('key',         models.CharField(max_length=100, unique=True)),
                ('value',       models.TextField()),
                ('config_type', models.CharField(
                    max_length=20,
                    choices=[
                        ('STRING',  'String'),
                        ('INTEGER', 'Integer'),
                        ('BOOLEAN', 'Boolean'),
                        ('JSON',    'JSON'),
                    ],
                    default='STRING',
                )),
                ('description', models.TextField(blank=True)),
                ('module',      models.CharField(blank=True, max_length=100)),
                ('is_editable', models.BooleanField(default=True)),
                ('updated_at',  models.DateTimeField(auto_now=True)),
                ('updated_by',  models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='config_updates',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['module', 'key'],
            },
        ),

        # ── ModuleConfiguration ───────────────────────────────────────────────
        migrations.CreateModel(
            name='ModuleConfiguration',
            fields=[
                ('id',                   models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('module_name',          models.CharField(max_length=100, unique=True)),
                ('is_enabled',           models.BooleanField(default=True)),
                ('maintenance_mode',     models.BooleanField(default=False)),
                ('maintenance_message',  models.TextField(blank=True)),
                ('allowed_user_types',   models.TextField(blank=True)),
                ('custom_settings',      models.TextField(blank=True)),
                ('updated_at',           models.DateTimeField(auto_now=True)),
            ],
            options={
                'ordering': ['module_name'],
            },
        ),

        # ── NotificationTemplate ──────────────────────────────────────────────
        migrations.CreateModel(
            name='NotificationTemplate',
            fields=[
                ('id',            models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name',          models.CharField(max_length=100, unique=True)),
                ('template_type', models.CharField(
                    max_length=20,
                    choices=[('EMAIL', 'Email'), ('SMS', 'SMS'), ('PUSH', 'Push Notification')],
                )),
                ('module',        models.CharField(max_length=100)),
                ('subject',       models.CharField(blank=True, max_length=300)),
                ('body',          models.TextField()),
                ('variables',     models.TextField(blank=True)),
                ('is_active',     models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['module', 'name'],
            },
        ),

        # ── UserNotificationPreference ────────────────────────────────────────
        migrations.CreateModel(
            name='UserNotificationPreference',
            fields=[
                ('id',                   models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('email_notifications',  models.BooleanField(default=True)),
                ('sms_notifications',    models.BooleanField(default=False)),
                ('push_notifications',   models.BooleanField(default=True)),
                ('module_preferences',   models.TextField(blank=True)),
                ('user',                 models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='notification_preferences',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
        ),

        # ── ScheduledTask ─────────────────────────────────────────────────────
        migrations.CreateModel(
            name='ScheduledTask',
            fields=[
                ('id',            models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name',          models.CharField(max_length=100)),
                ('description',   models.TextField(blank=True)),
                ('task_function', models.CharField(max_length=200)),
                ('schedule',      models.CharField(max_length=100)),
                ('status',        models.CharField(
                    max_length=20,
                    choices=[('ACTIVE', 'Active'), ('PAUSED', 'Paused'), ('DISABLED', 'Disabled')],
                    default='ACTIVE',
                )),
                ('last_run',      models.DateTimeField(blank=True, null=True)),
                ('next_run',      models.DateTimeField(blank=True, null=True)),
                ('last_status',   models.CharField(blank=True, max_length=50)),
                ('last_error',    models.TextField(blank=True)),
            ],
            options={
                'ordering': ['name'],
            },
        ),

        # ── TaskExecutionLog ──────────────────────────────────────────────────
        migrations.CreateModel(
            name='TaskExecutionLog',
            fields=[
                ('id',         models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('started_at', models.DateTimeField()),
                ('ended_at',   models.DateTimeField(blank=True, null=True)),
                ('status',     models.CharField(max_length=50)),
                ('output',     models.TextField(blank=True)),
                ('error',      models.TextField(blank=True)),
                ('task',       models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='execution_logs',
                    to='system_admin.scheduledtask',
                )),
            ],
            options={
                'ordering': ['-started_at'],
            },
        ),

        # ── APIKey ────────────────────────────────────────────────────────────
        migrations.CreateModel(
            name='APIKey',
            fields=[
                ('id',              models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name',            models.CharField(max_length=100)),
                ('key',             models.CharField(max_length=100, unique=True)),
                ('allowed_modules', models.TextField(blank=True)),
                ('rate_limit',      models.IntegerField(default=1000)),
                ('is_active',       models.BooleanField(default=True)),
                ('created_at',      models.DateTimeField(auto_now_add=True)),
                ('expires_at',      models.DateTimeField(blank=True, null=True)),
                ('last_used',       models.DateTimeField(blank=True, null=True)),
                ('user',            models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='api_keys',
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),

        # ── APIAccessLog ──────────────────────────────────────────────────────
        migrations.CreateModel(
            name='APIAccessLog',
            fields=[
                ('id',            models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('endpoint',      models.CharField(max_length=500)),
                ('method',        models.CharField(max_length=10)),
                ('request_data',  models.TextField(blank=True)),
                ('response_code', models.IntegerField()),
                ('ip_address',    models.GenericIPAddressField(blank=True, null=True)),
                ('timestamp',     models.DateTimeField(auto_now_add=True)),
                ('api_key',       models.ForeignKey(
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='access_logs',
                    to='system_admin.apikey',
                )),
            ],
            options={
                'ordering': ['-timestamp'],
            },
        ),
    ]