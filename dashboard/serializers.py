from rest_framework import serializers
from .models import Product, Job, JobItem, CalculationItem

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'name', 'category', 'quantity']


class JobItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobItem
        fields = ['id', 'description', 'quantity', 'size', 'notes']


class JobSerializer(serializers.ModelSerializer):
    items = JobItemSerializer(many=True, read_only=True)

    class Meta:
        model = Job
        fields = [
            'id',
            'customer_name',
            'address',
            'eircode',
            'phone',
            'email',
            'work_order_number',
            'quote_number',
            'house_type',
            'house_style',
            'wall_finish',
            'deposit_received',
            'man_hours_estimated',
            'man_hours_worked',
            'notes',
            'status',
            'date',
            'created_at',
            'crm_id',
            'items',
        ]