from django.shortcuts import render, get_object_or_404
from .models import Category, Product
from cart.forms import CartAddProductForm
from django.contrib.auth.forms import UserCreationForm
from django.urls import reverse_lazy
from django.views import generic
from django.contrib.auth.decorators import login_required
from orders.models import Order

def product_list(request, category_slug=None):
    category = None
    categories = Category.objects.all()
    products = Product.objects.filter(available=True)
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    return render(request, 'shop/product/list.html',
                    {'category': category,
                    'categories': categories,
                    'products': products})

def product_detail(request, id, slug):
    product = get_object_or_404(Product, id=id, slug=slug, available=True)
    cart_product_form = CartAddProductForm()
    return render(request, 'shop/product/detail.html',
                    {'product': product,
                    'cart_product_form': cart_product_form})

# Registration View (using class-based view for simplicity)
class SignUpView(generic.CreateView):
    form_class = UserCreationForm
    success_url = reverse_lazy('login') # Redirect to login page on successful registration
    template_name = 'registration/register.html' # Use the template we'll create

# Profile View
@login_required # Decorator to ensure user is logged in
def profile(request):
    user_orders = Order.objects.filter(user=request.user).prefetch_related('items', 'items__product') # Get orders for the current user
    return render(request, 'shop/profile.html', {'orders': user_orders})