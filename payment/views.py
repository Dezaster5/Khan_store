from django.shortcuts import render
import stripe # Import stripe library
from decimal import Decimal
from django.conf import settings
from django.shortcuts import render, redirect, reverse, get_object_or_404
from orders.models import Order
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt # To exempt webhook view from CSRF check
from orders.tasks import order_created_notification # Import the task

# Initialize Stripe with secret key and API version
stripe.api_key = settings.STRIPE_SECRET_KEY
stripe.api_version = settings.STRIPE_API_VERSION

def payment_process(request):
    order_id = request.session.get('order_id', None)
    if order_id is None:
        # Redirect to cart if no order_id in session (prevents direct access)
        return redirect(reverse('cart:cart_detail')) 
        
    order = get_object_or_404(Order, id=order_id)

    if request.method == 'POST':
        success_url = request.build_absolute_uri(reverse('payment:completed'))
        cancel_url = request.build_absolute_uri(reverse('payment:canceled'))

        # Prepare line items for Stripe Checkout session
        session_data = {
            'mode': 'payment',
            'client_reference_id': order.id,
            'success_url': success_url,
            'cancel_url': cancel_url,
            'line_items': []
        }
        for item in order.items.all():
            session_data['line_items'].append({
                'price_data': {
                    'unit_amount': int(item.price * Decimal('100')), # Amount in cents
                    'currency': 'usd', # Or your desired currency
                    'product_data': {
                        'name': item.product.name,
                    },
                },
                'quantity': item.quantity,
            })
        
        # Create Stripe Checkout session
        try:
            session = stripe.checkout.Session.create(**session_data)
            # Redirect to Stripe payment page
            return redirect(session.url, code=303) 
        except Exception as e:
            # Handle potential errors during session creation (log it, show error message)
            print(f"Error creating Stripe session: {e}") # Basic error logging
            return render(request, 'payment/error.html') # Create an error template

    else:
        # GET request: Show a confirmation/redirect page
        return render(request, 'payment/process.html', {'order': order})

def payment_completed(request):
    # Potentially retrieve order details based on session or webhook later
    # For now, just show a success message
    return render(request, 'payment/completed.html')

def payment_canceled(request):
    # Show cancellation message
    return render(request, 'payment/canceled.html')

@csrf_exempt # Stripe POST requests won't have a CSRF token
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    event = None
    webhook_secret = settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, webhook_secret
        )
    except ValueError as e:
        # Invalid payload
        print(f"Webhook Value Error: {e}")
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError as e:
        # Invalid signature
        print(f"Webhook Signature Error: {e}")
        return HttpResponse(status=400)

    # Handle the checkout.session.completed event
    if event.type == 'checkout.session.completed':
        session = event.data.object
        print(f"Webhook received: checkout.session.completed for session {session.id}")
        
        # Check if the payment was successful
        if session.mode == 'payment' and session.payment_status == 'paid':
            try:
                order_id = session.client_reference_id
                order = Order.objects.get(id=order_id)
            except Order.DoesNotExist:
                print(f"Error: Order {order_id} not found for session {session.id}")
                return HttpResponse(status=404) # Or log and return 200 to prevent Stripe retries
            
            # Mark order as paid
            order.paid = True
            # Optionally store stripe payment intent id
            # order.stripe_id = session.payment_intent
            order.save()
            print(f"Order {order_id} marked as paid.")
            
            # --- Trigger background task --- 
            order_created_notification.delay(order.id)
            print(f"Task order_created_notification queued for order {order_id}.")
            # -----------------------------
            
    else:
        print(f'Unhandled event type {event.type}')

    # Return a 200 response to acknowledge receipt of the event
    return HttpResponse(status=200)
