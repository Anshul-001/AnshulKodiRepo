'''
movierulz deccandelight plugin
Copyright (C) 2016 gujal

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program. If not, see <http://www.gnu.org/licenses/>.
'''
from resources.lib import client
from resources.lib.base import Scraper
from resources.lib.htmlutils import absolute, document, thumbnail
from six.moves import urllib_parse
import re


class dcine(Scraper):
    def __init__(self):
        Scraper.__init__(self)
        self.bu = self.resolve_domain('dcine', ['https://www.desi-cinemas.to/'],
                                      'movie/hindi/', 'TPost B')
        self.icon = self.ipath + 'dcine.png'
        self.list = {'01Latest movies': self.bu + 'movie/',
                     '02Hindi Movies': self.bu + 'movie/hindi/',
                     '03Hindi Dubbed': self.bu + 'hindi-dubbed/',
                     '04Telugu': self.bu + 'movie/telugu/',
                     '05Tamil': self.bu + 'movie/tamilzv/',
                     '06Punjabi': self.bu + 'movie/punjabii/',
                     '07English': self.bu + 'movie/english/',
                     '99[COLOR yellow]** Search **[/COLOR]': self.bu + '?s='}

    def get_menu(self):
        return (self.list, 7, self.icon)

    def get_items(self, url):
        movies = []
        if url[-3:] == '?s=':
            search_text = self.get_SearchQuery('Desi Cinemas')
            search_text = urllib_parse.quote_plus(search_text)
            url = url + search_text

        soup = document(client.request(url, headers=self.hdr))
        items = soup.select('ul.MovieList article.TPost.B')

        for item in items:
            heading = item.select_one('h2.Title, h2')
            link = item.select_one('h2 a[href], a[href*="/movies/"]')
            page = absolute(url, link['href']) if link else ''
            if not page or not heading:
                continue
            title = heading.get_text(' ', strip=True)
            year = item.select_one('span.Date')
            if year and re.fullmatch(r'\d{4}', year.get_text(strip=True)):
                title += ' (' + year.get_text(strip=True) + ')'
            movies.append((title, thumbnail(item, url, self.icon), page))

        arrow = soup.select_one('.nav-links .fa-arrow-right')
        link = arrow.find_parent('a', href=True) if arrow else None
        next_page = absolute(url, link['href']) if link else ''
        if next_page and next_page != url:
            movies.append(('Next Page...', self.nicon, next_page))

        return (movies, 8)

    def get_videos(self, url):
        soup = document(client.request(url, headers=self.hdr))
        videos, seen = [], set()
        for frame in soup.select('.VideoPlayer .Video iframe, .Video iframe'):
            target = absolute(url, frame.get('data-litespeed-src') or frame.get('data-src') or frame.get('src'))
            if not target or target in seen:
                continue
            seen.add(target)
            parsed = urllib_parse.urlsplit(target)
            if parsed.netloc == urllib_parse.urlsplit(url).netloc and 'trembed' in dict(urllib_parse.parse_qsl(parsed.query)):
                embed = document(client.request(target, headers=self.hdr, referer=url))
                for player in embed.select('iframe[src]'):
                    media = absolute(target, player['src'])
                    if media and media not in seen:
                        seen.add(media)
                        self.resolve_media(media, videos)
            else:
                self.resolve_media(target, videos)
        for link in soup.select('ul.MovieList a.Button[href]'):
            target = absolute(url, link['href'])
            if target and target not in seen:
                seen.add(target)
                self.resolve_media(target, videos)
        return sorted(videos)
