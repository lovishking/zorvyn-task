from django.urls import include, path
from rest_framework.authtoken.views import obtain_auth_token
from rest_framework.routers import DefaultRouter

from finance.views import CurrentUserView, DashboardSummaryView, FinancialRecordViewSet, UserViewSet

router = DefaultRouter()
router.register('users', UserViewSet, basename='user')
router.register('records', FinancialRecordViewSet, basename='record')

urlpatterns = [
    path('', include(router.urls)),
    path('auth/token/', obtain_auth_token, name='auth-token'),
    path('auth/session/', include('rest_framework.urls', namespace='rest_framework')),
    path('auth/me/', CurrentUserView.as_view(), name='auth-me'),
    path('dashboard/summary/', DashboardSummaryView.as_view(), name='dashboard-summary'),
]
