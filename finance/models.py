from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
	"""Custom user model with a role field for access control."""

	class Role(models.TextChoices):
		VIEWER = 'viewer', 'Viewer'
		ANALYST = 'analyst', 'Analyst'
		ADMIN = 'admin', 'Admin'

	role = models.CharField(max_length=20, choices=Role.choices, default=Role.VIEWER)

	def __str__(self) -> str:
		return f'{self.username} ({self.role})'


class ActiveRecordManager(models.Manager):
	"""Returns only non-deleted records by default."""

	def get_queryset(self):
		return super().get_queryset().filter(is_deleted=False)


class FinancialRecord(models.Model):
	"""A single financial entry (income or expense) with soft-delete support."""

	class RecordType(models.TextChoices):
		INCOME = 'income', 'Income'
		EXPENSE = 'expense', 'Expense'

	amount = models.DecimalField(
		max_digits=12,
		decimal_places=2,
		validators=[MinValueValidator(Decimal('0.01'))],
	)
	record_type = models.CharField(max_length=10, choices=RecordType.choices)
	category = models.CharField(max_length=100)
	date = models.DateField()
	notes = models.TextField(blank=True)
	created_by = models.ForeignKey(
		'finance.User',
		on_delete=models.CASCADE,
		related_name='financial_records',
	)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	# Soft-delete fields
	is_deleted = models.BooleanField(default=False, db_index=True)
	deleted_at = models.DateTimeField(null=True, blank=True)

	objects = ActiveRecordManager()
	all_objects = models.Manager()  # includes soft-deleted records

	class Meta:
		ordering = ['-date', '-created_at']

	def __str__(self) -> str:
		return f'{self.record_type}: {self.amount} ({self.category})'

	def soft_delete(self):
		"""Mark the record as deleted instead of removing it from the database."""
		self.is_deleted = True
		self.deleted_at = timezone.now()
		self.save(update_fields=['is_deleted', 'deleted_at', 'updated_at'])
