/* نمایشگر تمام‌صفحهٔ گالری
 *
 * هر ظرف [data-gallery] یک مجموعه است؛ دکمه‌های .gx-photo داخلش، با
 * data-src (عکس کامل)، data-caption و data-credit، عکس‌های آن‌اند.
 *
 * امکانات: کلیدهای جهت (راست‌به‌چپ)، کشیدن انگشت، نمایش خودکار،
 * تمام‌صفحه، دانلود، اشتراک‌گذاری لینک مستقیم همان عکس (#photo-۵)،
 * نوار عکس‌های کوچک، و بارگذاری پیشاپیش عکس‌های همسایه.
 */
(function () {
    'use strict';

    var DELAY = 4000;
    var FA = '۰۱۲۳۴۵۶۷۸۹';
    function fa(n) { return String(n).replace(/\d/g, function (d) { return FA[d]; }); }

    var reduceMotion = window.matchMedia &&
        window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    var root, img, counter, caption, thumbs, toast, playBtn, dlBtn;
    var items = [], index = 0, timer = null, lastFocus = null, toastTimer = null;

    function el(tag, cls, html) {
        var n = document.createElement(tag);
        if (cls) n.className = cls;
        if (html) n.innerHTML = html;
        return n;
    }

    function tool(icon, label, onClick) {
        var b = el('button', 'lbx-tool', '<i class="' + icon + '" aria-hidden="true"></i>');
        b.type = 'button';
        b.title = label;
        b.setAttribute('aria-label', label);
        if (onClick) b.addEventListener('click', onClick);
        return b;
    }

    function build() {
        root = el('div', 'lbx');
        root.setAttribute('role', 'dialog');
        root.setAttribute('aria-modal', 'true');
        root.setAttribute('aria-label', 'نمایشگر عکس');
        root.style.setProperty('--lbx-delay', DELAY + 'ms');

        var top = el('div', 'lbx-top');
        counter = el('span', 'lbx-counter');
        counter.setAttribute('aria-live', 'polite');
        playBtn = tool('fas fa-play', 'نمایش خودکار (فاصله)', togglePlay);
        dlBtn = el('a', 'lbx-tool', '<i class="fas fa-download" aria-hidden="true"></i>');
        dlBtn.title = 'دانلود عکس';
        dlBtn.setAttribute('aria-label', 'دانلود عکس');
        dlBtn.setAttribute('download', '');
        top.appendChild(counter);
        top.appendChild(playBtn);
        top.appendChild(tool('fas fa-share-alt', 'اشتراک‌گذاری این عکس', share));
        top.appendChild(dlBtn);
        if (document.documentElement.requestFullscreen) {
            top.appendChild(tool('fas fa-expand', 'تمام‌صفحه (F)', fullscreen));
        }
        top.appendChild(tool('fas fa-times', 'بستن (Esc)', close));

        var stage = el('div', 'lbx-stage');
        img = el('img', 'lbx-img');
        img.alt = '';
        var prev = el('button', 'lbx-nav lbx-prev', '<i class="fas fa-chevron-right" aria-hidden="true"></i>');
        var next = el('button', 'lbx-nav lbx-next', '<i class="fas fa-chevron-left" aria-hidden="true"></i>');
        prev.type = next.type = 'button';
        prev.setAttribute('aria-label', 'عکس قبلی');
        next.setAttribute('aria-label', 'عکس بعدی');
        prev.addEventListener('click', function () { go(index - 1, true); });
        next.addEventListener('click', function () { go(index + 1, true); });
        stage.appendChild(prev);
        stage.appendChild(img);
        stage.appendChild(next);
        toast = el('div', 'lbx-toast');
        stage.appendChild(toast);

        // بستن با کلیک روی فضای خالی
        stage.addEventListener('click', function (e) { if (e.target === stage) close(); });

        // کشیدن انگشت؛ در راست‌به‌چپ، کشیدن به راست یعنی عکس بعد
        var x0 = null, y0 = null;
        stage.addEventListener('touchstart', function (e) {
            x0 = e.touches[0].clientX; y0 = e.touches[0].clientY;
        }, { passive: true });
        stage.addEventListener('touchend', function (e) {
            if (x0 === null) return;
            var dx = e.changedTouches[0].clientX - x0;
            var dy = e.changedTouches[0].clientY - y0;
            x0 = null;
            if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) go(index + (dx > 0 ? 1 : -1), true);
            else if (dy > 90 && Math.abs(dy) > Math.abs(dx)) close();
        });

        caption = el('div', 'lbx-caption');
        var progress = el('div', 'lbx-progress', '<span></span>');
        thumbs = el('div', 'lbx-thumbs');
        thumbs.setAttribute('aria-label', 'فهرست عکس‌ها');

        root.appendChild(top);
        root.appendChild(stage);
        root.appendChild(caption);
        root.appendChild(progress);
        root.appendChild(thumbs);
        document.body.appendChild(root);

        document.addEventListener('keydown', onKey);
    }

    function onKey(e) {
        if (!root || !root.classList.contains('is-open')) return;
        switch (e.key) {
            case 'Escape': close(); break;
            case 'ArrowLeft': go(index + 1, true); break;
            case 'ArrowRight': go(index - 1, true); break;
            case 'Home': go(0, true); break;
            case 'End': go(items.length - 1, true); break;
            case ' ': e.preventDefault(); togglePlay(); return;
            case 'f': case 'F': case 'ب': fullscreen(); break;
            case 'Tab': trap(e); return;
            default: return;
        }
        e.preventDefault();
    }

    function trap(e) {
        var f = root.querySelectorAll('button, a[href]');
        if (!f.length) return;
        var first = f[0], last = f[f.length - 1];
        if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
        else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
    }

    function collect(group) {
        return Array.prototype.map.call(group.querySelectorAll('.gx-photo'), function (b) {
            return {
                src: b.getAttribute('data-src'),
                thumb: (b.querySelector('img') || {}).src || b.getAttribute('data-src'),
                caption: b.getAttribute('data-caption') || '',
                credit: b.getAttribute('data-credit') || ''
            };
        });
    }

    function renderThumbs() {
        thumbs.innerHTML = '';
        thumbs.hidden = items.length < 2;
        items.forEach(function (it, i) {
            var b = el('button');
            b.type = 'button';
            b.setAttribute('aria-label', 'عکس ' + fa(i + 1));
            var t = el('img');
            t.src = it.thumb;
            t.alt = '';
            t.loading = 'lazy';
            b.appendChild(t);
            b.addEventListener('click', function () { go(i, true); });
            thumbs.appendChild(b);
        });
    }

    function preload(i) {
        var it = items[(i + items.length) % items.length];
        if (it) { var p = new Image(); p.src = it.src; }
    }

    function go(i, manual) {
        if (!items.length) return;
        index = (i + items.length) % items.length;
        var it = items[index];
        img.classList.add('is-loading');
        img.onload = function () { img.classList.remove('is-loading'); };
        img.src = it.src;
        img.alt = it.caption;
        counter.textContent = fa(index + 1) + ' از ' + fa(items.length);
        caption.innerHTML = '';
        if (it.caption) caption.appendChild(document.createTextNode(it.caption));
        if (it.credit) {
            var s = el('small');
            s.textContent = 'عکس: ' + it.credit;
            caption.appendChild(s);
        }
        dlBtn.href = it.src;
        Array.prototype.forEach.call(thumbs.children, function (b, k) {
            b.classList.toggle('is-current', k === index);
            if (k === index) {
                b.setAttribute('aria-current', 'true');
                b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: reduceMotion ? 'auto' : 'smooth' });
            } else {
                b.removeAttribute('aria-current');
            }
        });
        if (history.replaceState) history.replaceState(null, '', '#photo-' + (index + 1));
        preload(index + 1);
        preload(index - 1);
        if (manual && timer) restartProgress();
    }

    function restartProgress() {
        clearInterval(timer);
        root.classList.remove('is-playing');
        void root.offsetWidth; // نوار پیشرفت از صفر شروع شود
        root.classList.add('is-playing');
        timer = setInterval(function () {
            go(index + 1);
            root.classList.remove('is-playing');
            void root.offsetWidth;
            root.classList.add('is-playing');
        }, DELAY);
    }

    function togglePlay() {
        if (timer) {
            clearInterval(timer);
            timer = null;
            root.classList.remove('is-playing');
            playBtn.innerHTML = '<i class="fas fa-play" aria-hidden="true"></i>';
            playBtn.classList.remove('is-on');
        } else {
            playBtn.innerHTML = '<i class="fas fa-pause" aria-hidden="true"></i>';
            playBtn.classList.add('is-on');
            restartProgress();
        }
    }

    function say(msg) {
        toast.textContent = msg;
        toast.classList.add('is-shown');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(function () { toast.classList.remove('is-shown'); }, 1800);
    }

    function share() {
        var url = location.href.split('#')[0] + '#photo-' + (index + 1);
        var data = { title: document.title, text: items[index].caption, url: url };
        if (navigator.share) {
            navigator.share(data).catch(function () {});
        } else if (navigator.clipboard) {
            navigator.clipboard.writeText(url).then(function () { say('لینک این عکس کپی شد'); },
                function () { say(url); });
        } else {
            say(url);
        }
    }

    function fullscreen() {
        if (document.fullscreenElement) document.exitFullscreen();
        else if (root.requestFullscreen) root.requestFullscreen().catch(function () {});
    }

    function open(group, i, autoplay) {
        if (!root) build();
        items = collect(group);
        if (!items.length) return;
        lastFocus = document.activeElement;
        renderThumbs();
        root.classList.add('is-open');
        document.body.classList.add('lbx-lock');
        go(i);
        root.querySelector('.lbx-tool').focus();
        if (autoplay && !timer) togglePlay();
    }

    function close() {
        if (!root || !root.classList.contains('is-open')) return;
        if (timer) togglePlay();
        if (document.fullscreenElement) document.exitFullscreen();
        root.classList.remove('is-open');
        document.body.classList.remove('lbx-lock');
        if (history.replaceState) history.replaceState(null, '', location.pathname + location.search);
        if (lastFocus && lastFocus.focus) lastFocus.focus();
    }

    document.addEventListener('click', function (e) {
        var photo = e.target.closest('.gx-photo');
        if (photo) {
            var group = photo.closest('[data-gallery]');
            if (!group) return;
            e.preventDefault();
            var all = Array.prototype.indexOf.call(group.querySelectorAll('.gx-photo'), photo);
            open(group, all);
            return;
        }
        var play = e.target.closest('[data-gallery-play]');
        if (play) {
            var target = document.querySelector(play.getAttribute('data-gallery-play'));
            if (target) open(target, 0, true);
        }
        var shareAlbum = e.target.closest('[data-share-album]');
        if (shareAlbum) {
            var url = location.href.split('#')[0];
            if (navigator.share) {
                navigator.share({ title: document.title, url: url }).catch(function () {});
            } else if (navigator.clipboard) {
                navigator.clipboard.writeText(url).then(function () {
                    var label = shareAlbum.querySelector('span');
                    if (!label) return;
                    var old = label.textContent;
                    label.textContent = 'لینک کپی شد';
                    setTimeout(function () { label.textContent = old; }, 1800);
                });
            }
        }
    });

    // لینک مستقیم به یک عکس: …/گالری/آلبوم/#photo-7
    document.addEventListener('DOMContentLoaded', function () {
        var m = /^#photo-(\d+)$/.exec(location.hash);
        var group = document.querySelector('[data-gallery]');
        if (m && group) open(group, parseInt(m[1], 10) - 1);
    });
})();
