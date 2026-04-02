"""
Comprehensive test suite for the Finance backend.

Covers:
    - Role-based access control (viewer / analyst / admin)
    - Financial record CRUD and soft-delete
    - User management restrictions
    - Dashboard summary aggregates and date filtering
    - Record filtering, search, and ordering
    - Input validation and error handling
    - Pagination response shape
    - Authentication enforcement
"""

from datetime import date, timedelta
from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from finance.models import FinancialRecord, User


class _BaseSetup(APITestCase):
    """Shared fixture used by every test class."""

    def setUp(self):
        self.admin_user = User.objects.create_user(
            username='admin1', password='AdminPass123', role=User.Role.ADMIN,
        )
        self.analyst_user = User.objects.create_user(
            username='analyst1', password='AnalystPass123', role=User.Role.ANALYST,
        )
        self.viewer_user = User.objects.create_user(
            username='viewer1', password='ViewerPass123', role=User.Role.VIEWER,
        )

        self.income_record = FinancialRecord.objects.create(
            amount=Decimal('1000.00'),
            record_type=FinancialRecord.RecordType.INCOME,
            category='Salary',
            date=date(2026, 3, 1),
            notes='Monthly salary',
            created_by=self.admin_user,
        )
        self.expense_record = FinancialRecord.objects.create(
            amount=Decimal('300.00'),
            record_type=FinancialRecord.RecordType.EXPENSE,
            category='Groceries',
            date=date(2026, 3, 5),
            notes='Food shopping',
            created_by=self.admin_user,
        )


# ── Record Access Control ──────────────────────────────────────

class RecordPermissionTests(_BaseSetup):

    def test_viewer_cannot_list_records(self):
        self.client.force_authenticate(user=self.viewer_user)
        resp = self.client.get(reverse('record-list'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_analyst_can_list_records(self):
        self.client.force_authenticate(user=self.analyst_user)
        resp = self.client.get(reverse('record-list'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data['results']), 2)

    def test_analyst_cannot_create_record(self):
        self.client.force_authenticate(user=self.analyst_user)
        payload = {
            'amount': '50.00',
            'record_type': 'expense',
            'category': 'Transport',
            'date': '2026-03-08',
            'notes': 'Cab fare',
        }
        resp = self.client.post(reverse('record-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_analyst_cannot_update_record(self):
        self.client.force_authenticate(user=self.analyst_user)
        url = reverse('record-detail', args=[self.income_record.pk])
        resp = self.client.patch(url, {'amount': '2000.00'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_analyst_cannot_delete_record(self):
        self.client.force_authenticate(user=self.analyst_user)
        url = reverse('record-detail', args=[self.income_record.pk])
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_create_record(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'amount': '120.00',
            'record_type': 'expense',
            'category': 'Utilities',
            'date': '2026-03-07',
            'notes': 'Electricity bill',
        }
        resp = self.client.post(reverse('record-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['created_by_username'], self.admin_user.username)

    def test_admin_can_update_record(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('record-detail', args=[self.income_record.pk])
        resp = self.client.patch(url, {'amount': '1500.00'}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.income_record.refresh_from_db()
        self.assertEqual(self.income_record.amount, Decimal('1500.00'))


# ── Soft Delete ────────────────────────────────────────────────

class SoftDeleteTests(_BaseSetup):

    def test_delete_soft_deletes_record(self):
        """DELETE should soft-delete, not hard-delete."""
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('record-detail', args=[self.expense_record.pk])
        resp = self.client.delete(url)
        self.assertEqual(resp.status_code, status.HTTP_204_NO_CONTENT)

        # Record no longer visible via default manager
        self.assertFalse(FinancialRecord.objects.filter(pk=self.expense_record.pk).exists())
        # But it still exists in the database
        self.assertTrue(FinancialRecord.all_objects.filter(pk=self.expense_record.pk).exists())
        deleted = FinancialRecord.all_objects.get(pk=self.expense_record.pk)
        self.assertTrue(deleted.is_deleted)
        self.assertIsNotNone(deleted.deleted_at)

    def test_soft_deleted_records_excluded_from_list(self):
        self.client.force_authenticate(user=self.admin_user)
        self.expense_record.soft_delete()

        resp = self.client.get(reverse('record-list'))
        ids = [r['id'] for r in resp.data['results']]
        self.assertNotIn(self.expense_record.pk, ids)

    def test_soft_deleted_records_excluded_from_summary(self):
        self.client.force_authenticate(user=self.viewer_user)
        self.expense_record.soft_delete()

        resp = self.client.get(reverse('dashboard-summary'))
        self.assertEqual(resp.data['total_expenses'], Decimal('0'))
        self.assertEqual(resp.data['net_balance'], Decimal('1000'))


# ── User Management ───────────────────────────────────────────

class UserManagementTests(_BaseSetup):

    def test_admin_can_create_user(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'username': 'new-user',
            'password': 'StrongPass123',
            'email': 'new.user@example.com',
            'role': User.Role.VIEWER,
            'is_active': True,
        }
        resp = self.client.post(reverse('user-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data['role'], User.Role.VIEWER)

    def test_admin_can_update_user_role(self):
        self.client.force_authenticate(user=self.admin_user)
        url = reverse('user-detail', args=[self.viewer_user.pk])
        resp = self.client.patch(url, {'role': User.Role.ANALYST}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.viewer_user.refresh_from_db()
        self.assertEqual(self.viewer_user.role, User.Role.ANALYST)

    def test_viewer_cannot_list_users(self):
        self.client.force_authenticate(user=self.viewer_user)
        resp = self.client.get(reverse('user-list'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_analyst_cannot_manage_users(self):
        self.client.force_authenticate(user=self.analyst_user)
        resp = self.client.get(reverse('user-list'))
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)


# ── Dashboard Summary ─────────────────────────────────────────

class DashboardSummaryTests(_BaseSetup):

    def test_summary_returns_correct_aggregates(self):
        self.client.force_authenticate(user=self.viewer_user)
        resp = self.client.get(reverse('dashboard-summary'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['total_income'], Decimal('1000'))
        self.assertEqual(resp.data['total_expenses'], Decimal('300'))
        self.assertEqual(resp.data['net_balance'], Decimal('700'))
        self.assertEqual(len(resp.data['recent_activity']), 2)

    def test_summary_with_date_filter(self):
        self.client.force_authenticate(user=self.viewer_user)
        # Filter to only include the income record (2026-03-01)
        resp = self.client.get(
            reverse('dashboard-summary'),
            {'start_date': '2026-03-01', 'end_date': '2026-03-02'},
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['total_income'], Decimal('1000'))
        self.assertEqual(resp.data['total_expenses'], Decimal('0'))

    def test_summary_with_invalid_date_returns_400(self):
        self.client.force_authenticate(user=self.viewer_user)
        resp = self.client.get(
            reverse('dashboard-summary'),
            {'start_date': 'not-a-date'},
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_summary_empty_range_returns_zeroes(self):
        self.client.force_authenticate(user=self.viewer_user)
        resp = self.client.get(
            reverse('dashboard-summary'),
            {'start_date': '2020-01-01', 'end_date': '2020-01-31'},
        )
        self.assertEqual(resp.data['total_income'], Decimal('0'))
        self.assertEqual(resp.data['total_expenses'], Decimal('0'))
        self.assertEqual(resp.data['net_balance'], Decimal('0'))


# ── Filtering, Search, Ordering ────────────────────────────────

class RecordFilterTests(_BaseSetup):

    def test_filter_by_record_type(self):
        self.client.force_authenticate(user=self.analyst_user)
        resp = self.client.get(reverse('record-list'), {'record_type': 'income'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data['results']), 1)
        self.assertEqual(resp.data['results'][0]['record_type'], 'income')

    def test_filter_by_category_icontains(self):
        self.client.force_authenticate(user=self.analyst_user)
        resp = self.client.get(reverse('record-list'), {'category__icontains': 'grocer'})
        self.assertEqual(len(resp.data['results']), 1)

    def test_search_by_notes(self):
        self.client.force_authenticate(user=self.analyst_user)
        resp = self.client.get(reverse('record-list'), {'search': 'salary'})
        self.assertEqual(len(resp.data['results']), 1)

    def test_ordering_by_amount(self):
        self.client.force_authenticate(user=self.analyst_user)
        resp = self.client.get(reverse('record-list'), {'ordering': 'amount'})
        amounts = [Decimal(r['amount']) for r in resp.data['results']]
        self.assertEqual(amounts, sorted(amounts))


# ── Validation ─────────────────────────────────────────────────

class ValidationTests(_BaseSetup):

    def test_negative_amount_rejected(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'amount': '-10.00',
            'record_type': 'expense',
            'category': 'Test',
            'date': '2026-03-01',
        }
        resp = self.client.post(reverse('record-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_blank_category_rejected(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'amount': '10.00',
            'record_type': 'expense',
            'category': '   ',
            'date': '2026-03-01',
        }
        resp = self.client.post(reverse('record-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_future_date_rejected(self):
        self.client.force_authenticate(user=self.admin_user)
        future = (date.today() + timedelta(days=10)).isoformat()
        payload = {
            'amount': '10.00',
            'record_type': 'income',
            'category': 'Test',
            'date': future,
        }
        resp = self.client.post(reverse('record-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_notes_over_1000_chars_rejected(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'amount': '10.00',
            'record_type': 'income',
            'category': 'Test',
            'date': '2026-03-01',
            'notes': 'x' * 1001,
        }
        resp = self.client.post(reverse('record-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_user_without_password_rejected(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'username': 'no-pass-user',
            'email': 'nopass@example.com',
            'role': 'viewer',
        }
        resp = self.client.post(reverse('user-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_username_rejected(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'username': 'admin1',
            'password': 'AnotherPass123',
            'email': 'dup@example.com',
            'role': 'viewer',
        }
        resp = self.client.post(reverse('user-list'), payload, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)


# ── Authentication ─────────────────────────────────────────────

class AuthenticationTests(APITestCase):

    def test_unauthenticated_access_returns_401_or_403(self):
        """Unauthenticated requests should not reach protected views."""
        for url_name in ('record-list', 'user-list', 'dashboard-summary'):
            resp = self.client.get(reverse(url_name))
            self.assertIn(resp.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))

    def test_current_user_endpoint(self):
        user = User.objects.create_user(
            username='authtest', password='TestPass123', role=User.Role.VIEWER,
        )
        self.client.force_authenticate(user=user)
        resp = self.client.get(reverse('auth-me'))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['username'], 'authtest')


# ── Pagination ─────────────────────────────────────────────────

class PaginationTests(_BaseSetup):

    def test_record_list_is_paginated(self):
        """Response should include pagination envelope keys."""
        self.client.force_authenticate(user=self.admin_user)
        resp = self.client.get(reverse('record-list'))
        self.assertIn('count', resp.data)
        self.assertIn('next', resp.data)
        self.assertIn('previous', resp.data)
        self.assertIn('results', resp.data)


# ── Optional Enhancements ────────────────────────────────────

class OptionalEnhancementTests(APITestCase):

    def test_session_login_route_is_registered(self):
        login_url = reverse('rest_framework:login')
        self.assertEqual(login_url, '/api/auth/session/login/')
