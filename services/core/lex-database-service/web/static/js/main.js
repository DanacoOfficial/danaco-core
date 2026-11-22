// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
/* Danaco LEX — frontend logic */

document.addEventListener('DOMContentLoaded', function() {
    // Filter chips: submit form on radio change
    document.querySelectorAll('.filter-chip input[type="radio"]').forEach(function(radio) {
        radio.addEventListener('change', function() {
            document.querySelectorAll('.filter-chip').forEach(function(c) { c.classList.remove('active'); });
            this.closest('.filter-chip').classList.add('active');
            this.closest('form').submit();
        });
    });

    // Autocomplete for search (05.09.2026, naprawa 3.2): od 3 znaków, 300 ms
    // po ostatnim znaku, poprzednie nieukończone żądanie jest przerywane;
    // sygnatury dopasowują się „zaczyna się od" (indeks), nie „zawiera".
    var searchInputs = document.querySelectorAll('.hero-search input, .search-bar-full input');
    searchInputs.forEach(function(input) {
        var timer, kontroler = null;
        input.addEventListener('input', function() {
            clearTimeout(timer);
            var val = this.value.trim();
            if (val.length < 3) { removeDropdown(this); return; }
            var el = this;
            timer = setTimeout(function() {
                if (kontroler) { kontroler.abort(); }
                kontroler = (typeof AbortController !== 'undefined') ? new AbortController() : null;
                fetch('/api/autouzupelnianie?q=' + encodeURIComponent(val),
                      kontroler ? { signal: kontroler.signal } : {})
                    .then(function(r) { return r.ok ? r.json() : []; })
                    .then(function(data) { showDropdown(el, data, val); })
                    .catch(function() {});
            }, 300);
        });

        input.addEventListener('blur', function() {
            var el = this;
            setTimeout(function() { removeDropdown(el); }, 200);
        });
    });

    function showDropdown(input, items, val) {
        removeDropdown(input);
        if (!items || !items.length) return;
        var dd = document.createElement('div');
        dd.className = 'autocomplete-dropdown';
        dd.style.cssText = 'position:absolute;top:100%;left:0;right:0;background:#fff;border:1px solid #ddd;border-radius:8px;box-shadow:0 8px 24px rgba(0,0,0,0.12);z-index:200;max-height:300px;overflow-y:auto;';
        var naglowekOrz = false;
        items.forEach(function(item) {
            if (item.typ === 'orzeczenie' && !naglowekOrz) {
                naglowekOrz = true;
                var h = document.createElement('div');
                h.style.cssText = 'padding:0.4rem 1rem;color:#888;font-size:0.75rem;border-bottom:1px solid #f0f0f0;';
                h.textContent = 'Sygnatury zaczynające się od „' + (val || '') + '”';
                dd.appendChild(h);
            }
            var a = document.createElement('a');
            if (item.typ === 'orzeczenie') {
                a.href = '/orzeczenie/' + item.id;
            } else if (item.typ === 'akt') {
                a.href = '/akt/' + encodeURIComponent(item.skrot || item.label);
            } else {
                a.href = '/szukaj?q=' + encodeURIComponent(item.label);
            }
            a.style.cssText = 'display:block;padding:0.6rem 1rem;border-bottom:1px solid #f0f0f0;color:#2c2c2c;font-size:0.9rem;';
            a.innerHTML = '<strong>' + escHtml(item.label) + '</strong> <span style="color:#999;font-size:0.8rem">' + escHtml(item.opis || '') + '</span>';
            a.addEventListener('mouseenter', function() { this.style.background = '#f5f3ef'; });
            a.addEventListener('mouseleave', function() { this.style.background = ''; });
            dd.appendChild(a);
        });
        var wrapper = input.closest('.search-wrapper, .search-bar-full');
        if (wrapper) {
            wrapper.style.position = 'relative';
            wrapper.appendChild(dd);
        }
    }

    function removeDropdown(input) {
        var wrapper = input.closest('.search-wrapper, .search-bar-full');
        if (wrapper) {
            var dd = wrapper.querySelector('.autocomplete-dropdown');
            if (dd) dd.remove();
        }
    }

    function escHtml(s) {
        var d = document.createElement('div');
        d.textContent = s;
        return d.innerHTML;
    }
});

/* v2.1 — scroll reveal */
(function() {
    document.documentElement.classList.add('js');
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
        document.querySelectorAll('.reveal').forEach(function(el) { el.classList.add('in'); });
        return;
    }
    var io = new IntersectionObserver(function(entries) {
        entries.forEach(function(e) {
            if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
        });
    }, { threshold: 0.08 });
    document.querySelectorAll('.reveal').forEach(function(el) { io.observe(el); });
})();
