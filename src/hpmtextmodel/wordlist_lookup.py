import copy
from bs4 import Tag
from .preprocess_for_wordlist_lookup import preprocess_for_wordlist_lookup

def is_on_the_wordlist(tag: Tag, wordlist: set[str]) -> bool:
    tag_copy = copy.copy(tag)
    preprocess_for_wordlist_lookup(tag_copy)
    wordform = tag_copy.decode_contents()
    return wordform in wordlist

if __name__ == '__main__':
    import sys
    from bs4 import BeautifulSoup as Soup
    from .loading import load_wordlist
    wordlist_file_name = sys.argv[1]
    wordlist = load_wordlist(wordlist_file_name)
    try:
        while (line := input()) != '':
            word_element_content = line.strip()
            word_element_xml = '<w>' + word_element_content + '</w>'
            soup = Soup(word_element_xml, 'xml')
            word_tag = soup.w
            assert isinstance(word_tag, Tag)
            result = is_on_the_wordlist(word_tag, wordlist)
            print('{0}\t{1}'.format(result, word_element_content))
            assert word_tag.decode_contents() == word_element_content
    except EOFError:
        pass
