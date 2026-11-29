/* ============================================================
   PROJECTS ON A PERSON'S PAGE

   Reads assets/data/projects-by-person.json, which
   tools/build_member_projects.py generates from the project
   pages themselves. Add somebody to a project page and their
   profile picks it up on the next build: the people pages are
   never edited for this.

   Renders nothing when a person has no projects, so a missing
   data file leaves the page exactly as it was.
   ============================================================ */
(function () {
  'use strict';

  var slot = document.querySelector('[data-member-projects]');
  if (!slot) return;

  // the profile's own filename is the person's identifier
  var slug = (location.pathname.split('/').pop() || '').replace(/\.html$/, '');
  if (!slug) return;

  fetch('../assets/data/projects-by-person.json', { cache: 'no-cache' })
    .then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    })
    .then(function (data) {
      var items = (data.people || {})[slug] || [];
      if (!items.length) return;

      function esc(s) {
        return String(s == null ? '' : s)
          .replace(/&/g, '&amp;').replace(/</g, '&lt;')
          .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
      }

      // The role is already obvious from the person's own title, so only the
      // project's status is worth repeating here, in brackets.
      var rows = items.map(function (p) {
        return '<li class="mproj__item">' +
                 '<a href="../' + esc(p.href) + '">' + esc(p.title) + '</a>' +
                 (p.status ? ' <span class="mproj__meta">(' + esc(p.status) + ')</span>' : '') +
               '</li>';
      }).join('');

      slot.innerHTML =
        '<section class="mproj">' +
          '<h2 class="mproj__title">Project' + (items.length === 1 ? '' : 's') + '</h2>' +
          '<ul class="mproj__list">' + rows + '</ul>' +
        '</section>';
    })
    .catch(function (err) {
      console.warn('projects-by-person.json not available:', err);
    });
})();