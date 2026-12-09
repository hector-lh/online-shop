from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from orders.models import Order, OrderItem
from shop.models import Category, Product


class PaymentTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name='Books', slug='books')
        self.product = Product.objects.create(
            category=category,
            name='Django for Beginners',
            slug='django-for-beginners',
            price=Decimal('19.99'),
        )
        self.order = Order.objects.create(
            first_name='Ada',
            last_name='Lovelace',
            email='ada@example.com',
            address='1 Analytical Engine Way',
            postal_code='12345',
            city='London',
        )
        OrderItem.objects.create(
            order=self.order,
            product=self.product,
            price=Decimal('19.99'),
            quantity=2,
        )

    def set_order_in_session(self):
        session = self.client.session
        session['order_id'] = self.order.id # type: ignore
        session.save()

    def test_payment_process_displays_order(self):
        self.set_order_in_session()

        response = self.client.get(reverse('payment:process'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertEqual(response.context['order'], self.order)

    @patch(
        'payment.views.stripe.checkout.Session.create',
        return_value=SimpleNamespace(url='https://checkout.example/session'),
    )
    def test_payment_process_creates_checkout_session(self, create_session):
        self.set_order_in_session()

        response = self.client.post(reverse('payment:process'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response['Location'],
            'https://checkout.example/session',
        )
        create_session.assert_called_once_with(
            mode='payment',
            client_reference_id=self.order.id, # type: ignore
            success_url='http://testserver/payment/completed/',
            cancel_url='http://testserver/payment/canceled/',
            line_items=[
                {
                    'price_data': {
                        'unit_amount': 1999,
                        'currency': 'usd',
                        'product_data': {'name': self.product.name},
                    },
                    'quantity': 2,
                }
            ],
        )

    def test_payment_process_without_order_returns_not_found(self):
        response = self.client.get(reverse('payment:process'))

        self.assertEqual(response.status_code, 404)

    def test_payment_result_pages_render(self):
        for page in ('completed', 'canceled'):
            with self.subTest(page=page):
                response = self.client.get(
                    reverse(f'payment:{page}')
                )
                self.assertEqual(response.status_code, 200)
