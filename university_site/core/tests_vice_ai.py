"""مرکز هوش مصنوعی و نوآوری: محتوا، جایگاه در منو و صفحهٔ محصولات."""
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models import ViceAchievement, VicePresidency
from core.vices import build


class AiViceTests(TestCase):
    def setUp(self):
        cache.clear()
        self.vice = VicePresidency.objects.get(vice_type='ai_innovation')
        self.url = reverse('core:ai_center')

    def test_content_is_seeded(self):
        kinds = list(self.vice.units.values_list('kind', flat=True))
        self.assertEqual(
            [kinds.count(k) for k in ('group', 'lab', 'program', 'core')],
            [12, 6, 3, 4])
        self.assertEqual(self.vice.projects.count(), 10)

    def test_page_shows_everything(self):
        html = self.client.get(self.url).content.decode()
        for unit in self.vice.units.all():
            self.assertIn(unit.name, html)
        for product in self.vice.projects.all():
            self.assertIn(product.get_absolute_url(), html)
        self.assertIn('<h1>مرکز هوش مصنوعی و نوآوری</h1>', html)
        self.assertNotIn('معاونت هوش مصنوعی', html)

    def test_every_product_page_opens_and_has_its_image(self):
        for product in self.vice.projects.all():
            with self.subTest(product=product.slug):
                self.assertTrue(finders.find(product.default_image))
                page = self.client.get(product.get_absolute_url())
                self.assertContains(page, product.title)
                self.assertContains(page, product.image_url)

    def test_it_sits_under_presidency_not_the_vices(self):
        self.assertNotIn('ai_innovation', [row['key'] for row in build()])
        html = self.client.get(reverse('core:home')).content.decode()
        start = html.index('href="%s"' % reverse('core:presidency_office'))
        vices = html.index('nav-dd-vices')
        self.assertIn(self.url, html[start:vices])
        listing = self.client.get(reverse('core:vices_list')).content.decode()
        self.assertEqual(listing.count(self.url), 1)      # فقط منوی بالا

    def test_old_vice_links_redirect(self):
        self.assertRedirects(
            self.client.get(reverse('core:vice_detail', args=['ai_innovation'])),
            self.url, status_code=301)
        product = self.vice.projects.first()
        self.assertRedirects(
            self.client.get(reverse('core:vice_product',
                                    args=['ai_innovation', product.slug])),
            product.get_absolute_url(), status_code=301)

    def test_its_head_is_not_listed_as_a_deputy(self):
        VicePresidency.objects.filter(pk=self.vice.pk).update(full_name='دکتر تست')
        page = self.client.get(reverse('core:presidency'))
        self.assertNotIn(self.vice, page.context['deputies'])

    def test_nameless_deputy_is_not_listed_as_a_person(self):
        page = self.client.get(reverse('core:presidency'))
        self.assertNotIn(self.vice, page.context['deputies'])

    def test_hidden_or_unknown_product_is_404(self):
        product = self.vice.projects.first()
        ViceAchievement.objects.filter(pk=product.pk).update(is_active=False)
        self.assertEqual(
            self.client.get(product.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(self.url + 'nope/').status_code, 404)
