$(document).ready(function() {
    $('a.abstract').click(function() {
        $(this).parent().parent().find(".abstract.hidden").toggleClass('open');
        $(this).parent().parent().find(".bibtex.hidden.open").toggleClass('open');
    });
    $('a.bibtex').click(function() {
        $(this).parent().parent().find(".bibtex.hidden").toggleClass('open');
        $(this).parent().parent().find(".abstract.hidden.open").toggleClass('open');
    });
    // publications page: slide the sections when they are folded or unfolded
    $('.publications summary').click(function(event) {
        event.preventDefault();
        const section = $(this).parent();
        const list = section.children('ol.bibliography');
        const duration = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 250;
        if (list.is(':animated')) return;
        if (section.prop('open')) {
            section.addClass('closing');
            list.slideUp(duration, function() {
                section.prop('open', false).removeClass('closing');
                list.css('display', ''); // so that the browser can still open the section by itself (search, links)
            });
        } else {
            section.prop('open', true);
            list.hide().slideDown(duration);
        }
    });
    $('a').removeClass('waves-effect waves-light');
});
