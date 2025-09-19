from celery import shared_task
from django.core.mail import send_mail
from .models import Order
import time # For simulating work

@shared_task
def order_created_notification(order_id):
    """
    Task to send an e-mail notification when an order is 
    successfully created (or paid).
    """
    try:
        order = Order.objects.get(id=order_id)
    except Order.DoesNotExist:
        print(f"Task error: Order {order_id} not found.")
        return False
        
    subject = f'Order nr. {order.id} - {order.first_name} {order.last_name}'
    message = (
        f'Dear {order.first_name},\n\n'
        f'You have successfully placed an order. Your order ID is {order.id}.\n'
        f'Order Status: {order.get_status_display()}\n'
        # Add more order details if needed
        f'\nThank you for shopping with us!'
    )
    mail_sent = send_mail(subject,
                          message,
                          'penxren20052110@gmail.com', # Replace with your "from" email
                          [order.email])
                          
    # Simulate some work
    print(f"Simulating sending email for order {order_id}...")
    time.sleep(2) 
    
    if mail_sent:
        print(f"Email sent successfully for order {order_id}.")
    else:
        print(f"Failed to send email for order {order_id}.")
        
    return mail_sent 