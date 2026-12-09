from decimal import Decimal
from types import SimpleNamespace

from django.contrib.sessions.backends.db import SessionStore
from django.test import TestCase
from django.urls import reverse

from shop.models import Category, Product

from .cart import Cart


class CartTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Books', slug='books')
        self.product = Product.objects.create(
            category=self.category,
            name='Django for Beginners',
            slug='django-for-beginners',
            price=Decimal('19.99'),
        )

    def make_cart(self):
        return Cart(SimpleNamespace(session=SessionStore()))

    def test_add_update_remove_and_total(self):
        cart = self.make_cart()

        cart.add(self.product, quantity=2)
        cart.add(self.product, quantity=1)
        self.assertEqual(len(cart), 3)
        self.assertEqual(cart.get_total_price(), Decimal('59.97'))

        cart.add(self.product, quantity=4, overide_quantity=True)
        self.assertEqual(len(cart), 4)
        self.assertEqual(cart.get_total_price(), Decimal('79.96'))

        cart.remove(self.product)
        self.assertEqual(len(cart), 0)
        self.assertEqual(cart.get_total_price(), Decimal('0'))

    def test_iter_includes_product_and_calculated_prices(self):
        cart = self.make_cart()
        cart.add(self.product, quantity=3)

        item = next(iter(cart))

        self.assertEqual(item['product'], self.product)
        self.assertEqual(item['price'], Decimal('19.99'))
        self.assertEqual(item['total_price'], Decimal('59.97'))

    def test_clear_removes_cart_from_session(self):
        cart = self.make_cart()
        cart.add(self.product)

        cart.clear()

        self.assertNotIn('cart', cart.session)

    def test_add_view_updates_cart_and_rejects_invalid_quantity(self):
        url = reverse('cart:cart_add', args=[self.product.id])

        response = self.client.post(url, {'quantity': '2'})
        self.assertRedirects(response, reverse('cart:cart_detail'))
        self.assertEqual(len(Cart(self.client)), 2)

        response = self.client.post(url, {'quantity': '21'})
        self.assertRedirects(response, reverse('cart:cart_detail'))
        self.assertEqual(len(Cart(self.client)), 2)

    def test_cart_detail_displays_products_and_total(self):
        session = self.client.session
        session['cart'] = {
            str(self.product.id): {'quantity': 2, 'price': '19.99'}
        }
        session.save()

        response = self.client.get(reverse('cart:cart_detail'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertContains(response, '39.98')
