from decimal import Decimal, ROUND_DOWN

from rest_framework import generics, serializers

from .models import Goal


class GoalSerializer(serializers.ModelSerializer):
    remaining = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Goal
        fields = ["id", "name", "target", "current", "remaining", "progress"]

    def get_remaining(self, goal):
        return format(max(Decimal("0.00"), goal.target - goal.current), ".2f")

    def get_progress(self, goal):
        percentage = min(Decimal("100"), goal.current * 100 / goal.target)
        return format(percentage.quantize(Decimal("0.01"), rounding=ROUND_DOWN), ".2f")


class AccountGoals:
    serializer_class = GoalSerializer

    def get_queryset(self):
        return Goal.objects.filter(owner=self.request.user)


class GoalList(AccountGoals, generics.ListCreateAPIView):
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class GoalUpdate(AccountGoals, generics.UpdateAPIView):
    http_method_names = ["patch", "options"]
