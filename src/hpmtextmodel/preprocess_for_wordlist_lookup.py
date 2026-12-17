from bs4 import Tag
from .replace_final_bracket import replace_final_bracket
from .auxiliary_symbols import remove_auxiliary_symbols

def preprocess_for_wordlist_lookup(tag: Tag) -> None:
    replace_final_bracket(tag)
    remove_auxiliary_symbols(tag)

if __name__ == '__main__':
    from bs4 import BeautifulSoup as Soup
    try:
        while (line := input()) != '':
            word_element_content = line.strip()
            word_element_xml = '<w>' + word_element_content + '</w>'
            soup = Soup(word_element_xml, 'xml')
            word_tag = soup.w
            assert isinstance(word_tag, Tag)
            preprocess_for_wordlist_lookup(word_tag)
            print('{0:40} {1}'.format(word_element_content, word_tag.decode_contents()))
    except EOFError:
        pass
