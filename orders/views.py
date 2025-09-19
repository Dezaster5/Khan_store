from django.shortcuts import render, redirect
from .models import OrderItem
from .forms import OrderCreateForm
from cart.cart import Cart # Import the Cart class
from django.urls import reverse

# Create your views here.

def order_create(request):
    cart = Cart(request)
    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            # Use commit=False to get model instance without saving to DB yet
            order = form.save(commit=False) 
            if request.user.is_authenticated:
                order.user = request.user # Assign the logged-in user
            order.save() # Now save the order with the user assigned (if logged in)

            for item in cart:
                OrderItem.objects.create(order=order,
                                         product=item['product'],
                                         price=item['price'],
                                         quantity=item['quantity'])
            # Clear the cart
            cart.clear()
            # Store order_id in session
            request.session['order_id'] = order.id
            # Redirect to payment
            return redirect(reverse('payment:process'))
    else:
        # Pre-fill form if user is logged in? (Optional enhancement)
        # if request.user.is_authenticated:
        #     initial_data = {'first_name': request.user.first_name, ...}
        #     form = OrderCreateForm(initial=initial_data)
        # else:
        form = OrderCreateForm()
        
    return render(request, 'orders/order/create.html', {'cart': cart, 'form': form})
