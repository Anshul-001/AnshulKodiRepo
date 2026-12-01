"""Title matching, provider priority and result captions for search."""

import re
import unicodedata
from difflib import SequenceMatcher


MARKUP = re.compile(r'\[/?(?:COLOR[^\]]*|I|B)\]', re.I)
SUBTITLED = re.compile(r'\s*\[COLOR cyan\]\[I\]with subtitles\[/I\]\[/COLOR\]\s*$', re.I)
LANGUAGES = 'tamil|telugu|hindi|malayalam|kannada|bengali|marathi|punjabi|gujarati|urdu'
LANGUAGE = re.compile(r'(?:[\[(](' + LANGUAGES + r')(?: dubbed)?[\])]|\b('
                      + LANGUAGES + r') dubbed\b)', re.I)
LATIN = re.compile(r'[\u00c0-\u024f\u1e00-\u1eff]')


def search_title(value):
    value = unicodedata.normalize('NFC', MARKUP.sub('', value).casefold())
    # Keep Indic vowel signs together with their letters.
    return ' '.join(''.join(char if char.isalnum() or unicodedata.category(char).startswith('M')
                            else ' ' for char in value).split())


def search_matches(title, terms):
    words = title.split()
    return (all(term in words for term in terms[:-1])
            and any(word.startswith(terms[-1]) for word in words))


def _latin_fold(value):
    return LATIN.sub(lambda m: ''.join(c for c in unicodedata.normalize('NFD', m[0])
                                      if not unicodedata.combining(c)), value)


def variant(query):
    folded = _latin_fold(query)
    if folded != query:
        return folded
    # Common Roman spellings differ in whether a long vowel is doubled.
    alternate = re.sub(r'([aeiou])\1', r'\1', query, flags=re.I)
    return alternate if alternate != query else None


def _one_edit(word, term):
    if not word.isascii() or not term.isascii() or len(term) < 6 or abs(len(word) - len(term)) > 1:
        return False
    changes = SequenceMatcher(None, word, term, autojunk=False).get_opcodes()
    return sum(max(b - a, d - c) for tag, a, b, c, d in changes if tag != 'equal') == 1


def near_match(title, terms):
    words = title.split()
    missing = [term for term in terms if term not in words]
    return len(missing) == 1 and any(_one_edit(word, missing[0]) for word in words)


def rank_results(completed, query, alternate=None, limit=None):
    normalized = search_title(query)
    terms = normalized.split()
    translated = search_title(alternate).split() if alternate else []
    exact, approximate = [], []
    for job, answer in completed:
        if not answer:
            continue
        _, items = answer
        language = job[2]
        for site, mode, movie in items:
            title = search_title(movie[0])
            entry = (site, mode, movie, language)
            if search_matches(title, terms):
                exact.append(entry)
            elif translated and search_matches(title, translated):
                approximate.append(entry)
            elif near_match(title, terms):
                approximate.append(entry)

    return sort_matches(exact or approximate, normalized, limit)


def sort_matches(matches, normalized, limit=None):
    def rank(entry):
        site, _, movie, _ = entry
        title = search_title(movie[0])
        return (title != normalized, not title.startswith(normalized + ' '),
                normalized not in title, len(title), title, site)

    result, seen = [], set()
    for site, mode, movie, language in sorted(matches, key=rank):
        key = (site, movie[2])
        if key not in seen:
            result.append((site, mode, movie, language))
            seen.add(key)
            if limit and len(result) == limit:
                break
    return result


def caption(title, language):
    subtitled = bool(SUBTITLED.search(title))
    if not language:
        match = LANGUAGE.search(title)
        language = next((part for part in match.groups() if part), '') if match else ''
    details = [language.capitalize()] if language else []
    if subtitled:
        details.append('Subtitles')
    return SUBTITLED.sub('', title).strip(), ' · '.join(details)


def timed_key(job):
    return ':'.join((job[0], job[2] or ''))


def prioritize(jobs, timings):
    def key(job):
        site, _, language = job
        if site == 'einthusan' and language in ('telugu', 'tamil'):
            default = 0.9
        elif site in ('tgun', 'gomovies', 'yodesi'):
            default = 1.2
        else:
            default = 1.8
        return timings.get(timed_key(job), default)
    return sorted(jobs, key=key)
