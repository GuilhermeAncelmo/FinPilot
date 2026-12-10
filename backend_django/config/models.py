import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class MonthlyRecurrence(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    request_id = models.UUIDField()
    payload = models.JSONField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "request_id"], name="unique_monthly_request_per_owner"),
        ]


class Transaction(models.Model):
    class Type(models.TextChoices):
        INCOME = "INCOME", "Receita"
        EXPENSE = "EXPENSE", "Despesa"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    description = models.CharField(max_length=255)
    date = models.DateField()
    type = models.CharField(max_length=7, choices=Type.choices)
    amount = models.DecimalField(max_digits=14, decimal_places=2,
                                 validators=[MinValueValidator(Decimal("0.01"))])
    fixed = models.BooleanField(default=False)
    category = models.CharField(max_length=100, blank=True)
    monthly_recurrence = models.ForeignKey(
        MonthlyRecurrence, null=True, blank=True, on_delete=models.SET_NULL,
    )

    class Meta:
        ordering = ["-date", "-id"]
        indexes = [models.Index(fields=["owner", "-date", "-id"])]


class Goal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=120)
    target = models.DecimalField(max_digits=14, decimal_places=2,
                                 validators=[MinValueValidator(Decimal("0.01"))])
    current = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"),
                                  validators=[MinValueValidator(Decimal("0.00"))])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(target__gt=0), name="goal_target_positive"),
            models.CheckConstraint(condition=models.Q(current__gte=0), name="goal_current_nonnegative"),
        ]
