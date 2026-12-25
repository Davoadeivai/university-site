from datetime import timedelta

from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, F, Prefetch
from django.utils import timezone
from django.db.models import Q

from core.models import (
    Council, SiteSettings, Slider, QuickLink, Event, FAQ, InstitutionGoal, BoardMember,
    CityInfo, CityAttraction,
    PresidencyOffice, PresidencyOfficeUnit, DeputyVice,
    InternationalOffice, InternationalActivity,
    PublicRelations, PressRelease,
    SecurityOffice,
    VicePresidency, ViceUnit, ViceAchievement,
    BankAccount, PaymentIdentifier, DownloadableDocument,
    GraduateStudiesInfo,
    HomeFeature,
)
from core.academic_timeline import build_timeline
from core.iran import normalize_digits
from news.models import News, Category, Gallery, GalleryAlbum, GalleryCategory
from academics.models import (AcademicCalendar, AcademicGroup,
                              Department, Major)
from faculty.models import Professor
from contact.models import Alumni
from research.models import ResearchProject, Conference


def home(request):
    """صفحه اصلی یکپارچه سایت (جایگزین landing + home قبلی)."""
    # site_settings از global_context می‌آید؛ کوئری تکراری حذف شد
    # چند اسلاید نمایش داده شود را مدیر از پنل تعیین می‌کند. پیش از
    # این عدد ۵ همین‌جا نوشته شده بود و اسلاید ششم به بعد بی‌صدا
    # کنار گذاشته می‌شد — مدیر آپلود می‌کرد و هیچ‌وقت نمی‌دیدشان.
    settings_row = SiteSettings.objects.first()
    # صفر یا خالی یعنی «همه». سقفی نمانده: اسلایدهای بعد از اولی
    # تنبل بار می‌شوند و تا دیده‌نشدن وزنی به صفحه اضافه نمی‌کنند.
    limit = getattr(settings_row, 'home_slider_count', None)
    slides = Slider.objects.filter(is_active=True).order_by('order')
    sliders = list(slides[:limit] if limit else slides)
    # سقف دوازده، نه هشت.
    #
    # هشت کاشی از قبل ثبت شده بود و سقف هم هشت بود — یعنی هر کاشی
    # تازه‌ای که اضافه می‌شد، بی‌صدا یکی از قبلی‌ها را بیرون
    # می‌انداخت. با «ارسال فیش واریزی» دقیقاً همین می‌شد و «همه
    # خدمات» از صفحهٔ اصلی غیب می‌شد.
    quick_links = QuickLink.objects.filter(is_active=True, category='home')[:12]
    if not quick_links.exists():
        quick_links = QuickLink.objects.filter(is_active=True, category='eservice')[:12]

    published = News.objects.filter(is_published=True).select_related('category')
    featured_news = published.filter(is_featured=True)[:3]
    latest_news = published[:6]
    announcements = list(published.filter(news_type='announcement')[:8])
    news_events = list(published.order_by('-published_at')[:8])
    # تب‌ها از همان دو لیست — بدون کوئری جدا برای هر دسته
    announcement_tabs = [
        ('all', 'همه', announcements),
        ('news_events', 'اخبار و رویدادها', news_events),
        (
            'academic',
            'آموزش',
            [n for n in announcements if getattr(getattr(n, 'category', None), 'category_type', None) == 'academic'][:8],
        ),
        (
            'cultural',
            'دانشجویی و فرهنگی',
            [n for n in announcements if getattr(getattr(n, 'category', None), 'category_type', None) == 'cultural'][:8],
        ),
        (
            'administrative',
            'اداری و مالی',
            [n for n in announcements if getattr(getattr(n, 'category', None), 'category_type', None) == 'administrative'][:8],
        ),
        (
            'research',
            'پژوهشی و فناوری',
            [n for n in announcements if getattr(getattr(n, 'category', None), 'category_type', None) == 'research'][:8],
        ),
    ]
    upcoming_events = Event.objects.filter(
        is_active=True, date__gte=timezone.localdate()
    ).order_by('date')[:4]
    # بدون ترتیب صریح، به ترتیب پیش‌فرض مدل تکیه می‌کرد و با صفحهٔ
    # دانشکده‌ها هم‌خوان نبود؛ حالا هر دو یک ترتیب دارند.
    #
    # سقف هم برداشته شد: با ۶ تا، دانشکدهٔ هفتم در منو می‌آمد و در
    # صفحهٔ اصلی بی‌صدا غایب می‌شد — همان دامی که اسلاید ششم در آن
    # افتاده بود.
    # هر کارت دانشکده در قالب چهار بار به دیتابیس می‌زد — شمارش
    # گروه، شمارش رشته، exists، و خودِ گروه‌ها — یعنی برای سه دانشکده
    # دوازده پرس‌وجو. حالا شمارش‌ها با annotate و گروه‌ها با prefetch
    # در همان یک رفت‌وبرگشت می‌آیند.
    departments = (
        Department.objects.filter(is_active=True)
        .annotate(
            group_total=Count('groups', filter=Q(groups__is_active=True),
                              distinct=True),
            major_total=Count('majors', filter=Q(majors__is_active=True),
                              distinct=True))
        .prefetch_related(
            Prefetch('groups',
                     queryset=AcademicGroup.objects.filter(is_active=True)
                     .order_by('order', 'name'),
                     to_attr='active_groups'))
        .order_by('order', 'name'))
    calendar_items = AcademicCalendar.objects.filter(
        start_date__gte=timezone.localdate()
    ).order_by('start_date')[:5]
    # بخش «هیئت علمی برگزیده» به درخواست موسسه از صفحهٔ اصلی برداشته
    # شد؛ صفحهٔ اساتید و «اعضای موسسه» سر جایشان هستند.
    faqs = FAQ.objects.filter(is_active=True)[:6]
    gallery_images = Gallery.objects.filter(is_active=True, media_type='image')[:8]
    alumni = Alumni.objects.filter(is_featured=True)[:4]
    bank_accounts = BankAccount.objects.filter(is_active=True)[:3]

    # ── باکس «رشته‌های پذیرش دانشجو» ──
    # تا امروز فقط پوستر را تمام‌صفحه باز می‌کرد و داوطلب از همان‌جا
    # راهی به جلو نداشت. حالا هر مقطع یک دکمه است که مستقیم به مرحلهٔ
    # انتخاب رشتهٔ همان مقطع در «مسیر دانشجو» می‌رود.
    from core.degree_map import CANONICAL_DEGREES, major_degree_q

    admission_degrees = []
    for code, label in CANONICAL_DEGREES:
        total = Major.objects.filter(is_active=True).filter(
            major_degree_q(code)).count()
        if total:
            admission_degrees.append({
                'code': code, 'label': label, 'total': total,
                'url': '%s?degree=%s&step=1' % (
                    reverse('core:student_path'), code),
            })

    # ── ستون کنار اسلایدر ──
    # اسلاید تمام‌عرض بود و خبرها زیر خط تا می‌ماندند. این ستون
    # همان اطلاعیه‌ها، اخبار و رویدادهای ثبت‌شده در پنل را کنار
    # اسلاید می‌آورد؛ چه بیاید و چند ردیف بیاورد، از تنظیمات سایت
    # خوانده می‌شود، پس مدیر بی‌آنکه به کد دست بزند تغییرش می‌دهد.
    side_count = getattr(settings_row, 'hero_side_count', None) or 4
    # «تازه» یعنی هفت روز گذشته — همان بازه‌ای که بازدیدکننده هنوز
    # آن را خبرِ روز می‌داند.
    fresh_since = timezone.now() - timedelta(days=7)
    hero_side_blocks = []
    if getattr(settings_row, 'hero_side_show_announcements', True):
        rows = list(published.filter(news_type='announcement')[:side_count])
        if rows:
            hero_side_blocks.append({
                'key': 'announcements',
                'label': 'اطلاعیه‌ها',
                'icon': 'fa-bullhorn',
                'url': reverse('news:announcements'),
                'rows': rows,
                'fresh': sum(1 for row in rows
                             if row.published_at >= fresh_since),
            })
    if getattr(settings_row, 'hero_side_show_news', True):
        rows = list(published.exclude(news_type='announcement')[:side_count])
        if rows:
            hero_side_blocks.append({
                'key': 'news',
                'label': 'آخرین اخبار',
                'icon': 'fa-newspaper',
                'url': reverse('news:list'),
                'rows': rows,
                'fresh': sum(1 for row in rows
                             if row.published_at >= fresh_since),
            })
    if getattr(settings_row, 'hero_side_show_events', True):
        # از خود مدل، نه از upcoming_events که پیش‌تر به چهار بریده
        # شده — وگرنه عدد پنل بالای چهار بی‌اثر می‌ماند.
        today = timezone.localdate()
        rows = list(Event.objects.filter(
            is_active=True, date__gte=today
        ).order_by('date')[:side_count])
        # «۳ روز مانده» را خواننده می‌فهمد؛ «۱۴۰۵/۰۶/۱۶» را باید با
        # تاریخ امروز مقایسه کند تا بفهمد نزدیک است یا دور.
        for row in rows:
            row.days_left = (row.date - today).days
        if rows:
            hero_side_blocks.append({
                'key': 'events',
                'label': 'رویدادهای پیش‌رو',
                'icon': 'fa-calendar-day',
                'url': '',
                'rows': rows,
                'fresh': 0,
            })
    hero_side_on = bool(
        getattr(settings_row, 'hero_side_enabled', True) and hero_side_blocks)

    context = {
        'sliders': sliders,
        'hero_height': getattr(settings_row, 'hero_height', None) or 62,
        'hero_side_on': hero_side_on,
        'hero_side_title': (
            getattr(settings_row, 'hero_side_title', '') or 'پایگاه خبری'),
        'hero_side_tagline': getattr(settings_row, 'hero_side_tagline', ''),
        # تاریخ امروز، بالای ستون — همان کاری که سرصفحهٔ یک روزنامه
        # می‌کند: می‌گوید این صفحه مال امروز است.
        'today': timezone.localdate(),
        'hero_side_width': getattr(settings_row, 'hero_side_width', None) or 340,
        'hero_side_blocks': hero_side_blocks,
        # مرزِ «تازه» برای قالب، تا نشانش را روی ردیف‌های همین هفته بگذارد
        'hero_fresh_since': fresh_since,
        'admission_degrees': admission_degrees,
        'quick_links': quick_links,
        'featured_news': featured_news,
        'latest_news': latest_news,
        'announcements': announcements,
        'announcement_tabs': announcement_tabs,
        'upcoming_events': upcoming_events,
        'departments': departments,
        'calendar_items': calendar_items,
        'timeline': build_timeline(),
        'home_features': HomeFeature.objects.filter(is_active=True),
        'faqs': faqs,
        'gallery_images': gallery_images,
        'alumni': alumni,
        'bank_accounts': bank_accounts,
        'page_title': 'صفحه اصلی',
    }
    return render(request, 'core/home.html', context)


def about(request):
    from core import org_chart as org_chart_index
    from core.models import AboutSection

    settings = SiteSettings.objects.first()
    # تصویر چارت خوانده و جست‌وجو نمی‌شود؛ همین ساختار در متن، زیرش
    # می‌نشیند تا روی موبایل خوانده شود و هر واحد به صفحهٔ خودش برود.
    chart_index = org_chart_index.build()
    context = {
        'settings': settings,
        # بخش‌هایی که خودِ موسسه از پنل اضافه کرده؛ نبودشان یعنی
        # صفحه دقیقاً همان است که بود.
        'about_sections': AboutSection.objects.filter(is_active=True),
        'chart_index': chart_index,
        'chart_index_count': org_chart_index.count(chart_index),
        'page_title': 'معرفی دانشگاه',
    }
    return render(request, 'core/about.html', context)


def city_behnammir(request):
    city_info = CityInfo.objects.filter(is_active=True).order_by('order')
    attractions = CityAttraction.objects.filter(is_active=True).order_by('order')
    categories = (
        attractions.exclude(category='')
        .values_list('category', flat=True)
        .distinct()
    )
    context = {
        'page_title': 'آشنایی با شهر بابلسر',
        'city_info': city_info,
        'attractions': attractions,
        'categories': categories,
    }
    return render(request, 'core/city_behnammir.html', context)


def institution_goals(request):
    goals = InstitutionGoal.objects.filter(is_active=True)
    strategic = goals.filter(goal_type='strategic')
    educational = goals.filter(goal_type='educational')
    research = goals.filter(goal_type='research')
    cultural = goals.filter(goal_type='cultural')
    social = goals.filter(goal_type='social')
    context = {
        'goals': goals,
        'strategic': strategic,
        'educational': educational,
        'research': research,
        'cultural': cultural,
        'social': social,
        'page_title': 'اهداف موسسه',
    }
    return render(request, 'core/institution_goals.html', context)


def board_founders(request):
    founders = BoardMember.objects.filter(is_active=True, board_type='founder')
    context = {
        'founders': founders,
        'page_title': 'هیات موسس دانشگاه',
    }
    return render(request, 'core/board_founders.html', context)


def board_trustees(request):
    trustees = BoardMember.objects.filter(is_active=True, board_type='trustee')
    context = {
        'trustees': trustees,
        'page_title': 'هیات امناء دانشگاه',
    }
    return render(request, 'core/board_trustees.html', context)


def announcement_detail(request, pk):
    """صفحهٔ یک اطلاعیه.

    اطلاعیه تا امروز هیچ صفحه‌ای نداشت: در نوار فوری و در داشبورد
    دیده می‌شد و بس. کسی که «انتخاب واحد شروع شد» را می‌خواند، جایی
    برای رفتن نداشت.

    همان فیلترِ نوار: غیرفعال و منقضی باز نمی‌شوند — وگرنه نشانی یک
    اطلاعیهٔ برداشته‌شده تا ابد در دسترس می‌ماند.
    """
    from django.shortcuts import get_object_or_404

    from accounts.models import Announcement

    today = timezone.localdate()
    row = get_object_or_404(
        Announcement.objects.filter(is_active=True).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gte=today)),
        pk=pk)
    others = Announcement.objects.filter(is_active=True).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gte=today)
    ).exclude(pk=row.pk).order_by('-created_at')[:5]
    return render(request, 'core/announcement_detail.html', {
        'announcement': row,
        'others': others,
        'page_title': row.title,
    })


def search(request):
    query = request.GET.get('q', '').strip()[:100]
    results = []
    if query:
        news_results = News.objects.filter(
            is_published=True, title__icontains=query
        )[:5]
        # پیش‌تر «| Professor.objects.filter(last_name…)» فیلتر is_active را
        # دور می‌زد و استادِ غیرفعال با نام خانوادگی در نتایج می‌آمد.
        professor_results = Professor.objects.filter(is_active=True).filter(
            Q(first_name__icontains=query) | Q(last_name__icontains=query)
        )[:5]
        major_results = Major.objects.filter(
            is_active=True, name__icontains=query
        )[:5]
        results = {
            'news': news_results,
            'professors': professor_results,
            'majors': major_results,
        }
    context = {
        'query': query,
        'results': results,
        'page_title': f'جستجو: {query}',
    }
    return render(request, 'core/search.html', context)


def faq_view(request):
    faqs = FAQ.objects.filter(is_active=True)
    general_faqs = faqs.filter(category='general')
    admission_faqs = faqs.filter(category='admission')
    academic_faqs = faqs.filter(category='academic')
    financial_faqs = faqs.filter(category='financial')
    context = {
        'faqs': faqs,
        'general_faqs': general_faqs,
        'admission_faqs': admission_faqs,
        'academic_faqs': academic_faqs,
        'financial_faqs': financial_faqs,
        'page_title': 'پرسش‌های متداول',
    }
    return render(request, 'core/faq.html', context)


def eservices(request):
    settings = SiteSettings.objects.first()
    eservice_links = QuickLink.objects.filter(is_active=True, category='eservice')
    context = {
        'page_title': 'خدمات الکترونیکی',
        'settings': settings,
        'eservice_links': eservice_links,
    }
    return render(request, 'core/eservices.html', context)


def payment_id(request):
    """شماره حساب و دریافت شناسه واریز شهریه"""
    accounts = BankAccount.objects.filter(is_active=True)
    result = None
    query = ''
    searched = False
    if request.method == 'POST':
        searched = True
        query = (request.POST.get('query') or '').strip()
        from core.sms import check_rate_limit
        allowed, rl_msg = check_rate_limit(
            request, scope='payment_id', limit=10, window=300, identity=query)
        if not allowed:
            messages.error(request, rl_msg)
        elif query:
            # فقط شمارهٔ دانشجویی — به درخواست موسسه.
            #
            # جست‌وجو با کد ملی هم برداشته شد و خوب شد: هر کسی با
            # داشتنِ کد ملیِ یک نفر می‌توانست نام و شناسهٔ واریزش را
            # بیرون بکشد. شمارهٔ دانشجویی را فقط خودِ دانشجو دارد.
            #
            # نرمال‌سازی ارقام لازم است: دانشجو با صفحه‌کلید فارسی
            # تایپ می‌کند و «۹۹۱۲۳» با «99123» برابر نیست.
            result = PaymentIdentifier.objects.filter(
                is_active=True,
                student_number=normalize_digits(query),
            ).first()
    context = {
        'accounts': accounts,
        'result': result,
        'query': query,
        'searched': searched,
        'page_title': 'شناسه واریز شهریه',
    }
    return render(request, 'core/payment_id.html', context)


def documents(request):
    """آیین‌نامه‌ها و فرم‌ها — ابتدا پوشه‌های مقطع، سپس فایل‌های داخل هر پوشه."""
    from core.degree_map import document_degree_for_query, normalize_degree_query

    docs = DownloadableDocument.objects.filter(is_active=True)
    raw_degree = request.GET.get('degree', '')
    degree = normalize_degree_query(raw_degree)
    # اگر کد Major آمد، به پوشه سند نگاشت کن
    if degree and degree not in {k for k, _ in DownloadableDocument.DEGREE_LEVEL_CHOICES}:
        degree = document_degree_for_query(degree)
    category = request.GET.get('category', '')
    # «بخش» (آموزش / پژوهش / …) — بدون این فیلتر، دسته‌بندی فقط در پنل
    # دیده می‌شد و کاربر سایت راهی برای جدا کردنشان نداشت
    section_keys = {k for k, _ in DownloadableDocument.SECTION_CHOICES if k}
    section = request.GET.get('section', '')
    if section not in section_keys:
        section = ''
    if section:
        docs = docs.filter(section=section)

    degree_keys = {k for k, _ in DownloadableDocument.DEGREE_LEVEL_CHOICES}
    show_folders = degree not in degree_keys

    folders = []
    if show_folders:
        counts = {
            row['degree_level']: row['n']
            for row in docs.values('degree_level').annotate(n=Count('id'))
        }
        for folder in DownloadableDocument.degree_folder_meta():
            folder = {**folder, 'count': counts.get(folder['key'], 0)}
            folders.append(folder)
        documents = []
        current_degree_label = ''
    else:
        documents = docs.filter(degree_level=degree)
        current_degree_label = dict(DownloadableDocument.DEGREE_LEVEL_CHOICES).get(degree, degree)
        if category in dict(DownloadableDocument.CATEGORY_CHOICES):
            documents = documents.filter(category=category)

    context = {
        'show_folders': show_folders,
        'folders': folders,
        'documents': documents if not show_folders else [],
        'current_degree': degree,
        'current_degree_label': current_degree_label if not show_folders else '',
        'current_category': category,
        'categories': DownloadableDocument.CATEGORY_CHOICES,
        'current_section': section,
        'current_section_label': dict(DownloadableDocument.SECTION_CHOICES).get(section, ''),
        'sections': [(k, v) for k, v in DownloadableDocument.SECTION_CHOICES if k],
        'page_title': 'آیین‌نامه‌ها و فرم‌ها',
    }
    return render(request, 'core/documents.html', context)


def document_detail(request, pk):
    """صفحه مشاهده آیین‌نامه/فرم — اولویت با نمایش داخل سایت، سپس انتخاب PDF یا Word."""
    doc = get_object_or_404(DownloadableDocument, pk=pk, is_active=True)
    fmt = (request.GET.get('view') or '').lower()
    # bool(doc.file) فقط می‌گوید نامی در دیتابیس هست، نه اینکه فایل
    # روی دیسک باشد. صفحه با همان، iframe و دکمهٔ دانلود می‌ساخت و
    # هر دو به ۴۰۴ می‌رسیدند.
    has_pdf = doc.has_file
    has_word = doc.has_word
    has_external = bool(doc.external_url) and not has_pdf and not has_word

    if fmt not in ('pdf', 'word', 'link'):
        if has_pdf:
            fmt = 'pdf'
        elif has_word:
            fmt = 'word'
        elif has_external:
            fmt = 'link'
        else:
            fmt = ''

    if fmt == 'pdf' and not has_pdf:
        fmt = 'word' if has_word else ('link' if has_external else '')
    if fmt == 'word' and not has_word:
        fmt = 'pdf' if has_pdf else ('link' if has_external else '')

    back_degree = doc.degree_level or 'general'
    context = {
        'doc': doc,
        'view_format': fmt,
        'has_pdf': has_pdf,
        'has_word': has_word,
        'has_external': has_external,
        'back_degree': back_degree,
        'page_title': doc.title,
    }
    return render(request, 'core/document_detail.html', context)


def events_list(request):
    """فهرست رویدادها"""
    today = timezone.localdate()
    upcoming = Event.objects.filter(is_active=True, date__gte=today).order_by('date')
    past = Event.objects.filter(is_active=True, date__lt=today).order_by('-date')[:20]
    context = {
        'upcoming': upcoming,
        'past': past,
        'page_title': 'رویدادها',
    }
    return render(request, 'core/events.html', context)


def graduate_studies(request):
    """هاب تحصیلات تکمیلی مطابق سایت رسمی"""
    info = GraduateStudiesInfo.objects.first()
    context = {
        'info': info,
        'page_title': 'تحصیلات تکمیلی',
    }
    return render(request, 'core/graduate_studies.html', context)


def graduate_majors(request):
    """رشته‌های تحصیلات تکمیلی → هاب مسیر دانشجو با فیلتر ارشد."""
    return redirect(reverse('core:student_path') + '?degree=master&step=1')


def graduate_manager(request):
    """مدیر تحصیلات تکمیلی"""
    info = GraduateStudiesInfo.objects.first()
    context = {
        'info': info,
        'page_title': 'مدیر تحصیلات تکمیلی',
    }
    return render(request, 'core/graduate_manager.html', context)


def graduate_news(request):
    """اخبار تحصیلات تکمیلی"""
    news_list = News.objects.filter(
        is_published=True
    ).filter(
        Q(title__icontains='ارشد')
        | Q(title__icontains='تحصیلات تکمیلی')
        | Q(title__icontains='پایان نامه')
        | Q(title__icontains='پایان‌نامه')
        | Q(category__slug__icontains='takmili')
        | Q(category__name__icontains='تحصیلات تکمیلی')
    ).distinct().order_by('-published_at')[:40]
    context = {
        'news_list': news_list,
        'page_title': 'اخبار تحصیلات تکمیلی',
    }
    return render(request, 'core/graduate_news.html', context)


def graduate_regulations(request):
    """سازگاری با لینک‌های قدیمی — هدایت به صفحه واحد آیین‌نامه‌ها و فرم‌ها."""
    params = request.GET.copy()
    if 'degree' not in params:
        params['degree'] = 'master'
    return redirect(f"{reverse('core:documents')}?{params.urlencode()}")


def _public_albums():
    """آلبوم‌های فعالی که دست‌کم یک عکس فعال دارند، با تعداد عکس."""
    photo_filter = Q(photos__is_active=True, photos__media_type='image') & ~Q(photos__image='')
    return (GalleryAlbum.objects.filter(is_active=True)
            .annotate(photo_count=Count('photos', filter=photo_filter))
            .filter(photo_count__gt=0)
            .select_related('category', 'cover'))


def _attach_covers(albums):
    """جلد هر آلبوم را با یک کوئری برای همه پیدا می‌کند (نه یکی‌یکی)."""
    albums = list(albums)
    missing = [a.pk for a in albums
               if not (a.cover_id and a.cover and a.cover.image and a.cover.is_active)]
    firsts = {}
    if missing:
        for photo in (Gallery.objects.filter(album_id__in=missing, is_active=True,
                                             media_type='image')
                      .exclude(image='').order_by('album_id', 'order', 'created_at')):
            firsts.setdefault(photo.album_id, photo)
    for a in albums:
        a.cover_img = a.cover if a.pk not in missing else firsts.get(a.pk)
        a.jalali_year = ''
        if a.event_date:
            from core.jalali import to_jdatetime
            jd = to_jdatetime(a.event_date)
            a.jalali_year = str(jd.year) if jd else ''
    return albums


def gallery_view(request):
    """گالری: آلبوم‌های مراسم، با فیلتر دسته، سال و جست‌وجو."""
    albums_qs = _public_albums()
    categories = (GalleryCategory.objects
                  .filter(albums__in=albums_qs.values('pk')).distinct())

    cat = request.GET.get('cat', '').strip()
    q = request.GET.get('q', '').strip()
    year = request.GET.get('year', '').strip()

    filtered = albums_qs
    if cat:
        filtered = filtered.filter(category__slug=cat)
    if q:
        filtered = filtered.filter(Q(title__icontains=q) | Q(description__icontains=q)
                                   | Q(location__icontains=q))
    albums = _attach_covers(filtered)
    years = sorted({a.jalali_year for a in _attach_covers(albums_qs) if a.jalali_year},
                   reverse=True)
    if year:
        albums = [a for a in albums if a.jalali_year == year]

    featured = None
    if not (cat or q or year):
        featured = next((a for a in albums if a.is_featured), None)
        if featured:
            albums = [a for a in albums if a.pk != featured.pk]

    loose = (Gallery.objects.filter(album__isnull=True, is_active=True, media_type='image')
             .exclude(image=''))
    if q:
        loose = loose.filter(Q(title__icontains=q) | Q(description__icontains=q))
    show_loose = not (cat or year)

    total_photos = Gallery.objects.filter(is_active=True, media_type='image').exclude(image='')
    context = {
        'featured': featured,
        'albums': albums,
        'categories': categories,
        'years': years,
        'active_cat': cat,
        'active_year': year,
        'q': q,
        'loose_images': loose if show_loose else [],
        'stats': {
            'albums': albums_qs.count(),
            'photos': total_photos.count(),
            'categories': categories.count(),
        },
        'page_title': 'گالری تصاویر',
    }
    return render(request, 'core/gallery.html', context)


def gallery_album(request, slug):
    """یک مراسم: همهٔ عکس‌هایش با نمایشگر تمام‌صفحه."""
    album = get_object_or_404(
        GalleryAlbum.objects.select_related('category', 'news', 'cover'),
        slug=slug, is_active=True)
    GalleryAlbum.objects.filter(pk=album.pk).update(views_count=F('views_count') + 1)
    album.views_count += 1

    photos = list(album.public_photos().order_by('order', 'created_at'))
    cover = album.cover_photo

    public = _public_albums()
    ordered = list(public.order_by('-event_date', '-created_at').values_list('pk', flat=True))
    newer = older = None
    if album.pk in ordered:
        i = ordered.index(album.pk)
        ids = {'newer': ordered[i - 1] if i > 0 else None,
               'older': ordered[i + 1] if i + 1 < len(ordered) else None}
        lookup = {a.pk: a for a in GalleryAlbum.objects.filter(pk__in=[v for v in ids.values() if v])}
        newer, older = lookup.get(ids['newer']), lookup.get(ids['older'])

    related = public.exclude(pk=album.pk)
    if album.category_id:
        related = related.filter(category_id=album.category_id)
    related = _attach_covers(related.order_by('-event_date', '-created_at')[:4])

    return render(request, 'core/gallery_album.html', {
        'album': album,
        'photos': photos,
        'cover': cover,
        'newer': newer,
        'older': older,
        'related': related,
        'page_title': album.title,
    })


# ─── حوزه ریاست ───────────────────────────────────────────────

def councils(request):
    """شوراها و کمیته‌های موسسه."""
    return render(request, 'core/councils.html', {
        'councils': Council.objects.filter(is_active=True),
        'page_title': 'شوراها',
    })


def council_detail(request, slug):
    council = get_object_or_404(Council, slug=slug, is_active=True)
    return render(request, 'core/council_detail.html', {
        'council': council,
        'councils': Council.objects.filter(is_active=True),
        'page_title': council.name,
    })


def presidency(request):
    """ریاست موسسه — رئیس، دفتر، و هیئت رئیسه.

    معاونان از VicePresidency خوانده می‌شوند نه DeputyVice: مدل دوم
    صفر رکورد دارد و همهٔ داده‌های واقعی در اولی است، پس این بخش
    همیشه خالی رندر می‌شد.
    """
    office = PresidencyOffice.objects.first()
    context = {
        'office': office,
        'deputies': VicePresidency.objects.filter(is_active=True).exclude(
            full_name='').exclude(vice_type='ai_innovation'),
        'page_title': 'ریاست موسسه',
    }
    return render(request, 'core/presidency.html', context)


def presidency_office(request):
    office = PresidencyOffice.objects.first()
    units = PresidencyOfficeUnit.objects.filter(is_active=True)
    context = {
        'office': office,
        'units': units,
        'page_title': 'دفتر ریاست',
    }
    return render(request, 'core/presidency_office.html', context)


def presidency_office_unit(request, slug):
    unit = get_object_or_404(PresidencyOfficeUnit, slug=slug, is_active=True)
    office = PresidencyOffice.objects.first()
    units = PresidencyOfficeUnit.objects.filter(is_active=True)
    context = {
        'unit': unit,
        'office': office,
        'units': units,
        'page_title': unit.title,
    }
    return render(request, 'core/presidency_office_unit.html', context)


def deputies(request):
    """«معاونین دانشگاه» و «معاونت‌ها» یک چیز بودند با دو صفحه.

    این یکی از DeputyVice می‌خواند که صفر رکورد دارد، پس همیشه صفحهٔ
    خالی نشان می‌داد؛ آن یکی از VicePresidency می‌خواند و داده دارد.
    به‌جای نگه‌داشتن دو صفحه برای یک مفهوم، این نشانی به آن یکی
    هدایت می‌شود تا لینک‌های قدیمی هم نشکنند.
    """
    return redirect('core:vices_list', permanent=True)


def international_office(request):
    office = InternationalOffice.objects.first()
    activities = InternationalActivity.objects.filter(is_active=True)
    agreements = activities.filter(activity_type='agreement')
    exchanges = activities.filter(activity_type='exchange')
    joint_research = activities.filter(activity_type='joint_research')
    conferences = activities.filter(activity_type='conference')
    scholarships = activities.filter(activity_type='scholarship')
    context = {
        'office': office,
        'activities': activities,
        'agreements': agreements,
        'exchanges': exchanges,
        'joint_research': joint_research,
        'conferences': conferences,
        'scholarships': scholarships,
        'page_title': 'دفتر همکاری‌های علمی و بین‌الملل',
    }
    return render(request, 'core/international_office.html', context)


def public_relations(request):
    pr = PublicRelations.objects.first()
    press_releases = PressRelease.objects.filter(is_active=True)
    context = {
        'pr': pr,
        'press_releases': press_releases,
        'page_title': 'مدیریت روابط عمومی',
    }
    return render(request, 'core/public_relations.html', context)


def security_office(request):
    office = SecurityOffice.objects.first()
    context = {
        'office': office,
        'page_title': 'حراست',
    }
    return render(request, 'core/security_office.html', context)


# ─── معاونت‌ها ────────────────────────────────────────────────

def vices_list(request):
    """معاونت‌های موسسه.

    فهرست از context_processor می‌آید (`nav_vices`) — همان ساختاری
    که نوار بالای سایت از آن می‌خواند. پیش از این صفحه فهرست خودش
    را می‌ساخت و ترتیبش با منو یکی نبود.
    """
    return render(request, 'core/vices_list.html', {
        'page_title': 'معاونت‌ها',
    })


def ai_center(request):
    """مرکز هوش مصنوعی و نوآوری — در فهرست معاونت‌ها."""
    return _vice_page(request, 'ai_innovation')


def vice_detail(request, vice_type):
    """صفحه جزئیات یک معاونت"""
    if vice_type == 'ai_innovation':
        # چند ساعتی معاونت بود؛ لینک‌های پخش‌شده نباید بشکنند
        return redirect('core:ai_center', permanent=True)
    return _vice_page(request, vice_type)


def _vice_page(request, vice_type):
    VALID = [v[0] for v in VicePresidency.VICE_TYPE_CHOICES]
    if vice_type not in VALID:
        from django.http import Http404
        raise Http404
    vice = VicePresidency.objects.filter(vice_type=vice_type, is_active=True).first()
    units = ViceUnit.objects.filter(vice=vice, is_active=True) if vice else []
    projects = ViceAchievement.objects.filter(vice=vice, is_active=True) if vice else []
    # نام فارسی برای page_title
    label_map = dict(VicePresidency.VICE_TYPE_CHOICES)
    page_title = label_map.get(vice_type, 'معاونت')
    # عنوانی که موسسه در پنل نوشته، بر عنوان پیش‌فرض مقدم است
    if vice is not None and (vice.title or '').strip():
        page_title = vice.title.strip()
    context = {
        'vice': vice,
        'vice_type': vice_type,
        'page_title': page_title,
        'units': units,
        'projects': projects,
    }
    if vice_type == 'ai_innovation':
        by_kind = {}
        for unit in units:
            by_kind.setdefault(unit.kind, []).append(unit)
        context['by_kind'] = by_kind
        return render(request, 'core/vice_ai.html', context)
    return render(request, 'core/vice_detail.html', context)


def ai_product(request, slug):
    return _product_page(request, 'ai_innovation', slug)


def vice_product(request, vice_type, slug):
    if vice_type == 'ai_innovation':
        return redirect('core:ai_product', slug=slug, permanent=True)
    return _product_page(request, vice_type, slug)


def _product_page(request, vice_type, slug):
    """صفحهٔ جزئیات یک محصول / دستاورد."""
    from django.shortcuts import get_object_or_404

    products = ViceAchievement.objects.filter(
        vice__vice_type=vice_type, vice__is_active=True, is_active=True,
    ).exclude(slug='').select_related('vice')
    product = get_object_or_404(products, slug=slug)
    return render(request, 'core/vice_product.html', {
        'product': product,
        'vice': product.vice,
        'others': products.exclude(pk=product.pk)[:4],
        'page_title': product.title,
    })


def captcha_image(request):
    """تصویر کپچای فعلی.

    هر بار پاسخ تازه‌ای می‌دهد، پس باید کاملاً بدون کش باشد — وگرنه
    دکمهٔ «تصویر تازه» همان عکس قبلی را از حافظهٔ مرورگر برمی‌دارد.
    """
    from django.http import HttpResponse
    from core import captcha

    if request.GET.get('new'):
        captcha.new_challenge(request.session)

    response = HttpResponse(captcha.render(request.session),
                            content_type='image/png')
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response['Pragma'] = 'no-cache'
    return response
