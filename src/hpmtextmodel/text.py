from __future__ import annotations
from dataclasses import dataclass
from collections.abc import Iterable
import os
from os import path
from io import TextIOBase
from logging import getLogger
from typing import Literal, Sequence, IO, Optional
from itertools import chain
from more_itertools import split_before, split_at
from bs4 import Tag, BeautifulSoup
from bs4.dammit import EntitySubstitution
from .line import Line
from .word import Word
from .morph import Annotation
from .formatter import CustomFormatter
from .bracket import BracketType
from .language import Language

SentenceBoundary = Literal['clb', 'parsep', 'parsep_dbl']

logger = getLogger(__name__)
extension = '.xml'

custom_formatter = CustomFormatter(entity_substitution=EntitySubstitution.substitute_xml)

def is_ao_manuscripts(tag: Tag) -> bool:
  return tag.prefix == 'AO' and tag.name == 'Manuscripts'

@dataclass
class Text:
  rel_path: str
  text_id: str
  text_tag: Tag
  text_lang: str
  soup: BeautifulSoup

  def store(self, outfile: str) -> None:
    with open(outfile, 'w', encoding='utf-8') as fout:
      outfile_text = self.soup.decode(formatter=custom_formatter)
      fout.write(outfile_text)

  def store_in(self, corpus_directory: str) -> None:
    subdirectory = path.join(corpus_directory, self.rel_path)
    os.makedirs(subdirectory, exist_ok=True)
    file_name = path.join(subdirectory, self.text_id + '.xml')
    self.store(file_name)

  @property
  def lines(self) -> Iterable[Line]:
    tokens = list[Tag]()
    for page_element in self.text_tag.children:
      if isinstance(page_element, Tag):
        tokens.append(page_element)
    if len(tokens) > 0 and is_ao_manuscripts(tokens[0]):
      tokens = tokens[1:]
    for line_elements in split_before(tokens,
                                      lambda tag: tag.name == 'lb'):
      line = Line.parse(self.rel_path, self.text_id, line_elements, self.text_lang, self.soup)
      yield line

  @property
  def words_and_boundaries(self) -> Iterable[tuple[Tag, str]]:
    for line in self.lines:
      for tag in line:
        if tag.name in {'w', 'clb', 'parsep', 'parsep_dbl'}:
          yield tag, line.language

  def sentences(self, sentence_boundaries: Sequence[SentenceBoundary]) -> Iterable[Iterable[tuple[Tag, str]]]:
    return split_at(self.words_and_boundaries,
                    lambda pair: (pair[0].name in sentence_boundaries and
                                  (pair[0].name != 'clb' or
                                   pair[0].attrs.get('id') == 'CLB')))

  @classmethod
  def parse(cls, rel_path: str, text_id: str, stream: IO[str]) -> Text | None:
    soup = BeautifulSoup(stream, 'xml')
    body_tag = soup.body
    if body_tag is None:
      logger.error('The XML tag "body" could not be found.')
      return None
    text_tag = body_tag.find('text')
    if text_tag is None:
      logger.error('The XML tag "text" could not be found.')
      return None
    if not isinstance(text_tag, Tag):
      logger.error('A string was provided instead of the XML tag "text".')
      return None
    if 'xml:lang' in text_tag.attrs and text_tag['xml:lang'] != 'XXXlang':
      text_lang = text_tag['xml:lang']
      if not isinstance(text_lang, str):
        logger.error('The text language attribute had multiple values.')
        return None
      rel_name = path.join(rel_path, text_id + extension)
      logger.info('The text language is set to %s for %s', text_lang, rel_name)
    else:
      text_lang = 'Hit'
    return cls(rel_path, text_id, text_tag, text_lang, soup)

  @property
  def words(self) -> Iterable[Word]:
    return chain.from_iterable(line.words for line in self.lines)

  @property
  def annotations(self) -> Iterable[list[Annotation]]:
    for word in self.words:
      yield word.annotations

  def __len__(self) -> int:
    """ The length of the text in words.
    :return: The number of words in the text.
    """
    return len(self.soup('w'))

  def zip(self, other: Text) -> Iterable[tuple[Word, Word]]:
    for own_word, other_word in zip(self.words, other.words, strict=True):
      if own_word.transliteration != other_word.transliteration:
        message = 'Different words found: {0} and {1}'.format(
          own_word.transliteration, other_word.transliteration
        )
        logger.warning(message)
      yield own_word, other_word

  def normalize_brackets(self, bracket_type: BracketType,
                         language: Optional[Language] = None) -> bool:
    text_modified = False
    for line in self.lines:
      if language is None or line.contains_a_word_in_language(language):
        line_modified = line.normalize_brackets(bracket_type, self.soup)
        if line_modified:
          text_modified = True
    return text_modified

  def unpack_alternative_segmentations(self) -> bool:
    modified = False
    for word in self.words:
      if word.word_segmentation_is_ambiguous():
        word.unpack_alternative_segmentations()
        modified = True
    return modified

  def assign_composite_selections(self) -> bool:
    modified = False
    for word in self.words:
      if word.word_segmentation_is_ambiguous():
        word.assign_composite_selections()
        modified = True
    return modified

  def delete_not_selected_analyses(self, language: Optional[Language] = None) -> bool:
    modified = False
    for word in self.words:
      if language is None or word.lang == language:
        word_modified = word.delete_not_selected_analyses()
        if word_modified:
          modified = True
    return modified

  def get_words(self, language: str | None) -> Iterable[Word]:
    if language is None:
      return self.words
    else:
      return filter(lambda word: word.lang == language, self.words)

  def replace_translation(self, old_translation: str, new_translation: str, language: str | None) -> bool:
    modified = False
    for word in self.get_words(language):
      word_modified = word.replace_translation(old_translation, new_translation)
      if word_modified:
        modified = True
    return modified
