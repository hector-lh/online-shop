from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from shop.models import Category, Product

from .models import Order, OrderItem


class OrderTests(TestCase):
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

    def test_order_and_order_item_costs(self):
        first_item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            price=Decimal('19.99'),
            quantity=2,
        )
        second_item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            price=Decimal('5.00'),
            quantity=1,
        )

        self.assertEqual(str(self.order), f'Order {self.order.id}')
        self.assertEqual(first_item.get_cost(), Decimal('39.98'))
        self.assertEqual(self.order.get_total_cost(), Decimal('44.98'))

    @patch('orders.views.order_created.delay')
    def test_order_create_saves_items_clears_cart_and_starts_task(self, delay):
        session = self.client.session
        session['cart'] = {
            str(self.product.id): {'quantity': 2, 'price': '19.99'} # type: ignore
        }
        session.save()

        response = self.client.post(
            reverse('orders:order_create'),
            {
                'first_name': 'Grace',
                'last_name': 'Hopper',
                'email': 'grace@example.com',
                'address': '2 Compiler Lane',
                'postal_code': '54321',
                'city': 'Arlington',
            },
        )

        created_order = Order.objects.get(email='grace@example.com')
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], reverse('payment:process'))
        self.assertEqual(created_order.items.count(), 1) # type: ignore
        item = created_order.items.get()
        self.assertEqual(item.product, self.product)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.price, Decimal('19.99'))
        self.assertNotIn('cart', self.client.session)
        self.assertEqual(self.client.session['order_id'], created_order.id)
        delay.assert_called_once_with(created_order.id)

    def test_invalid_order_form_does_not_create_order(self):
        response = self.client.post(
            reverse('orders:order_create'),
            {
                'first_name': 'Grace',
                'last_name': 'Hopper',
                'email': 'not-an-email',
                'address': '2 Compiler Lane',
                'postal_code': '54321',
                'city': 'Arlington',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.count(), 1)
        self.assertTrue(response.context['form'].errors)
