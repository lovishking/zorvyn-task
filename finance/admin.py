from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from finance.models import FinancialRecord, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
	fieldsets = UserAdmin.fieldsets + (
		('Access', {'fields': ('role',)}),
	)
	list_display = ('username', 'email', 'role', 'is_active', 'is_staff')
	list_filter = ('role', 'is_active', 'is_staff')


@admin.register(FinancialRecord)
class FinancialRecordAdmin(admin.ModelAdmin):
	list_display = ('id', 'record_type', 'amount', 'category', 'date', 'created_by')
	list_filter = ('record_type', 'category', 'date')
	search_fields = ('category', 'notes', 'created_by__username')
