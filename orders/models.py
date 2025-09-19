from django.db import models
from shop.models import Product
from django.conf import settings

class Order(models.Model):
    # Define status choices
    STATUS_CHOICES = [
        ('processing', 'Processing'),      # Order received, payment confirmed
        ('preparing', 'Preparing'),         # Kitchen/Warehouse is preparing the order
        ('in_transit', 'In Transit'),       # Order is out for delivery
        ('delivered', 'Delivered'),         # Order successfully delivered
        ('pickup_ready', 'Ready for Pickup'), # Order ready for self-pickup
        ('completed', 'Completed'),         # Order picked up / delivery confirmed
        ('canceled', 'Canceled'),          # Order canceled
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, 
                             related_name='orders', 
                             on_delete=models.SET_NULL,
                             null=True, blank=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField()
    address = models.CharField(max_length=250)
    postal_code = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    paid = models.BooleanField(default=False)
    delivery_method = models.CharField(max_length=20, choices=[('delivery', 'Delivery'), ('pickup', 'Self-pickup')], default='delivery')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='processing')
    
    class Meta:
        ordering = ['-created']
        
        indexes = [
            models.Index(fields=['-created']),
        ]
    
    def __str__(self):
        return f'Order {self.id}'
    
    def get_total_cost(self):
        return sum(item.get_cost() for item in self.items.all())

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name='order_items', on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return str(self.id)

    def get_cost(self):
        return self.price * self.quantity