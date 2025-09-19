from django import forms
from .models import Order

class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['first_name', 'last_name', 'email', 'address', 
                  'postal_code', 'city', 'delivery_method']
        widgets = {
            'delivery_method': forms.RadioSelect
        } # Use radio buttons for delivery method 