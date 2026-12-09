from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from .session_views import CsrfView, LoginView, LogoutView, SessionView
from .views import HealthView
from .transactions import Dashboard, ExpenseComparison, TransactionList


urlpatterns = [
    path("api/v1/insights/expenses/", never_cache(ExpenseComparison.as_view()), name="expense-comparison"),
    path("api/v1/transactions/", never_cache(TransactionList.as_view()), name="transactions"),
    path("api/v1/dashboard/", never_cache(Dashboard.as_view()), name="dashboard"),
    path("sessao/", never_cache(TemplateView.as_view(template_name="session.html")), name="session-page"),
    path("api/v1/auth/csrf/", never_cache(CsrfView.as_view()), name="auth-csrf"),
    path("api/v1/auth/login/", never_cache(LoginView.as_view()), name="auth-login"),
    path("api/v1/auth/me/", never_cache(SessionView.as_view()), name="auth-me"),
    path("api/v1/auth/logout/", never_cache(LogoutView.as_view()), name="auth-logout"),
    path("api/v1/health/", HealthView.as_view(), name="health"),
]
