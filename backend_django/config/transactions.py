import re
from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.utils.timezone import localdate
from django.shortcuts import get_object_or_404
from rest_framework import generics, serializers, status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MonthlyRecurrence, Transaction


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ["id", "description", "amount", "date", "type", "fixed", "category", "monthly_recurrence"]
        read_only_fields = ["monthly_recurrence"]


class TransactionPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class TransactionList(generics.ListCreateAPIView):
    serializer_class = TransactionSerializer
    pagination_class = TransactionPagination

    def get_queryset(self):
        rows = Transaction.objects.filter(owner=self.request.user)
        kind = self.request.query_params.get("type")
        if kind is None:
            return rows
        if kind not in Transaction.Type.values:
            raise ValidationError({"type": "Tipo inválido."})
        return rows.filter(type=kind)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class TransactionUpdateSerializer(TransactionSerializer):
    class Meta(TransactionSerializer.Meta):
        read_only_fields = [*TransactionSerializer.Meta.read_only_fields, "type"]


class TransactionUpdate(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TransactionUpdateSerializer
    http_method_names = ["patch", "delete", "options"]

    def get_queryset(self):
        return Transaction.objects.select_for_update().filter(owner=self.request.user)

    @transaction.atomic
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @transaction.atomic
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)


def shift_month(month, offset):
    year, index = divmod(month.year * 12 + month.month - 1 + offset, 12)
    return date(year, index + 1, 1)


class MonthlyRecurrenceSerializer(TransactionSerializer):
    repeat_until = serializers.DateField()
    request_id = serializers.UUIDField()

    class Meta(TransactionSerializer.Meta):
        fields = [*TransactionSerializer.Meta.fields, "repeat_until", "request_id"]

    def validate(self, attrs):
        start = attrs["date"]
        end = attrs["repeat_until"]
        if end < start:
            raise ValidationError({"repeat_until": "O fim deve ser igual ou posterior à primeira data."})
        if (end.year - start.year) * 12 + end.month - start.month >= 120:
            raise ValidationError({"repeat_until": "A repetição aceita até 120 meses de calendário."})
        return attrs


class MonthlyRecurrenceCreate(APIView):
    @transaction.atomic
    def post(self, request):
        serializer = MonthlyRecurrenceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fields = dict(serializer.validated_data)
        request_id = fields.pop("request_id")
        end = fields.pop("repeat_until")
        start = fields.pop("date")
        payload = dict(serializer.data)
        payload.pop("monthly_recurrence", None)
        recurrence, created = MonthlyRecurrence.objects.get_or_create(
            owner=request.user, request_id=request_id, defaults={"payload": payload},
        )
        if not created:
            if recurrence.payload != payload:
                return Response(
                    {"detail": "Esta solicitação já foi usada com outros dados."},
                    status=status.HTTP_409_CONFLICT,
                )
            return Response({"count": recurrence.transaction_set.count()})

        month_count = (end.year - start.year) * 12 + end.month - start.month + 1
        rows = []
        for offset in range(month_count):
            month = shift_month(start, offset)
            due = month.replace(day=min(start.day, monthrange(month.year, month.month)[1]))
            if due <= end:
                rows.append(Transaction(
                    owner=request.user, monthly_recurrence=recurrence, date=due, **fields,
                ))
        Transaction.objects.bulk_create(rows)
        return Response({"count": len(rows)}, status=status.HTTP_201_CREATED)


class RecurrencePeriodSerializer(serializers.Serializer):
    from_date = serializers.DateField()

    def validate_from_date(self, value):
        if value < localdate():
            raise ValidationError("Informe hoje ou uma data futura.")
        return value


class RecurrenceChangeSerializer(RecurrencePeriodSerializer):
    action = serializers.ChoiceField(choices=["update", "cancel"])
    confirmed_ids = serializers.ListField(child=serializers.UUIDField(), min_length=1, max_length=120)
    amount = serializers.DecimalField(
        max_digits=14, decimal_places=2, min_value=Decimal("0.01"), required=False,
    )

    def validate(self, attrs):
        if attrs["action"] == "update" and "amount" not in attrs:
            raise ValidationError({"amount": "Informe o novo valor."})
        return attrs


class RecurrenceManage(APIView):
    def get(self, request, pk):
        recurrence = get_object_or_404(MonthlyRecurrence, pk=pk, owner=request.user)
        fields = RecurrencePeriodSerializer(data={
            "from_date": request.query_params.get("from_date"),
        })
        fields.is_valid(raise_exception=True)
        rows = recurrence.transaction_set.filter(
            owner=request.user, date__gte=fields.validated_data["from_date"],
        ).order_by("date", "id")
        return Response({"occurrences": TransactionSerializer(rows, many=True).data})

    @transaction.atomic
    def post(self, request, pk):
        recurrence = get_object_or_404(
            MonthlyRecurrence.objects.select_for_update(), pk=pk, owner=request.user,
        )
        fields = RecurrenceChangeSerializer(data=request.data)
        fields.is_valid(raise_exception=True)
        data = fields.validated_data
        rows = Transaction.objects.filter(
            owner=request.user, monthly_recurrence=recurrence, date__gte=data["from_date"],
        )
        ids = list(rows.select_for_update().values_list("id", flat=True))
        if set(ids) != set(data["confirmed_ids"]):
            return Response(
                {"detail": "As ocorrências mudaram. Consulte o período novamente."},
                status=status.HTTP_409_CONFLICT,
            )
        if data["action"] == "cancel":
            rows.filter(id__in=ids).delete()
        else:
            rows.filter(id__in=ids).update(amount=data["amount"])
        return Response({"count": len(ids)})


class ExpenseComparison(APIView):
    def get(self, request):
        end = localdate().replace(day=1)
        previous = shift_month(end, -2)
        latest = shift_month(end, -1)
        groups = (Transaction.objects.filter(owner=request.user, type=Transaction.Type.EXPENSE,
                                             date__gte=previous, date__lt=end)
                  .values("category").annotate(
                      previous_total=Sum("amount", filter=Q(date__lt=latest), default=0),
                      latest_total=Sum("amount", filter=Q(date__gte=latest), default=0),
                  ).order_by("-latest_total", "category"))
        return Response({
            "previousMonth": previous.isoformat()[:7], "latestMonth": latest.isoformat()[:7],
            "categories": [
                {"category": row["category"], "previous": format(row["previous_total"], ".2f"),
                 "latest": format(row["latest_total"], ".2f"),
                 "difference": format(row["latest_total"] - row["previous_total"], ".2f")}
                for row in groups
            ],
        })


class FuturePlanner(APIView):
    def get(self, request):
        start = shift_month(localdate(), 1)
        end = shift_month(start, 4)
        groups = (
            Transaction.objects.filter(owner=request.user, date__gte=start, date__lt=end)
            .annotate(month=TruncMonth("date"))
            .values("month", "type")
            .annotate(total=Sum("amount"))
            .order_by("month")
        )
        totals = defaultdict(dict)
        for group in groups:
            totals[group["month"]][group["type"]] = group["total"]

        months = []
        for month, amounts in totals.items():
            income = amounts.get(Transaction.Type.INCOME, Decimal(0))
            expenses = amounts.get(Transaction.Type.EXPENSE, Decimal(0))
            months.append({
                "month": month.isoformat()[:7],
                "income": format(income, ".2f"),
                "expenses": format(expenses, ".2f"),
                "balance": format(income - expenses, ".2f"),
            })
        return Response({"months": months})


class Dashboard(APIView):
    def get(self, request):
        key = request.query_params.get("month", localdate().isoformat()[:7])
        try:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", key):
                raise ValueError
            month = date.fromisoformat(key + "-01")
            months = [shift_month(month, i) for i in range(-5, 1)]
            end = shift_month(month, 1)
        except ValueError:
            raise ValidationError({"month": "Mês inválido."})

        rows = Transaction.objects.filter(owner=request.user, date__lt=end)
        groups = (rows.filter(date__gte=months[0]).order_by()
                  .annotate(period=TruncMonth("date"))
                  .values("period", "type", "fixed").annotate(total=Sum("amount")))
        totals = defaultdict(Decimal)
        split = defaultdict(Decimal)
        for group in groups:
            totals[group["period"], group["type"]] += group["total"]
            if group["period"] == month:
                split[group["type"], group["fixed"]] = group["total"]

        income, expenses = totals[month, "INCOME"], totals[month, "EXPENSE"]
        summary = {
            "balance": income - expenses, "totalIncome": income, "totalExpenses": expenses,
            "fixedIncome": split["INCOME", True], "variableIncome": split["INCOME", False],
            "fixedExpenses": split["EXPENSE", True], "variableExpenses": split["EXPENSE", False],
        }
        return Response({
            "month": key,
            "summary": {name: format(value, ".2f") for name, value in summary.items()},
            "chartData": [
                {"month": period.isoformat()[:7], "income": format(totals[period, "INCOME"], ".2f"),
                 "expenses": format(totals[period, "EXPENSE"], ".2f")}
                for period in months
            ],
            "recentTransactions": TransactionSerializer(rows.filter(date__gte=month)[:10], many=True).data,
        })
