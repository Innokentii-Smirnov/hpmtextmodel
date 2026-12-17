from bs4 import Tag
from .bracket import get_opening_bracket

OPENING_SQUARE_BRACKET = '['

def replace_final_bracket(tag: Tag) -> None:
    children = list(tag.children)
    if len(children) > 0:
        last_child = children[-1]
        if isinstance(last_child, Tag) and last_child.name == get_opening_bracket('del'):
            last_child.replace_with(OPENING_SQUARE_BRACKET)

if __name__ == '__main__':
    import sys
    from bs4 import BeautifulSoup as Soup
    word_xml = '<w>' + sys.argv[1] + '</w>'
    soup = Soup(word_xml, 'xml')
    word_element = soup.w
    assert isinstance(word_element, Tag)
    replace_final_bracket(word_element)
    print(word_element)
