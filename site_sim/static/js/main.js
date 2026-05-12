/* IMDb Mock - Main JavaScript */

document.addEventListener('DOMContentLoaded', function() {

    // ========== Watchlist functionality ==========
    document.querySelectorAll('.watch-btn, [data-action="add-watchlist"]').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            var titleId = this.dataset.titleId;
            if (!titleId) {
                // Toggle visual state only
                if (this.textContent.trim() === '+ Watchlist') {
                    this.textContent = '✓ Added';
                    this.style.color = '#4caf50';
                    this.style.borderColor = '#4caf50';
                } else {
                    this.textContent = '+ Watchlist';
                    this.style.color = '#5799EF';
                    this.style.borderColor = '';
                }
                return;
            }

            fetch('/api/watchlist/add', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({title_id: titleId})
            }).then(function(r) { return r.json(); }).then(function(data) {
                if (data.success) {
                    btn.textContent = '✓ Added';
                    btn.style.color = '#4caf50';
                }
            }).catch(function() {
                // Fallback: toggle visually
                btn.textContent = '✓ Added';
                btn.style.color = '#4caf50';
            });
        });
    });

    // ========== Smooth scroll for anchor links ==========
    document.querySelectorAll('a[href^="#"]').forEach(function(link) {
        link.addEventListener('click', function(e) {
            var target = document.querySelector(this.getAttribute('href'));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });

    // ========== Search form validation ==========
    var searchForm = document.querySelector('.nav-search');
    if (searchForm) {
        searchForm.addEventListener('submit', function(e) {
            var input = this.querySelector('.nav-search-input');
            if (input && input.value.trim() === '') {
                e.preventDefault();
                input.focus();
                input.style.boxShadow = '0 0 0 2px #F5C518';
                setTimeout(function() {
                    input.style.boxShadow = '';
                }, 2000);
            }
        });
    }

    // ========== Horizontal scroll with mouse wheel ==========
    document.querySelectorAll('.movie-carousel, .featured-carousel, .category-tags').forEach(function(carousel) {
        carousel.addEventListener('wheel', function(e) {
            if (Math.abs(e.deltaX) < Math.abs(e.deltaY)) {
                e.preventDefault();
                carousel.scrollLeft += e.deltaY;
            }
        }, { passive: false });
    });

    // ========== Rating button interaction ==========
    document.querySelectorAll('.rate-btn').forEach(function(btn) {
        btn.addEventListener('click', function(e) {
            e.preventDefault();
            // In a full implementation, this would open a rating modal
            var current = this.textContent.trim();
            if (current.indexOf('Rate') !== -1) {
                var rating = prompt('Rate this title (1-10):');
                if (rating && !isNaN(rating) && rating >= 1 && rating <= 10) {
                    this.innerHTML = '&#9733; ' + rating + '/10';
                    this.style.color = '#F5C518';
                    this.style.borderColor = '#F5C518';
                }
            }
        });
    });

});
