"""ابزارهای داشبورد ادمین: فهرست الفبایی و راهنمای کوتاه هر بخش."""
from __future__ import annotations

from collections import defaultdict

from django import template
from django.urls import NoReverseMatch, reverse

register = template.Library()

# ترتیب حروف فارسی برای فهرست الفبایی
_PERSIAN_ALPHA = list('آابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی')
_LETTER_RANK = {ch: i for i, ch in enumerate(_PERSIAN_ALPHA)}

# راهنمای کوتاه برای ادمین (کلید: object_name مدل به صورت lowercase)
MODEL_HELP = {
    'sitesettings': 'نام موسسه، لوگو، تماس، آمار صفحه اصلی، لینک‌های خدمات الکترونیکی',
    'slider': 'اسلایدهای بنر صفحه اصلی سایت',
    'quicklink': 'لینک‌های سریع صفحه اصلی و فوتر',
    'event': 'رویدادها و تقویم عمومی سایت',
    'faq': 'پرسش‌های متداول',
    'institutiongoal': 'اهداف و مأموریت موسسه',
    'boardmember': 'اعضای هیأت امناء / هیأت رئیسه',
    'cityinfo': 'معرفی شهر بابلسر',
    'cityattraction': 'جاذبه‌های گردشگری بابلسر',
    'presidencyoffice': 'دفتر ریاست و شرح وظایف',
    'presidencyofficeunit': 'واحدهای دفتر ریاست (دبیرخانه‌ها)',
    'deputyvice': 'معاونین دانشگاه',
    'internationaloffice': 'دفتر امور بین‌الملل',
    'internationalactivity': 'فعالیت‌های بین‌المللی',
    'publicrelations': 'روابط عمومی',
    'pressrelease': 'بیانیه‌ها و اخبار روابط عمومی',
    'securityoffice': 'حراست',
    'aicenter': 'معرفی و مدیر مرکز هوش مصنوعی و نوآوری',
    'aicenterunit': 'گروه‌ها، آزمایشگاه‌ها، همکاری‌ها و هسته‌های مرکز',
    'aicenterproduct': 'محصولات مرکز هوش مصنوعی و نوآوری و پوسترهایشان',
    'vicepresidency': 'معاونت‌های سازمانی',
    'viceunit': 'واحدهای زیرمجموعه معاونت‌ها',
    'viceachievement': 'دستاوردهای معاونت‌ها',
    'organizationalchart': 'چارت سازمانی',
    'bankaccount': 'شماره حساب‌های بانکی موسسه',
    'paymentidentifier': 'شناسه‌های واریز',
    'downloadabledocument': 'فرم‌ها و آیین‌نامه‌های قابل دانلود',
    'graduatestudiesinfo': 'اطلاعات تحصیلات تکمیلی و مدیر بخش',
    'admissioninfo': 'متن و شرایط پذیرش',
    'application': 'درخواست‌های ثبت‌نام آنلاین دانشجویان',
    'tuitionstructure': 'شهریه رشته‌ها',
    'tuitiondiscount': 'تخفیف‌های شهریه',
    'studentpayment': 'پرداخت‌های دانشجویی',
    'admissionotp': 'کدهای تأیید پیامکی پذیرش',
    'department': 'دانشکده‌ها / گروه‌های اصلی',
    'academicgroup': 'گروه‌های آموزشی',
    'major': 'رشته‌های تحصیلی (کاردانی تا ارشد)',
    'course': 'دروس',
    'academiccalendar': 'تقویم آموزشی',
    'laboratory': 'آزمایشگاه‌ها',
    'professor': 'اعضای هیأت علمی',
    'publication': 'مقالات و آثار اساتید',
    'category': 'دسته‌بندی اخبار',
    'news': 'اخبار و اطلاعیه‌های عمومی سایت',
    'gallery': 'تک‌تک تصاویر گالری',
    'galleryalbum': 'آلبوم‌ها و مراسم‌های گالری',
    'gallerycategory': 'دسته‌های گالری',
    'book': 'کتاب‌های کتابخانه',
    'article': 'مقالات کتابخانه / بانک علمی',
    'librarymembership': 'عضویت کتابخانه',
    'researchproject': 'طرح‌های پژوهشی',
    'journal': 'نشریات علمی / بانک اطلاعات علمی',
    'thesis': 'پایان‌نامه‌ها',
    'conference': 'همایش‌ها',
    'industrypartnership': 'همکاری با صنعت',
    'semester': 'نیمسال‌های تحصیلی',
    'enrollment': 'انتخاب واحد',
    'teachingassignment': 'تخصیص تدریس',
    'studentrequest': 'درخواست‌های دانشجویی داشبورد',
    'payment': 'پرداخت‌های داشبورد',
    'examschedule': 'برنامه امتحانات',
    'assignment': 'تکالیف',
    'assignmentsubmission': 'تحویل تکالیف',
    'attendance': 'حضور و غیاب',
    'userprofile': 'پروفایل کاربران (نقش، کد ملی، رشته)',
    'announcement': 'اطلاعیه‌های داخلی برای کاربران',
    'otpcode': 'کدهای یک‌بارمصرف ورود',
    'contactmessage': 'پیام‌های فرم تماس با ما',
    'alumni': 'فارغ‌التحصیلان',
    'user': 'حساب‌های کاربری سیستم',
    'group': 'گروه‌های دسترسی',
    'logentry': 'لاگ فعالیت‌های ادمین',
    'pageview': 'آمار بازدید صفحات (فنی)',
}

# ─────────────────────────────────────────────────────────────────────
#  گروه‌بندی معنایی — اپ core به‌تنهایی ۲۶ مدل دارد و در یک فهرست تخت
#  پیدا کردن یک بخش سخت است. کلید: object_name به صورت lowercase.
# ─────────────────────────────────────────────────────────────────────
SECTION_MAP = {
    'معرفی موسسه': (
        'sitesettings', 'institutiongoal', 'boardmember',
        'cityinfo', 'cityattraction', 'organizationalchart',
    ),
    'حوزه ریاست': (
        'presidencyoffice', 'presidencyofficeunit', 'officeunit',
        'aicenter', 'aicenterunit', 'aicenterproduct',
        'publicrelations', 'pressrelease', 'securityoffice',
    ),
    'معاونت‌ها': (
        'deputyvice', 'vicepresidency', 'viceunit', 'viceachievement',
        'internationaloffice', 'internationalactivity',
        'graduatestudiesinfo',
    ),
    'مالی و اسناد': (
        'bankaccount', 'paymentidentifier', 'downloadabledocument',
        'tuitionstructure', 'tuitiondiscount', 'studentpayment',
        'payment', 'tuitioninstallmentplan', 'studentdiscountclaim',
    ),
    'محتوای سایت': (
        'slider', 'quicklink', 'event', 'faq', 'news', 'category', 'gallery',
        'galleryalbum', 'gallerycategory',
        'pageview',
    ),
    'پذیرش و دانشجو': (
        'application', 'admissioninfo', 'admissionotp',
        'userprofile', 'announcement', 'otpcode',
        'studentclearance', 'studentlifecyclerequest', 'studentrequest',
    ),
    'آموزش': (
        'department', 'academicgroup', 'major', 'course',
        'academiccalendar', 'laboratory', 'professor', 'publication',
        'semester', 'enrollment', 'teachingassignment',
        'examschedule', 'assignment', 'assignmentsubmission', 'attendance',
    ),
}

_KEY_TO_SECTION = {
    key: section for section, keys in SECTION_MAP.items() for key in keys
}


def _section_for(key: str) -> str:
    return _KEY_TO_SECTION.get(key, 'سایر')


# میانبرهای پیشنهادی داشبورد (object_name lowercase)
# ── دسترسی‌های همیشگی ──
#
# صف کار و جستجو خوب‌اند، ولی کارِ روزمرهٔ مدیر سایت چند در ثابت
# دارد که نباید هر بار جست‌وجو شوند: تنظیمات، اسلاید، خبر، اطلاعیه،
# رشته، گروه، شورا، افراد موسسه، فرم‌ها، کاربران و لاگ.
#
# (برچسب, نشانی ادمین, ایموجی)
ESSENTIAL_LINKS = [
    ('تنظیمات سایت', 'admin:core_sitesettings_changelist', '⚙️'),
    ('اسلایدهای صفحهٔ اصلی', 'admin:core_slider_changelist', '🖼️'),
    ('اخبار', 'admin:news_news_changelist', '📰'),
    ('اطلاعیه‌ها', 'admin:accounts_announcement_changelist', '📢'),
    ('رویدادها', 'admin:core_event_changelist', '📅'),
    ('رشته‌های تحصیلی', 'admin:academics_major_changelist', '🎓'),
    ('گروه‌های آموزشی', 'admin:academics_academicgroup_changelist', '🏫'),
    ('دانشکده‌ها', 'admin:academics_department_changelist', '🏛️'),
    ('شوراها', 'admin:core_council_changelist', '🗳️'),
    ('افراد موسسه', 'admin:directory_directoryperson_changelist', '👥'),
    ('اعضای هیئت علمی', 'admin:faculty_professor_changelist', '👨‍🏫'),
    ('فرم‌ها و آیین‌نامه‌ها', 'admin:core_downloadabledocument_changelist', '📄'),
    ('دسترسی سریع و لینک‌ها', 'admin:core_quicklink_changelist', '🔗'),
    ('بخش‌های صفحهٔ اصلی', 'admin:core_homesection_changelist', '🧩'),
    ('کاربران', 'admin:auth_user_changelist', '🧑‍💻'),
    ('گزارش فعالیت ادمین', 'admin:admin_logentry_changelist', '🕵️'),
]


# ── نبضِ سایت ──
#
# داشبورد می‌گفت چه کاری معطل است، ولی نمی‌گفت سایت اصلاً چقدر
# محتوا دارد. این هفت عدد در یک نگاه همان را می‌گویند و هرکدام
# درِ همان فهرست‌اند.
#
# (برچسب, ایموجی, سازندهٔ عدد, نشانی)
def _content_stats():
    rows = []

    def add(label, icon, counter, viewname, query=''):
        try:
            count = counter()
            url = reverse(viewname) + query
        except Exception:
            return
        rows.append({'label': label, 'icon': icon, 'count': count,
                     'url': url})

    try:
        from news.models import News
        add('خبر منتشرشده', '📰',
            lambda: News.objects.filter(is_published=True).count(),
            'admin:news_news_changelist', '?is_published__exact=1')
    except Exception:
        pass
    try:
        from academics.models import AcademicGroup, Department, Major
        add('رشتهٔ فعال', '🎓',
            lambda: Major.objects.filter(is_active=True).count(),
            'admin:academics_major_changelist')
        add('گروه آموزشی', '🏫',
            lambda: AcademicGroup.objects.filter(is_active=True).count(),
            'admin:academics_academicgroup_changelist')
        add('دانشکده', '🏛️',
            lambda: Department.objects.filter(is_active=True).count(),
            'admin:academics_department_changelist')
    except Exception:
        pass
    try:
        from faculty.models import Professor
        add('عضو هیئت علمی', '👨‍🏫',
            lambda: Professor.objects.filter(is_active=True).count(),
            'admin:faculty_professor_changelist')
    except Exception:
        pass
    try:
        from directory.models import DirectoryPerson
        add('فرد در بانک اطلاعات', '👥',
            lambda: DirectoryPerson.objects.filter(is_active=True).count(),
            'admin:directory_directoryperson_changelist')
    except Exception:
        pass
    try:
        from django.contrib.auth.models import User
        add('کاربر فعال', '🧑‍💻',
            lambda: User.objects.filter(is_active=True).count(),
            'admin:auth_user_changelist')
    except Exception:
        pass
    return rows


def _essential_links():
    """همان درها، با نشانیِ واقعی — هرکدام که در این نصب نباشد، نمی‌آید."""
    rows = []
    for label, viewname, icon in ESSENTIAL_LINKS:
        try:
            rows.append({'label': label, 'url': reverse(viewname),
                         'icon': icon})
        except NoReverseMatch:
            continue
    return rows


QUICK_KEYS = (
    'sitesettings',
    'application',
    'contactmessage',
    'news',
    'galleryalbum',
    'announcement',
    'bankaccount',
    'graduatestudiesinfo',
    'presidencyoffice',
    'professor',
)


def _first_letter(name: str) -> str:
    name = (name or '').strip()
    if not name:
        return '#'
    ch = name[0]
    if ch == 'ا':
        return 'ا'
    if ch in _LETTER_RANK:
        return ch
    # ارقام / انگلیسی
    if ch.isascii() and ch.isalpha():
        return ch.upper()
    if ch.isdigit():
        return '#'
    return ch


def _letter_sort_key(letter: str):
    if letter in _LETTER_RANK:
        return (0, _LETTER_RANK[letter])
    if letter == '#':
        return (2, 0)
    return (1, letter)


def _model_key(model: dict) -> str:
    return (model.get('object_name') or model.get('name') or '').lower()


def _flatten_models(dashboard_list) -> list[dict]:
    items = []
    for app in dashboard_list or []:
        app_name = app.get('name') or ''
        app_label = app.get('app_label') or ''
        for model in app.get('models') or []:
            key = _model_key(model)
            name = model.get('name') or key
            url = model.get('url') or model.get('admin_url') or ''
            perms = model.get('perms') or {}
            view_only = bool(model.get('view_only'))
            custom = bool(model.get('custom'))
            # حذف برای همه مدل‌های واقعی قابل‌دسترس (نه لینک سفارشی/view_only)
            can_delete = bool(url) and not view_only and not custom
            if perms and perms.get('delete') is False:
                can_delete = False
            items.append({
                'name': name,
                'app_name': app_name,
                'app_label': app_label,
                'object_name': model.get('object_name') or '',
                'url': url,
                'add_url': model.get('add_url') or '',
                'view_only': view_only,
                'custom': custom,
                'can_add': bool(model.get('add_url') or perms.get('add')),
                'can_change': bool(perms.get('change', not view_only)),
                'can_delete': can_delete,
                'help': MODEL_HELP.get(key, f'مدیریت بخش «{name}» در {app_name}'),
                'letter': _first_letter(name),
                'section': _section_for(key),
                'key': key,
            })
    items.sort(key=lambda m: (m['name'], m['app_name']))
    return items


def _live_counters():
    """شمارنده‌ها از تنها منبع حقیقت در core.admin_search خوانده می‌شوند."""
    counters = {
        'messages_new': 0,
        'applications_pending': 0,
        'messages_url': '',
        'applications_url': '',
        'queue': [],
        'total_pending': 0,
    }
    try:
        from core.admin_search import build_work_queue

        queue = build_work_queue()
        counters['queue'] = queue
        counters['total_pending'] = sum(i['count'] for i in queue)
        for item in queue:
            counters[item['key']] = item['count']
            if item['key'] == 'messages_new':
                counters['messages_url'] = item['url']
            elif item['key'] == 'applications_pending':
                counters['applications_url'] = item['url']
    except Exception:
        pass
    return counters


@register.simple_tag
def admin_dashboard_catalog(dashboard_list):
    """
    خروجی:
    - items: همه مدل‌ها (مرتب الفبایی)
    - alpha_groups: [(letter, [models...]), ...]
    - letters: حروف موجود برای پرش سریع
    - quick: میانبرهای پرتکرار
    - counters: شمارنده‌های زنده
    - apps: لیست گروه‌ها برای فیلتر
    """
    items = _flatten_models(dashboard_list)
    grouped = defaultdict(list)
    for item in items:
        grouped[item['letter']].append(item)

    letters = sorted(grouped.keys(), key=_letter_sort_key)
    alpha_groups = [(letter, grouped[letter]) for letter in letters]

    by_key = {m['key']: m for m in items}
    quick = [by_key[k] for k in QUICK_KEYS if k in by_key]

    apps = []
    seen_apps = set()
    for item in items:
        label = item['app_name']
        if label and label not in seen_apps:
            seen_apps.add(label)
            apps.append(label)

    mid = (len(items) + 1) // 2
    left_col = items[:mid]
    right_col = items[mid:]

    # گروه‌بندی معنایی — ترتیب طبق SECTION_MAP، «سایر» همیشه آخر
    by_section = defaultdict(list)
    for item in items:
        by_section[item['section']].append(item)
    section_order = list(SECTION_MAP.keys()) + ['سایر']
    sections = [
        {'name': s, 'items': by_section[s], 'count': len(by_section[s])}
        for s in section_order
        if by_section.get(s)
    ]

    counters = _live_counters()

    return {
        'items': items,
        'left_col': left_col,
        'right_col': right_col,
        'alpha_groups': alpha_groups,
        'letters': letters,
        'quick': quick,
        'essentials': _essential_links(),
        'stats': _content_stats(),
        'sections': sections,
        'total': len(items),
        'counters': counters,
        'work_queue': counters.get('queue') or [],
        'total_pending': counters.get('total_pending', 0),
        'apps': apps,
    }
