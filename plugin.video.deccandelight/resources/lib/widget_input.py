"""Share a settled Arctic Fuse 2 query between the service and Kodi directories."""

from urllib.parse import quote_plus


READY = 'IndianMovieHub.SearchReady'
ENCODED = 'IndianMovieHub.SearchEncoded'
EDIT_LABEL = 'Control.GetLabel(9099).index(1)'
SEARCH_WINDOW = '[Window.IsVisible(1105) | Window.IsVisible(1185)]'
DEBOUNCE = 0.55
LIMIT = 160


def current_query(xbmc):
    if xbmc.getSkinDir() != 'skin.arctic.fuse.2' or not xbmc.getCondVisibility(SEARCH_WINDOW):
        return None
    return xbmc.getInfoLabel(EDIT_LABEL).strip()[:LIMIT]


class Debouncer:
    def __init__(self):
        self.pending = None
        self.published = None
        self.since = 0

    def update(self, query, now, ready=True):
        if query != self.pending:
            self.pending = query
            self.since = now
        if query == self.published:
            return None
        if query and (not ready or now - self.since < DEBOUNCE):
            return None
        self.published = query
        return quote_plus(query or '')
