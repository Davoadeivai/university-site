"""منو: گالری به فوتر، معاونت‌ها تودرتو، و آیتم شوراها."""
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase

from core.vices import _vice_url
from django.urls import reverse

from core.models import Council


class GalleryMovedToFooterTests(TestCase):
    """گالری از نوار بالا برداشته شد؛ تنها راهش فوتر است."""

    def setUp(self):
        cache.clear()

    def _page(self):
        return self.client.get(reverse('core:home')).content.decode()

    def _nav(self):
        return self._page().split('id="mainNav"')[1].split('</nav>')[0]

    def _footer(self):
        return self._page().split('</nav>')[-1]

    def test_it_is_gone_from_the_navbar(self):
        self.assertNotIn('گالری تصاویر', self._nav())

    def test_it_is_reachable_from_the_footer(self):
        footer = self._footer()
        self.assertIn('گالری تصاویر', footer)
        self.assertIn(reverse('core:gallery'), footer)

    def test_the_gallery_page_still_works(self):
        self.assertEqual(
            self.client.get(reverse('core:gallery')).status_code, 200)

    def test_admin_links_do_not_push_the_gallery_out(self):
        """اگر مدیر «دسترسی سریع» را پر کند، گالری نباید گم شود."""
        from core.models import QuickLink

        for index in range(4):
            QuickLink.objects.create(
                title='لینک %d' % index, url='https://example.org/%d' % index,
                category='quick_access', is_active=True)
        cache.clear()
        footer = self._footer()
        self.assertIn('لینک 0', footer)
        self.assertIn('گالری تصاویر', footer)


class CouncilMenuTests(TestCase):
    """آیتم شوراها، میان معاونت‌ها و دانشکده‌ها."""

    def setUp(self):
        cache.clear()
        names = ('شورای موسسه', 'شورای فرهنگی', 'کمیته انضباطی')
        for index, name in enumerate(names, start=1):
            Council.objects.create(
                name=name, slug='c%d' % index, order=index, is_active=True)

    def _nav(self):
        html = self.client.get(reverse('core:home')).content.decode()
        return html.split('id="mainNav"')[1].split('</nav>')[0]

    def test_the_item_exists(self):
        nav = self._nav()
        self.assertIn('شوراها', nav)
        self.assertIn(reverse('core:councils'), nav)

    def test_it_sits_between_deputies_and_faculties(self):
        nav = self._nav()
        deputies = nav.index('fa-users-cog')
        councils = nav.index(reverse('core:councils'))
        faculties = nav.index(reverse('academics:departments'))
        self.assertLess(deputies, councils)
        self.assertLess(councils, faculties)

    def test_each_council_is_listed(self):
        nav = self._nav()
        for name in ('شورای موسسه', 'شورای فرهنگی', 'کمیته انضباطی'):
            self.assertIn(name, nav)

    def _councils_menu(self):
        """فقط زیرمنوی شوراها.

        نام بعضی شوراها در زیرمنوی معاونت دانشجویی هم می‌آید — چارت
        سازمانی آن‌ها را همان‌جا گذاشته — پس جست‌وجو در کل نوار،
        غیرفعال‌شدنشان را نشان نمی‌دهد.
        """
        nav = self._nav()
        return nav.split(reverse('core:councils'))[1].split('</ul>')[0]

    def test_an_inactive_council_is_left_out(self):
        Council.objects.filter(slug='c2').update(is_active=False)
        cache.clear()
        self.assertNotIn('شورای فرهنگی', self._councils_menu())

    def test_no_councils_still_leaves_a_usable_item(self):
        Council.objects.all().delete()
        cache.clear()
        nav = self._nav()
        self.assertIn(reverse('core:councils'), nav)
        self.assertIn('فهرست شوراها', nav)


class CouncilPageTests(TestCase):
    """صفحهٔ شوراها و صفحهٔ هر شورا."""

    def setUp(self):
        cache.clear()
        self.council = Council.objects.create(
            name='شورای موسسه', slug='shora', order=1, is_active=True,
            short_description='بالاترین رکن تصمیم‌گیری.',
            head='دکتر حسن فارسیجانی',
            duties='تصویب بودجه\nنظارت بر مصوبات',
            members='دکتر الف — رئیس\nدکتر ب — دبیر')

    def test_the_list_opens(self):
        self.assertEqual(
            self.client.get(reverse('core:councils')).status_code, 200)

    def test_the_list_shows_each_council(self):
        html = self.client.get(reverse('core:councils')).content.decode()
        self.assertIn('شورای موسسه', html)
        self.assertIn('بالاترین رکن تصمیم‌گیری.', html)

    def test_the_detail_opens(self):
        self.assertEqual(
            self.client.get(self.council.get_absolute_url()).status_code, 200)

    def test_duties_are_split_by_line(self):
        html = self.client.get(self.council.get_absolute_url()).content.decode()
        block = html.split('council-duties')[1].split('</ul>')[0]
        self.assertEqual(block.count('<li>'), 2)

    def test_members_are_split_by_line(self):
        html = self.client.get(self.council.get_absolute_url()).content.decode()
        block = html.split('council-members')[1].split('</ul>')[0]
        self.assertIn('دکتر الف', block)

    def test_the_stacked_cards_do_not_take_the_whole_column(self):
        """uni-card سراسری height:100% دارد و کارت اعضا روی فوتر می‌افتاد."""
        html = self.client.get(self.council.get_absolute_url()).content.decode()
        self.assertNotIn('class="uni-card p-4', html)
        self.assertEqual(html.count('uni-card council-panel'), 3)

    def test_an_empty_council_says_so_instead_of_showing_nothing(self):
        bare = Council.objects.create(
            name='شورای خالی', slug='khali', order=2, is_active=True)
        html = self.client.get(bare.get_absolute_url()).content.decode()
        self.assertIn('هنوز ثبت نشده', html)

    def test_an_inactive_council_is_not_reachable(self):
        self.council.is_active = False
        self.council.save(update_fields=['is_active'])
        self.assertEqual(
            self.client.get(self.council.get_absolute_url()).status_code, 404)

    def test_the_breadcrumb_leads_back(self):
        html = self.client.get(self.council.get_absolute_url()).content.decode()
        crumbs = html.split('<ol class="breadcrumb">')[1].split('</ol>')[0]
        self.assertIn(reverse('core:councils'), crumbs)

    def test_the_migration_brings_the_councils_along(self):
        """سرور ترمینال ندارد؛ خود migrate باید شوراها را ثبت کند."""
        seeded = set(Council.objects.values_list('slug', flat=True))
        self.assertIn('shoraye-daneshgah', seeded)
        self.assertIn('hayat-raeise', seeded)
        self.assertTrue(
            Council.objects.get(slug='hayat-raeise').member_list)

    def test_the_seeder_records_the_councils_of_the_document(self):
        from io import StringIO

        from django.core.management import call_command

        Council.objects.all().delete()
        call_command('seed_councils', stdout=StringIO())
        names = set(Council.objects.values_list('name', flat=True))
        self.assertEqual(names, {
            'هیات رئیسه',
            'شورای دانشگاه',
            'شورای آموزشی و تحصیلات تکمیلی',
            'شورای پژوهش و فناوری',
            'شورای دانشجویی و فرهنگی و اجتماعی',
        })

    def test_the_seeder_records_the_members_of_each_council(self):
        """اسم اعضا از سند می‌آید؛ صفحهٔ شورا نباید خالی بماند."""
        from io import StringIO

        from django.core.management import call_command

        Council.objects.all().delete()
        call_command('seed_councils', stdout=StringIO())
        research = Council.objects.get(slug='shoraye-pazhoohesh')
        self.assertEqual(len(research.member_list), 5)
        self.assertIn('مهندس فاطمه نمازی', research.member_list)
        for council in Council.objects.all():
            self.assertTrue(council.member_list, council.name)

    def test_the_seeder_does_not_overwrite_edits(self):
        from io import StringIO

        from django.core.management import call_command

        call_command('seed_councils', stdout=StringIO())
        target = Council.objects.get(slug='shoraye-daneshgah')
        target.short_description = 'متن دست‌نویس مدیر'
        target.save(update_fields=['short_description'])
        call_command('seed_councils', stdout=StringIO())
        target.refresh_from_db()
        self.assertEqual(target.short_description, 'متن دست‌نویس مدیر')

    def test_replace_retires_councils_outside_the_document(self):
        """شورایی که در سند نیست، با --replace از فهرست بیرون می‌رود."""
        from io import StringIO

        from django.core.management import call_command

        old = Council.objects.create(
            name='شورای قدیمی', slug='ghadimi', order=9, is_active=True)
        call_command('seed_councils', '--replace', stdout=StringIO())
        old.refresh_from_db()
        self.assertFalse(old.is_active)
        self.assertTrue(
            Council.objects.get(slug='shoraye-daneshgah').is_active)


class NestedDeputyMenuTests(TestCase):
    """زیرشاخه‌های پنج معاونت با هم باز بودند و منو سی‌ردیفه می‌شد."""

    def setUp(self):
        cache.clear()

    def _nav(self):
        html = self.client.get(reverse('core:home')).content.decode()
        return html.split('id="mainNav"')[1].split('</nav>')[0]

    def test_children_sit_in_their_own_list(self):
        self.assertIn('vice-sub', self._nav())

    def test_each_deputy_with_children_gets_a_toggle(self):
        nav = self._nav()
        self.assertEqual(nav.count('vice-toggle'),
                         nav.count('<ul class="vice-sub">'))

    def test_the_toggle_says_whether_it_is_open(self):
        self.assertIn('aria-expanded="false"', self._nav())

    def test_the_toggle_is_labelled(self):
        """دکمه‌ای که فقط یک فلش است، برای صفحه‌خوان بی‌نام است."""
        self.assertIn('aria-label="زیرشاخه‌های', self._nav())

    def test_the_deputy_name_is_still_a_link(self):
        """بدون جاوااسکریپت هم باید به صفحهٔ هر معاونت رسید."""
        from core.vices import VICE_ORDER

        nav = self._nav()
        for key, _label, _icon in VICE_ORDER:
            self.assertIn(_vice_url(key), nav)

    def test_the_script_does_not_close_the_parent_menu(self):
        js = (Path(settings.BASE_DIR) / 'static' / 'js' / 'main.js').read_text(
            encoding='utf-8')
        self.assertIn('.vice-toggle', js)
        self.assertIn('stopPropagation', js)

    def test_the_submenu_opens_where_it_stands(self):
        """کشویی کنارِ منو برداشته شد.

        رسیدن به آن یعنی رد شدن از روی ردیف‌های میانی، و هر کدام
        زیرمنوی خودش را باز و این را می‌بست. حالا در همان ستون باز
        می‌شود و سفرِ موربی لازم نیست.
        """
        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        self.assertNotIn('.vice-group.has-sub { position: relative; }', css)
        start = css.index('max-block-size: 0;')
        block = css[css.rindex('.vice-sub {', 0, start):
                    css.index('}', start)]
        self.assertNotIn('inset-inline-start: 100%', block)

    def test_the_arrow_turns_when_the_branch_opens(self):
        """فلشی که تکان نخورد، نمی‌گوید چیزی باز شده."""
        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        self.assertIn('.vice-toggle[aria-expanded="true"]', css)
        block = css[css.index('.vice-toggle[aria-expanded="true"]'):][:120]
        self.assertIn('rotate', block)

    def _branch_ground(self):
        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        start = css.index('.vice-group.has-sub > .vice-sub {')
        return css[start:css.index('}', start)]

    def test_the_open_branch_has_its_own_ground(self):
        """اگر شاخهٔ باز و منو یک رنگ باشند، لایهٔ تازه دیده نمی‌شود.

        پیش از این یک پنجرهٔ کاغذی کنارِ منو بود؛ حالا شاخه در جای
        خودش باز می‌شود و رنگش را از همان معاونت می‌گیرد — پنج شاخه،
        پنج رنگ.
        """
        block = self._branch_ground()
        self.assertIn('var(--hue-soft', block)
        self.assertIn('border-inline-start: 2px solid var(--hue', block)

    def test_the_branch_is_paper_first_then_tinted(self):
        """رنگِ رکن روی کاغذ می‌نشیند، نه به‌جای آن.

        \u200E--hue-soft\u200E یک عنابیِ نُه درصدی است. تنها که بود، روی زمینهٔ
        منو — که خودش عنابیِ تقریباً سیاه است — هیچ روشنی‌ای اضافه
        نمی‌کرد، و ردیف‌های زیرمنو با مرکبِ تیرهٔ \u200E--text-dark\u200E روی همان
        سیاه می‌نشستند: کلِ زیرشاخه‌های دانشکده‌ها تاریک و ناخوانا.

        کاغذ از همان نشانه‌ای می‌آید که مرکب از آن می‌آید، پس در تم
        تیره هر دو با هم برمی‌گردند.
        """
        block = self._branch_ground()
        self.assertIn('background-color: var(--bg-light', block)
        self.assertIn('background-image: linear-gradient(', block)

    def test_the_dark_theme_no_longer_paints_it_by_hand(self):
        """آن قاعده یک کلاس داشت و قاعدهٔ اصلی سه کلاس؛ هیچ‌وقت ننشست."""
        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        self.assertNotIn('[data-theme="dark"] .vice-sub {', css)

    def test_the_submenu_rows_use_the_institute_palette(self):
        """‎#b8cce4‎ از تم سرمه‌ای قدیمی مانده بود و بیگانه بود."""
        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        block = css.split('.vice-sub .nav-dd-sub {')[1].split('}')[0]
        self.assertIn('--text-dark', block)
        self.assertNotIn('#b8cce4', block)

    @staticmethod
    def _luminance(value):
        value = value.lstrip('#')
        parts = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        parts = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
                 for c in parts]
        return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]

    def _contrast(self, ink, paper):
        ink, paper = self._luminance(ink), self._luminance(paper)
        return (max(ink, paper) + .05) / (min(ink, paper) + .05)

    def _token(self, block_selector, name):
        """مقدار یک نشانه، همان‌طور که در فایل نوشته شده."""
        import re

        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        start = css.index(block_selector)
        block = css[start:css.index('}', start)]
        found = re.search(r'%s:\s*(#[0-9a-fA-F]{6})' % re.escape(name), block)
        self.assertIsNotNone(found, '%s در %s نیست' % (name, block_selector))
        return found.group(1)

    def test_the_submenu_text_is_comfortably_legible(self):
        """مرکب گرم روی کاغذ ۱۶:۱ می‌دهد؛ طلا روی عنابی ۶٫۸:۱ می‌داد.

        هر دو رنگ از خودِ فایل خوانده می‌شوند. پیش از این عددِ کاغذ
        در تست ثابت نوشته شده بود، پس وقتی زمینهٔ واقعیِ شاخه به
        عنابیِ تقریباً سیاه رفت و ردیف‌ها ناخوانا شدند، این تست
        همچنان سبز ماند.
        """
        paper = self._token(':root {', '--bg-light')
        ink = self._token(':root {', '--text-dark')
        self.assertGreater(self._contrast(ink, paper), 7)

    def test_the_dark_theme_panel_is_legible_too(self):
        """در تم تیره هر دو نشانه با هم برمی‌گردند، پس تضاد می‌ماند."""
        paper = self._token('[data-theme="dark"] {', '--bg-light')
        ink = self._token('[data-theme="dark"] {', '--text-dark')
        self.assertLess(self._luminance(paper), .1, 'پنل تیره سفید شده')
        self.assertGreater(self._contrast(ink, paper), 7)

    def test_hovering_a_submenu_row_is_visible(self):
        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        self.assertIn('.vice-sub .nav-dd-sub:hover', css)

    def test_each_deputy_gets_its_own_hue(self):
        """شش زیرمنو با یک رنگ، از هم قابل تشخیص نبودند."""
        import re

        nav = self._nav()
        hues = set(re.findall(r'vice-hue-[0-9]', nav))
        self.assertEqual(len(hues), 6)

    def test_every_hue_stays_legible_on_the_panel(self):
        """رنگِ متمایز نباید به بهای خوانایی تمام شود."""
        import re

        def luminance(value):
            value = value.lstrip('#')
            parts = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            parts = [c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4
                     for c in parts]
            return .2126 * parts[0] + .7152 * parts[1] + .0722 * parts[2]

        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        block = css.split('.vice-hue-1 {')[0][-200:] + css.split(
            '/* ── هر معاونت، رنگ خودش')[1][:900]
        colours = re.findall(r'--hue: (#[0-9a-f]{6})', block)
        self.assertGreaterEqual(len(colours), 5)

        paper = luminance('#fbf8f4')
        for colour in colours[:5]:
            ink = luminance(colour)
            ratio = (max(ink, paper) + .05) / (min(ink, paper) + .05)
            self.assertGreater(ratio, 6.5, colour)

    def test_the_deputies_carry_the_units_from_the_chart(self):
        """چارت سازمانی زیرمجموعه‌های هر معاونت را تعیین می‌کند."""
        from core.vices import STATIC_UNITS

        # «فنی و عمرانی» عمداً خالی است: چارت چنین معاونتی ندارد و
        # موسسه خواست در فهرست بماند، پس چیزی از خودمان به آن
        # اضافه نشده.
        for key in ('education', 'research', 'admin_finance', 'student'):
            self.assertIn(key, STATIC_UNITS)
            self.assertGreater(len(STATIC_UNITS[key]), 1, key)
        self.assertEqual(STATIC_UNITS['construction'], [])

    def test_a_unit_without_a_page_is_plain_text_not_a_dead_link(self):
        """لینکی که به ۴۰۴ برسد بدتر از نبودن لینک است."""
        nav = self._nav()
        self.assertIn('is-plain', nav)

    def test_the_keyboard_still_reaches_the_branch(self):
        """پیش از این \u200E:focus-within\u200E این کار را می‌کرد و بهایش سنگین بود.

        فوکوس پس از هر کلیکی در منو همان‌جا می‌ماند، پس شاخه باز
        می‌ماند و بار بعد انگار بی‌کلیک باز شده بود. حالا فلشِ کنارِ
        هر سرگروه یک \u200Ebutton\u200E است — با Enter و Space کار می‌کند — و
        شاخهٔ بسته با \u200Evisibility\u200E از مسیر Tab بیرون است، نه با قاعده‌ای
        که بازش کند.
        """
        css = (Path(settings.BASE_DIR) / 'static' / 'css' /
               'main.css').read_text(encoding='utf-8')
        self.assertNotIn('.vice-group.has-sub:focus-within > .vice-sub', css)
        self.assertIn('visibility: hidden', css)

        nav = self._nav()
        self.assertIn('<button type="button" class="vice-toggle"', nav)
