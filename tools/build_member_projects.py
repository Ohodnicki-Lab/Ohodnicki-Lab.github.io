#!/usr/bin/env python3
"""Work out which projects each lab member is on, and write the answer to
assets/data/projects-by-person.json.

Run by .github/workflows/member-projects.yml whenever anything under
research/projects/ changes. Nobody edits the people pages: they read this file
and render their own project list.

The people named on a project page are already links to their profiles, so
those links are the identifier. Anyone without a profile page is named in plain
text on the project page and is simply skipped here.
"""
import json, os, re, glob
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECTS = os.path.join(ROOT, 'research', 'projects')
OUT = os.path.join(ROOT, 'assets', 'data', 'projects-by-person.json')

# the principal investigator is on everything, so his own page says so in prose
# rather than listing all of them
SKIP = {'paul-ohodnicki'}


class Reader(HTMLParser):
    """Pull the title, status and people out of one project page.

    Hand-rolled rather than using an HTML library so the Action needs nothing
    installing: the standard library is enough.
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ''
        self.status = ''
        self.people = []          # (slug, display name, role)
        self._in_h1 = False
        self._in_status = False
        self._in_people = 0
        self._link = None         # slug of the person whose name we are reading
        self._name = ''
        self._in_role = False
        self._role = ''

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get('class', '')
        if tag == 'h1':
            self._in_h1 = True
        elif tag == 'span' and 'status' in cls.split():
            self._in_status = True
        elif tag == 'ul' and 'facts--people' in cls:
            self._in_people = 1
        elif self._in_people and tag == 'a':
            m = re.search(r'people/([a-z0-9\-]+)\.html', a.get('href', ''))
            if m:
                self._link, self._name = m.group(1), ''
        elif self._in_people and tag == 'span':
            self._in_role, self._role = True, ''

    def handle_endtag(self, tag):
        if tag == 'h1':
            self._in_h1 = False
        elif tag == 'span' and self._in_status:
            self._in_status = False
        elif tag == 'span' and self._in_role:
            self._in_role = False
        elif tag == 'ul' and self._in_people:
            self._in_people = 0
        elif tag == 'a' and self._link:
            pass                               # role follows the name, so wait
        elif tag == 'li' and self._link:
            self.people.append((self._link, self._name.strip(), self._role.strip()))
            self._link, self._name, self._role = None, '', ''

    def handle_data(self, data):
        if self._in_h1:
            self.title += data
        elif self._in_status:
            self.status += data
        elif self._in_role:
            self._role += data
        elif self._link is not None:
            self._name += data


def main():
    by_person, pages = {}, 0
    for path in sorted(glob.glob(os.path.join(PROJECTS, '*.html'))):
        r = Reader()
        r.feed(open(path, encoding='utf-8').read())
        if not r.title.strip():
            continue
        pages += 1
        entry_base = {
            'title': r.title.strip(),
            'href': 'research/projects/' + os.path.basename(path),
            'status': r.status.strip(),
        }
        for slug, name, role in r.people:
            if slug in SKIP:
                continue
            entry = dict(entry_base)
            entry['role'] = role
            by_person.setdefault(slug, []).append(entry)

    # newest-looking first: ongoing before completed, then by title
    order = {'Ongoing': 0, 'Just starting': 1, '': 2, 'Completed': 3}
    for slug in by_person:
        by_person[slug].sort(key=lambda e: (order.get(e['status'], 2), e['title']))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'generated_from': pages, 'people': by_person}, f,
                  ensure_ascii=False, indent=1)

    print(f'read {pages} project pages')
    print(f'wrote {os.path.relpath(OUT, ROOT)}: {len(by_person)} people')
    for slug, items in sorted(by_person.items(), key=lambda kv: -len(kv[1]))[:8]:
        print(f'   {slug:28} {len(items)}')


if __name__ == '__main__':
    main()
