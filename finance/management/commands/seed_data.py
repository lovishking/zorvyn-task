"""
Management command to populate the database with demo users and
financial records for quick reviewer setup.

Usage:
    python manage.py seed_data

The command is idempotent — it skips creation if the demo admin user
already exists.
"""

from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from finance.models import FinancialRecord, User


class Command(BaseCommand):
    help = 'Create demo users and sample financial records for testing.'

    def handle(self, *args, **options):
        if User.objects.filter(username='demo_admin').exists():
            self.stdout.write(self.style.WARNING('Seed data already exists. Skipping.'))
            return

        # ── Users ──────────────────────────────────────────────
        admin = User.objects.create_user(
            username='demo_admin',
            email='admin@example.com',
            password='AdminPass123',
            role=User.Role.ADMIN,
        )
        User.objects.create_user(
            username='demo_analyst',
            email='analyst@example.com',
            password='AnalystPass123',
            role=User.Role.ANALYST,
        )
        User.objects.create_user(
            username='demo_viewer',
            email='viewer@example.com',
            password='ViewerPass123',
            role=User.Role.VIEWER,
        )
        self.stdout.write(self.style.SUCCESS('Created 3 demo users.'))

        # ── Financial Records ──────────────────────────────────
        records = [
            # Income
            ('income', Decimal('5000.00'), 'Salary',       date(2026, 1, 1),  'January salary'),
            ('income', Decimal('5000.00'), 'Salary',       date(2026, 2, 1),  'February salary'),
            ('income', Decimal('5000.00'), 'Salary',       date(2026, 3, 1),  'March salary'),
            ('income', Decimal('1200.00'), 'Freelance',    date(2026, 1, 15), 'Logo design project'),
            ('income', Decimal('800.00'),  'Freelance',    date(2026, 2, 20), 'Website mockup'),
            ('income', Decimal('300.00'),  'Investments',  date(2026, 3, 10), 'Dividend payout'),
            # Expenses
            ('expense', Decimal('1500.00'), 'Rent',        date(2026, 1, 5),  'Monthly rent'),
            ('expense', Decimal('1500.00'), 'Rent',        date(2026, 2, 5),  'Monthly rent'),
            ('expense', Decimal('1500.00'), 'Rent',        date(2026, 3, 5),  'Monthly rent'),
            ('expense', Decimal('350.00'),  'Groceries',   date(2026, 1, 8),  'Weekly groceries'),
            ('expense', Decimal('420.00'),  'Groceries',   date(2026, 2, 9),  'Weekly groceries'),
            ('expense', Decimal('390.00'),  'Groceries',   date(2026, 3, 7),  'Weekly groceries'),
            ('expense', Decimal('120.00'),  'Utilities',   date(2026, 1, 12), 'Electricity bill'),
            ('expense', Decimal('135.00'),  'Utilities',   date(2026, 2, 12), 'Electricity bill'),
            ('expense', Decimal('110.00'),  'Utilities',   date(2026, 3, 12), 'Electricity bill'),
            ('expense', Decimal('75.00'),   'Transport',   date(2026, 1, 20), 'Metro pass'),
            ('expense', Decimal('60.00'),   'Transport',   date(2026, 2, 18), 'Cab rides'),
            ('expense', Decimal('200.00'),  'Entertainment', date(2026, 2, 14), 'Concert tickets'),
            ('expense', Decimal('45.00'),   'Entertainment', date(2026, 3, 22), 'Movie night'),
        ]

        for record_type, amount, category, record_date, notes in records:
            FinancialRecord.objects.create(
                record_type=record_type,
                amount=amount,
                category=category,
                date=record_date,
                notes=notes,
                created_by=admin,
            )

        self.stdout.write(self.style.SUCCESS(f'Created {len(records)} sample financial records.'))
        self.stdout.write(self.style.SUCCESS(
            '\nDemo credentials:\n'
            '  Admin   → demo_admin   / AdminPass123\n'
            '  Analyst → demo_analyst / AnalystPass123\n'
            '  Viewer  → demo_viewer  / ViewerPass123'
        ))
