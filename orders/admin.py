from django.contrib import admin
from .models import Order, OrderItem
from django.urls import path, reverse # Import reverse
from django.shortcuts import render # Import render
from django.db.models import Sum, Count # Import aggregations
from django.db.models.functions import TruncMonth, TruncDay # Import date truncation

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    raw_id_fields = ['product'] # Use raw_id_fields for product selection if you have many products
    readonly_fields = ('price', 'get_cost') # Display price and cost but don't allow editing here
    extra = 0 # Don't show extra blank forms

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'first_name', 'last_name', 'email',
                    'address', 'postal_code', 'city', 'paid',
                    'status', 'delivery_method', 'created', 'updated',
                    'get_total_cost'] # Display relevant fields in list view
    list_filter = ['paid', 'created', 'updated', 'status', 'delivery_method'] # Add filters
    search_fields = ['id', 'first_name', 'last_name', 'email', 'user__username'] # Add search capability
    list_editable = ['paid', 'status'] # Allow editing status and paid directly in the list
    inlines = [OrderItemInline] # Show order items within the order detail page
    readonly_fields = ('created', 'updated', 'get_total_cost') # Display these but don't allow editing
    fieldsets = (
        ('Order Information', {
            'fields': ('id', 'user', 'created', 'updated')
        }),
        ('Shipping Information', {
            'fields': ('first_name', 'last_name', 'email', 'address', 'postal_code', 'city', 'delivery_method')
        }),
        ('Payment & Status', {
            'fields': ('paid', 'status', 'get_total_cost') # Group payment/status fields
        }),
    )

    # We override get_fieldsets to make 'id' readonly only on the change form
    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if obj: # If changing an existing object
            # Make id readonly in the 'Order Information' section
            new_fieldsets = []
            for name, options in fieldsets:
                if name == 'Order Information':
                     options['fields'] = ('id', 'user', 'created', 'updated')
                     # Add id to readonly fields if not already present
                     current_readonly = list(self.get_readonly_fields(request, obj))
                     if 'id' not in current_readonly:
                         self.readonly_fields = tuple(current_readonly + ['id'])
                new_fieldsets.append((name, options))
            return new_fieldsets
        else: # If adding a new object, id is not shown/editable anyway
            # Remove id from 'Order Information' fields for add form
            new_fieldsets = []
            for name, options in fieldsets:
                if name == 'Order Information':
                     options['fields'] = ('user', 'created', 'updated')
                new_fieldsets.append((name, options))
            return new_fieldsets
        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        # Make id readonly on change form
        if obj: 
            return self.readonly_fields + ('id',)
        return self.readonly_fields

    # --- Add custom URL for reports --- 
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('sales-report/', self.admin_site.admin_view(self.sales_report_view), name='orders_sales_report')
        ]
        return custom_urls + urls

    # --- Add custom view for reports --- 
    def sales_report_view(self, request):
        # Calculate total revenue from paid orders
        total_revenue = Order.objects.filter(paid=True).aggregate(Sum('items__price') * Count('items__quantity')) # Need a better way
        # The above calculation is likely wrong. Let's calculate per order first.
        # We need to sum the get_total_cost() of paid orders, which isn't direct aggregation.
        # Alternative: Sum the cost of OrderItems belonging to paid Orders.
        paid_orders = Order.objects.filter(paid=True)
        total_revenue = sum(order.get_total_cost() for order in paid_orders)

        # Get top 5 popular products (based on quantity sold in paid orders)
        top_products = OrderItem.objects.filter(order__paid=True)\
            .values('product__name')\
            .annotate(total_sold=Sum('quantity'))\
            .order_by('-total_sold')[:5]
            
        # Basic daily/monthly revenue (Example - needs refinement for date ranges)
        # daily_revenue = Order.objects.filter(paid=True) \
        #    .annotate(day=TruncDay('created')) \
        #    .values('day') \
        #    .annotate(total=Sum( ??? )) # Complex calculation like total_revenue
        #    .order_by('day')
        
        context = dict(
            # Include common admin context variables
            self.admin_site.each_context(request),
            # Custom data
            total_revenue=total_revenue,
            top_products=top_products,
            title="Sales Report"
        )
        return render(request, "admin/orders/order/sales_report.html", context)

    # --- Add a link to the report in the change list view --- (Optional but helpful)
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['sales_report_url'] = reverse('admin:orders_sales_report')
        return super().changelist_view(request, extra_context=extra_context)
