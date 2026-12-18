from __future__ import annotations
from dataclasses import dataclass
from collections.abc import Iterable
import re
import math
import regex
from more_itertools import first
from bs4 import BeautifulSoup
from Levenshtein import distance
from ambisegm.gensegm import generate_segmentations
from .selection import Selection
from .morph import Morph, SingleMorph, MultiMorph, Annotation
from .composite_selection import CompositeSelection
from .transcription_preprocessing import preprocess_transcription, preprocess_segmentation
from re import compile
from bs4 import Tag
from bs4.element import NavigableString
from os.path import exists
from os import remove
from logging import getLogger
from .contains_preserved_sign import contains_preserved_sign
from .wordlist_lookup import is_on_the_wordlist
logger = getLogger(__name__)

SELECTION_ATTR = 'mrp0sel'

CHOICE_TAG_NAME = 'choice'
READING_TAG_NAME = 'rdg'
WORD_TAG_NAME = 'w'

# Constants for generate_segmentations
OPTIONAL_BOUNDARY = '(-)'
CONNECTING_STRING = '-'

TRANSCRIPTION_CONNECTING_STRING = ''

bracket_tag_name_pairs = [
  ('⸢', 'laes_in'),
  ('⸣', 'laes_fin')
]

ESC_OPT_BOUNDARY = regex.escape(OPTIONAL_BOUNDARY)
INTERAL_OPTIONAL_BOUNDARY = regex.compile(
  r'(?<!^(\]|\]?x)?)' + ESC_OPT_BOUNDARY + r'(?!(\[|x\[?| )?$)'
)

ANALYSIS_ATTRIBUTE_PREFIX = 'mrp'

def get_analysis_attribute(analysis_number: int) -> str:
  return ANALYSIS_ATTRIBUTE_PREFIX + str(analysis_number)

def word_segmentation_is_ambiguous(transcription: str) -> bool:
  return INTERAL_OPTIONAL_BOUNDARY.search(transcription) is not None

def get_postdet(tag: Tag) -> str | None:
  children = list(tag.children)
  if len(children) > 1:
    postdets = list[str]()
    for child in children[1:]:
      if isinstance(child, Tag) and child.name == 'd':
        postdets.append(child.text)
      elif isinstance(child, NavigableString) and '˽' in child:
        break
    if len(postdets) > 0:
      if len(postdets) > 1:
        logger.error('Ignoring non-first postdeterminatives in %s',
                     tag.decode_contents())
      return first(postdets)
  return None

@dataclass
class Word:
  transliteration: str
  lang: str
  transcription: str | None
  selections: list[Selection | None]
  analyses: dict[int, str]
  det: str | None
  postdet: str | None
  tag: Tag
  soup: BeautifulSoup
  MRP = compile(r'mrp(\d+)')

  @classmethod
  def parse(cls, tag: Tag, default_lang: str, soup: BeautifulSoup) -> Word:
    assert tag.name == 'w'
    transliteration = tag.decode_contents()
    lang = tag.attrs.get('lg', default_lang)
    if not isinstance(lang, str):
      raise ValueError('The attribute lg had a list as a value.')
    if 'trans' in tag.attrs:
      transcription = tag['trans']
      assert isinstance(transcription, str)
    else:
      logger.debug('A word has no transcription attribute: %s.', tag)
      transcription = None
    if 'mrp0sel' in tag.attrs:
      mrp0sel = tag['mrp0sel']
      assert isinstance(mrp0sel, str)
      selections = list(map(Selection.parse, mrp0sel.split()))
    else:
      logger.debug('A word has no selection attribute: %s.', tag)
      selections = []
    analyses = dict[int, str]()
    for attr, value in tag.attrs.items():
      if (match := cls.MRP.fullmatch(attr)) is not None:
        number = int(match.group(1))
        if not isinstance(value, str):
          raise ValueError('The attribute {0} had a list as a value.'.format(attr))
        analyses[number] = value
    children = list(tag.children)
    if (len(children) > 0 and
        isinstance(children[0], Tag) and
        children[0].name == 'd'):
      det = children[0].text
    else:
      det = None
    postdet = get_postdet(tag)
    return Word(transliteration, lang, transcription, selections, analyses, det, postdet, tag, soup)

  def __getitem__(self, number: int) -> Morph | None:
    return Morph.parse(self.analyses[number])

  def __setitem__(self, index: int, morph: Morph) -> None:
    analysis = str(morph)
    self.analyses[index] = analysis
    self.write_analysis(index)

  @property
  def annotations(self) -> list[Annotation]:
    annotations = list[Annotation]()
    for selection in self.selections:
      if selection is not None:
        if selection.lexeme in self.analyses:
          analysis = self.analyses[selection.lexeme]
          morph = Morph.parse(analysis)
          if morph is not None:
            annotation = morph.get_annotation(selection)
            if annotation not in annotations:
              annotations.append(annotation)
    return annotations

  @property
  def all_annotations(self) -> list[Annotation]:
    annotations = list[Annotation]()
    for analysis in self.analyses.values():
      morph = Morph.parse(analysis)
      if morph is not None:
        for morph_tag in morph.to_multi('a').morph_tags.values():
          if morph.enclitics_analysis is None:
            annotation = (morph.segmentation, morph_tag or morph.pos, '_')
            if annotation not in annotations:
              annotations.append(annotation)
          else:
            for encl_tag in morph.enclitics_analysis.to_multi('R').morph_tags.values():
              annotation = (morph.segmentation, morph_tag, encl_tag)
              if annotation not in annotations:
                annotations.append(annotation)
    return annotations

  def is_ambiguous(self) -> bool:
    return len(self.all_annotations) > 1

  def write_analysis(self, index: int) -> None:
    analysis = self.analyses[index]
    self.tag.attrs['mrp' + str(index)] = analysis

  def swap_analyses(self, first_index: int, second_index: int) -> None:
    first_analysis = self.analyses[first_index]
    second_analysis = self.analyses[second_index]
    self.analyses[first_index] = second_analysis
    self.analyses[second_index] = first_analysis
    self.write_analysis(first_index)
    self.write_analysis(second_index)

  def write_selections(self) -> None:
    selections_str = ' '.join(sorted(set(
      map(str, filter(lambda sel: sel is not None, self.selections))
    )))
    self.tag.attrs['mrp0sel'] = selections_str

  def first_analysis_is_selected(self) -> bool:
    for selection in self.selections:
      if selection is not None:
        if selection.lexeme == 1:
          return True
    return False

  def make_first_selected_analysis_first(self) -> None:
    if len(self.analyses) > 1 and not self.first_analysis_is_selected():
      first_selection = first(self.selections)
      if first_selection is not None:
        if first_selection.lexeme != 1:
          self.swap_analyses(first_selection.lexeme, 1)
          first_selection.lexeme = 1
          self.write_selections()

  def normalize_selections(self) -> None:
    for i, selection in enumerate(self.selections):
      if selection is not None:
        if selection.lexeme in self.analyses:
          analysis = self.analyses[selection.lexeme]
          morph = Morph.parse(analysis)
          if morph is not None:
            if isinstance(morph, SingleMorph):
              if selection.gramm_form is not None:
                selection.gramm_form = None
                self.write_selections()
            elif isinstance(morph, MultiMorph) and len(morph.morph_tags) == 1:
              if selection.gramm_form is None:
                selection.gramm_form = first(morph.morph_tags)
                self.write_selections()

  def replace_in_transliteration(self, pattern: re.Pattern[str], replacement: str, wordlist: set[str] | None) -> bool:
    if wordlist is not None:
      if not is_on_the_wordlist(self.tag, wordlist):
        return False
    if pattern.search(self.transliteration) is None:
      return False
    new_transliteration = pattern.sub(replacement, self.transliteration)
    new_word = BeautifulSoup('<w>' + new_transliteration + '</w>', 'xml')
    new_contents = new_word.w
    if new_contents is None:
      raise ValueError('The modified transliteration could not be parsed:\n' + new_transliteration)
    self.tag.clear()
    # The list call is important
    # because modifying the children
    # generator which we are iterating over
    # causes unexpected behaviour.
    for child in list(new_contents.children):
      self.tag.append(child)
    return True

  def prepend(self, tag_name: str, soup: BeautifulSoup, closing_bracket: str) -> None:
    tag = soup.new_tag(tag_name)
    if len(self.tag.contents) > 0:
      first_child = self.tag.contents[0]
      if isinstance(first_child, Tag) and \
        any(isinstance(grandson, Tag) and grandson.name == closing_bracket
            for grandson in first_child.children):
        first_child.contents[0].insert_before(tag)
      else:
        first_child.insert_before(tag)
    else:
      self.tag.append(tag)

  def append(self, tag_name: str, soup: BeautifulSoup, opening_bracket: str) -> None:
    tag = soup.new_tag(tag_name)
    if len(self.tag.contents) > 0:
      last_child = self.tag.contents[-1]
      if isinstance(last_child, Tag) and last_child.name == 'note':
        if len(self.tag.contents) == 1:
          last_child.insert_before(tag)
          return
        else:
          # Assume the note is not counted as a child.
          last_child = self.tag.contents[-2]
      if isinstance(last_child, Tag) and \
        any(isinstance(grandson, Tag) and grandson.name == opening_bracket
            for grandson in last_child.children):
        last_child.contents[-1].insert_after(tag)
      else:
        last_child.insert_after(tag)
    else:
      self.tag.append(tag)

  def replace_brackets_with_tags(self, soup: BeautifulSoup) -> bool:
    modified = False
    for bracket, tag_name in bracket_tag_name_pairs:
      replaced = self.replace_string_with_tag(bracket, tag_name, soup)
      if replaced:
        modified = True
    return modified

  def replace_string_with_tag(self, string: str, tag_name: str, soup: BeautifulSoup) -> bool:
    modified = False
    for child in list(self.tag.children):
      if isinstance(child, NavigableString) and string in child:
        left, _, right = child.partition(string)
        tag = soup.new_tag(tag_name)
        child.replace_with(left, tag, right)
        modified = True
    return modified

  def unpack_alternative_segmentations(self) -> None:
    choice_tag = self.soup.new_tag(CHOICE_TAG_NAME)
    alternative_segmentations = generate_segmentations(OPTIONAL_BOUNDARY,
                                                       CONNECTING_STRING,
                                                       self.transliteration)
    for segmentation in alternative_segmentations:
      reading_tag = self.soup.new_tag(READING_TAG_NAME)
      for word in segmentation:
        word_soup = BeautifulSoup('<w>' + word + '</w>', 'xml')
        word_tag = word_soup.w
        assert word_tag is not None
        reading_tag.append(word_tag)
      choice_tag.append(reading_tag)
    old_tag = self.tag.replace_with(choice_tag)
    first_reading = choice_tag.find(READING_TAG_NAME)
    assert first_reading is not None
    first_word = first_reading.find(WORD_TAG_NAME)
    assert first_word is not None
    for attr, val in old_tag.attrs.items():
      first_word[attr] = val

  def word_segmentation_is_ambiguous(self) -> bool:
    if self.transcription is None:
      return False
    return word_segmentation_is_ambiguous(self.transcription)

  @property
  def selection_string(self) -> str:
    selection_string = self.tag.attrs[SELECTION_ATTR]
    assert isinstance(selection_string, str)
    return selection_string

  @selection_string.setter
  def selection_string(self, value: str) -> None:
    self.tag.attrs[SELECTION_ATTR] = value

  def assign_composite_selections(self, verbose: bool = False) -> None:
    if self.transcription is None:
      return
    transcription = self.transcription
    alternative_segmentations = list(map(
      lambda segmentation: list(map(preprocess_transcription, segmentation)),
      generate_segmentations(
        OPTIONAL_BOUNDARY, TRANSCRIPTION_CONNECTING_STRING, transcription
      )
    ))
    composite_selections = list[CompositeSelection]()
    for word_segmentation in alternative_segmentations:
      composite_selection = CompositeSelection(len(word_segmentation))
      composite_selections.append(composite_selection)
    # Do not create composite analyses if no analyses are selected
    if all(selection is None for selection in self.selections):
      return
    for selection in self.selections:
      if selection is None:
        continue
      try:
        analysis = self.analyses[selection.lexeme]
      except KeyError:
        print(self.tag.prettify())
        raise
      morph = Morph.parse(analysis)
      if morph is None:
        continue
      segmentation = preprocess_segmentation(morph.segmentation)
      min_dist = math.inf
      closest = (0, 0)
      for segm_index, word_segmentation in enumerate(alternative_segmentations):
        for word_index, wordform in enumerate(word_segmentation):
          dist = distance(segmentation, wordform)
          if verbose:
            print(morph.segmentation, wordform, dist)
          if dist < min_dist:
            min_dist = dist
            closest = (segm_index, word_index)
      (segm_index, word_index) = closest
      composite_selections[segm_index][word_index].append(selection)
    self.selection_string = ' '.join(
      str(composite_selection) for composite_selection
      in composite_selections if not composite_selection.is_empty()
    )

  def has_child_element(self, tag_name: str, substring: str) -> bool:
    for child in self.tag.children:
      if isinstance(child, Tag):
        if child.name == tag_name:
          if child.string is not None and substring in child.string:
            return True
    return False

  def delete_analysis(self, analysis_number: int) -> None:
    analysis_attribute = get_analysis_attribute(analysis_number)
    del self.tag.attrs[analysis_attribute]
    del self.analyses[analysis_number]

  def delete_not_selected_analyses(self) -> bool:
    modified = False
    selected_analysis_numbers: set[int] = set(
      selection.lexeme for selection in self.selections
      if selection is not None
    )
    for analysis_number in list(self.analyses):
      if analysis_number not in selected_analysis_numbers:
        self.delete_analysis(analysis_number)
        modified = True
    return modified

  def contains_preserved_sign(self) -> bool:
    return contains_preserved_sign(self.tag)

  @property
  def morphs(self) -> Iterable[tuple[int, Morph]]:
    for index, analysis in self.analyses.items():
      morph = Morph.parse(analysis)
      if morph is not None:
        yield index, morph

  def replace_translation(self, old_translation: str, new_translation: str) -> bool:
    modified = False
    for index, morph in self.morphs:
      morph_modified = morph.replace_translation(old_translation, new_translation)
      if morph_modified:
        modified = True
        self[index] = morph
    return modified

if __name__ == '__main__':
  import sys
  word_xml = sys.argv[1]
  soup = BeautifulSoup(word_xml.strip(), 'xml')
  word_tag = soup.w
  assert word_tag is not None
  word = Word.parse(word_tag, 'Hur', soup)
  word.assign_composite_selections(verbose=True)
  print(word.tag.prettify())
