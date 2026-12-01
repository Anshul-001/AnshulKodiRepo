"""Publish one search term after typing settles. Inactive outside Arctic Fuse 2."""

import time

import xbmc
import xbmcgui

from resources.lib import widget_input


def run():
    monitor = xbmc.Monitor()
    home = xbmcgui.Window(10000)
    debounce = widget_input.Debouncer()
    home.clearProperty(widget_input.ENCODED)
    home.setProperty(widget_input.READY, '1')
    try:
        while not monitor.abortRequested():
            query = widget_input.current_query(xbmc)
            # The edit control can retain its previous value during keyboard entry.
            if not xbmc.getCondVisibility('Window.IsActive(virtualkeyboard)'):
                # Moving across the letter grid is part of typing too.
                moving = bool(query and xbmc.getCondVisibility('Control.HasFocus(9992)')
                              and xbmc.getGlobalIdleTime() < 1)
                encoded = debounce.update(query, time.monotonic(), ready=not moving)
                if encoded is not None:
                    home.setProperty(widget_input.ENCODED, encoded)
            if monitor.waitForAbort(0.15 if query is not None else 0.5):
                break
    finally:
        home.clearProperty(widget_input.ENCODED)
        home.clearProperty(widget_input.READY)


if __name__ == '__main__':
    run()
