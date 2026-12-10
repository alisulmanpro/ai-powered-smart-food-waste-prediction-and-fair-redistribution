from rest_framework import serializers
from .models import CollectionPlan

class CollectionPlanSerializer(serializers.ModelSerializer):
    donation_id = serializers.IntegerField(read_only=True)
    class Meta:
        model = CollectionPlan
        fields = "id donation_id assigned_to pickup_address deadline route_order distance_km travel_minutes route_status status outcome_notes created_at updated_at".split()
        read_only_fields = ["id", "donation_id", "route_status", "distance_km", "travel_minutes", "created_at", "updated_at"]

    def validate(self, attrs):
        if attrs.get("deadline", getattr(self.instance, "deadline", None)) <= __import__("django.utils.timezone", fromlist=["now"]).now():
            raise serializers.ValidationError({"deadline": "Deadline must be in the future."})
        return attrs
