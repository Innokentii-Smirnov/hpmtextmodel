from bs4 import Tag
from .bracket import BRACKET_TAG_NAMES

OTHER_AUXILIARY_SYMBOL_TAG_NAMES = [
    'd',
    'corr',
    'note'
]

AUXILIARY_SYMBOL_TAG_NAMES = set(BRACKET_TAG_NAMES + OTHER_AUXILIARY_SYMBOL_TAG_NAMES)

def is_auxiliary_symbol(tag: Tag) -> bool:
    return tag.name in AUXILIARY_SYMBOL_TAG_NAMES

def remove_auxiliary_symbols(tag: Tag) -> None:
    for child in list(tag.children):
        if isinstance(child, Tag) and is_auxiliary_symbol(child):
            child.extract()

if __name__ == '__main__':
    import sys
    from bs4 import BeautifulSoup as Soup
    print(AUXILIARY_SYMBOL_TAG_NAMES)
    word_xml = '<w>' + sys.argv[1] + '</w>'
    soup = Soup(word_xml, 'xml')
    word_element = soup.w
    assert isinstance(word_element, Tag)
    remove_auxiliary_symbols(word_element)
    print(word_element)
