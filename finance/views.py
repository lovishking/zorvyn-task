from decimal import Decimal

from django.db.models import Case, DecimalField, Sum, Value, When
from django.db.models.functions import TruncMonth
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from finance.models import FinancialRecord, User
from finance.permissions import IsAdminRole, IsAnalystOrAdmin, IsDashboardViewer
from finance.serializers import FinancialRecordSerializer, UserSerializer


class UserViewSet(viewsets.ModelViewSet):
	"""CRUD operations for user accounts.

	Restricted to Admin role only.  Supports creating users with
	hashed passwords, updating roles, and toggling active status.
	"""

	queryset = User.objects.all().order_by('id')
	serializer_class = UserSerializer
	permission_classes = [IsAuthenticated, IsAdminRole]


class FinancialRecordViewSet(viewsets.ModelViewSet):
	"""CRUD operations for financial records (income / expense).

	Read access → Analyst or Admin.
	Write access → Admin only.

	Supports filtering by record_type, category, date range, and
	created_by.  Search across category and notes.  Ordering by
	date, amount, or created_at.

	Records are soft-deleted: the DELETE action marks a record as
	deleted rather than removing it from the database.
	"""

	queryset = FinancialRecord.objects.select_related('created_by').all()
	serializer_class = FinancialRecordSerializer
	filterset_fields = {
		'record_type': ['exact'],
		'category': ['exact', 'icontains'],
		'date': ['exact', 'gte', 'lte'],
		'created_by': ['exact'],
	}
	search_fields = ['category', 'notes']
	ordering_fields = ['date', 'amount', 'created_at']

	def get_permissions(self):
		if self.action in {'list', 'retrieve'}:
			permission_classes = [IsAuthenticated, IsAnalystOrAdmin]
		else:
			permission_classes = [IsAuthenticated, IsAdminRole]
		return [permission() for permission in permission_classes]

	def perform_create(self, serializer):
		serializer.save(created_by=self.request.user)

	def perform_destroy(self, instance):
		"""Soft-delete the record instead of permanently removing it."""
		instance.soft_delete()


class DashboardSummaryView(APIView):
	"""Aggregated dashboard data for the finance system.

	Accessible by all authenticated users (Viewer, Analyst, Admin).
	Returns total income, total expenses, net balance, category-wise
	totals, monthly trends, and the 5 most recent records.

	Accepts optional ``start_date`` and ``end_date`` query parameters
	(format: ``YYYY-MM-DD``) to scope the data window.
	"""

	permission_classes = [IsAuthenticated, IsDashboardViewer]

	def get(self, request):
		start_date = request.query_params.get('start_date')
		end_date = request.query_params.get('end_date')

		queryset = FinancialRecord.objects.select_related('created_by').all()

		if start_date:
			parsed_start = parse_date(start_date)
			if not parsed_start:
				return Response(
					{'detail': 'Invalid start_date. Expected format: YYYY-MM-DD.'},
					status=status.HTTP_400_BAD_REQUEST,
				)
			queryset = queryset.filter(date__gte=parsed_start)

		if end_date:
			parsed_end = parse_date(end_date)
			if not parsed_end:
				return Response(
					{'detail': 'Invalid end_date. Expected format: YYYY-MM-DD.'},
					status=status.HTTP_400_BAD_REQUEST,
				)
			queryset = queryset.filter(date__lte=parsed_end)

		income_total = queryset.filter(record_type=FinancialRecord.RecordType.INCOME).aggregate(
			total=Sum('amount')
		)['total'] or Decimal('0')
		expense_total = queryset.filter(record_type=FinancialRecord.RecordType.EXPENSE).aggregate(
			total=Sum('amount')
		)['total'] or Decimal('0')

		category_totals = list(
			queryset.values('category', 'record_type').annotate(total=Sum('amount')).order_by('category')
		)

		monthly_trends = queryset.annotate(month=TruncMonth('date')).values('month').annotate(
			income=Sum(
				Case(
					When(record_type=FinancialRecord.RecordType.INCOME, then='amount'),
					default=Value(0),
					output_field=DecimalField(max_digits=12, decimal_places=2),
				)
			),
			expenses=Sum(
				Case(
					When(record_type=FinancialRecord.RecordType.EXPENSE, then='amount'),
					default=Value(0),
					output_field=DecimalField(max_digits=12, decimal_places=2),
				)
			),
		).order_by('month')

		monthly_output = []
		for month_item in monthly_trends:
			monthly_income = month_item['income'] or Decimal('0')
			monthly_expenses = month_item['expenses'] or Decimal('0')
			monthly_output.append(
				{
					'month': month_item['month'].strftime('%Y-%m') if month_item['month'] else None,
					'income': monthly_income,
					'expenses': monthly_expenses,
					'net': monthly_income - monthly_expenses,
				}
			)

		recent_activity_qs = queryset.order_by('-date', '-created_at')[:5]
		recent_activity = FinancialRecordSerializer(recent_activity_qs, many=True).data

		response_data = {
			'total_income': income_total,
			'total_expenses': expense_total,
			'net_balance': income_total - expense_total,
			'category_totals': category_totals,
			'monthly_trends': monthly_output,
			'recent_activity': recent_activity,
		}
		return Response(response_data, status=status.HTTP_200_OK)


class CurrentUserView(APIView):
	"""Returns the profile of the currently authenticated user."""

	permission_classes = [IsAuthenticated]

	def get(self, request):
		return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)
