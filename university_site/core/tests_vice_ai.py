"""معاونت هوش مصنوعی و نوآوری: محتوا، منو و صفحهٔ محصولات."""
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

from core.models import ViceAchievement, VicePresidency
from core.vices import AI_SECTIONS, build


class AiViceTests(TestCase):
    def setUp(self):
        cache.clear()
        self.vice = VicePresidency.objects.get(vice_type='ai_innovation')
        self.url = reverse('core:vice_detail', args=['ai_innovation'])

    def test_content_is_seeded(self):
        kinds = list(self.vice.units.values_list('kind', flat=True))
        self.assertEqual(
            [kinds.count(k) for k in ('group', 'lab', 'program', 'core')],
            [12, 6, 3, 4])
        self.assertEqual(self.vice.projects.count(), 10)

    def test_page_shows_everything_and_every_menu_anchor_exists(self):
        html = self.client.get(self.url).content.decode()
        for unit in self.vice.units.all():
            self.assertIn(unit.name, html)
        for product in self.vice.projects.all():
            self.assertIn(product.get_absolute_url(), html)
        for _title, anchor in AI_SECTIONS:
            self.assertIn('id="%s"' % anchor, html)

    def test_every_product_page_opens_and_has_its_image(self):
        for product in self.vice.projects.all():
            with self.subTest(product=product.slug):
                self.assertTrue(finders.find(product.default_image))
                page = self.client.get(product.get_absolute_url())
                self.assertContains(page, product.title)
                self.assertContains(page, product.image_url)

    def test_menu_has_it_last_with_short_children(self):
        row = build()[-1]
        self.assertEqual(row['label'], 'معاونت هوش مصنوعی و نوآوری')
        self.assertEqual(len(row['children']), len(AI_SECTIONS))

    def test_nameless_deputy_is_not_listed_as_a_person(self):
        page = self.client.get(reverse('core:presidency'))
        self.assertNotIn(self.vice, page.context['deputies'])

    def test_hidden_or_unknown_product_is_404(self):
        product = self.vice.projects.first()
        ViceAchievement.objects.filter(pk=product.pk).update(is_active=False)
        self.assertEqual(
            self.client.get(product.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(self.url + 'nope/').status_code, 404)
