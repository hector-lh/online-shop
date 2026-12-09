from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Category, Product


class CategoryTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Books', slug='books')

    def test_string_representation_and_absolute_url(self):
        self.assertEqual(str(self.category), 'Books')
        self.assertEqual(
            self.category.get_absolute_url(),
            reverse('shop:product_list_by_category', args=['books']),
        )


class ProductCatalogTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Books', slug='books')
        self.product = Product.objects.create(
            category=self.category,
            name='Django for Beginners',
            slug='django-for-beginners',
            price=Decimal('19.99'),
        )
        self.unavailable_product = Product.objects.create(
            category=self.category,
            name='Unavailable Book',
            slug='unavailable-book',
            price=Decimal('10.00'),
            available=False,
        )

    def test_product_string_representation_and_absolute_url(self):
        self.assertEqual(str(self.product), 'Django for Beginners')
        self.assertEqual(
            self.product.get_absolute_url(),
            reverse(
                'shop:product_detail',
                args=[self.product.id, self.product.slug], # type: ignore
            ),
        )

    def test_product_list_shows_available_products_only(self):
        response = self.client.get(reverse('shop:product_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertNotContains(response, self.unavailable_product.name)

    def test_category_product_list_filters_products(self):
        response = self.client.get(
            reverse('shop:product_list_by_category', args=['books'])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['category'], self.category)
        self.assertQuerySetEqual(
            response.context['products'],
            [self.product],
        )

    def test_unknown_category_returns_not_found(self):
        response = self.client.get(
            reverse('shop:product_list_by_category', args=['unknown'])
        )

        self.assertEqual(response.status_code, 404)

    def test_product_detail_shows_available_product_only(self):
        url = reverse(
            'shop:product_detail',
            args=[self.product.id, self.product.slug], # type: ignore
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertEqual(response.context['product'], self.product)

        unavailable_url = reverse(
            'shop:product_detail',
            args=[self.unavailable_product.id, self.unavailable_product.slug], # type: ignore
        )
        self.assertEqual(self.client.get(unavailable_url).status_code, 404)
