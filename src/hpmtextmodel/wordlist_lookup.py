import copy
from bs4 import Tag
from .preprocess_for_wordlist_lookup import preprocess_for_wordlist_lookup

def is_on_the_wordlist(tag: Tag, wordlist: set[str]) -> bool:
    tag_copy = copy.copy(tag)
    preprocess_for_wordlist_lookup(tag_copy)
    wordform = tag_copy.decode_contents()
    return wordform in wordlist
