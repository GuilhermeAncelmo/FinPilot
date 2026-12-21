from django.urls import path
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView

from .goals import GoalList, GoalUpdate
from .session_views import CsrfView, LoginView, LogoutView, SessionView
from .neon_auth import NeonSessionView
from .auth_proxy import auth_proxy
from .views import HealthView
from .transactions import (
    Dashboard, ExpenseComparison, FuturePlanner, MonthlyRecurrenceCreate, RecurrenceManage,
    TransactionList, TransactionUpdate,
)


urlpatterns = [
    path("neondb/auth/<path:path>", auth_proxy),
    path("api/v1/goals/", never_cache(GoalList.as_view()), name="goals"),
    path("api/v1/goals/<uuid:pk>/", never_cache(GoalUpdate.as_view()), name="goal-update"),
    path("api/v1/insights/expenses/", never_cache(ExpenseComparison.as_view()), name="expense-comparison"),
    path("api/v1/transactions/", never_cache(TransactionList.as_view()), name="transactions"),
    path(
        "api/v1/transactions/recurrences/",
        never_cache(MonthlyRecurrenceCreate.as_view()),
        name="monthly-recurrences",
    ),
    path("api/v1/transactions/<uuid:pk>/", never_cache(TransactionUpdate.as_view()), name="transaction-update"),
    path(
        "api/v1/transactions/recurrences/<int:pk>/",
        never_cache(RecurrenceManage.as_view()), name="recurrence-manage",
    ),
    path("api/v1/dashboard/", never_cache(Dashboard.as_view()), name="dashboard"),
    path("api/v1/planner/", never_cache(FuturePlanner.as_view()), name="future-planner"),
    path("sessao/", never_cache(TemplateView.as_view(template_name="session.html")), name="session-page"),
    path("api/v1/auth/csrf/", never_cache(CsrfView.as_view()), name="auth-csrf"),
    path("api/v1/auth/login/", never_cache(LoginView.as_view()), name="auth-login"),
    path("api/v1/auth/neon-session/", never_cache(NeonSessionView.as_view()), name="auth-neon-session"),
    path("api/v1/auth/me/", never_cache(SessionView.as_view()), name="auth-me"),
    path("api/v1/auth/logout/", never_cache(LogoutView.as_view()), name="auth-logout"),
    path("api/v1/health/", HealthView.as_view(), name="health"),
]
