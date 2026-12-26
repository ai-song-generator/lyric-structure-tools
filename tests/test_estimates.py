"""Regression cases for the default offline syllable estimate."""

import unittest

from benchmarks.syllables import reference, score
from lyric_check import estimate_line_syllables, estimate_word_syllables


class Estimates(unittest.TestCase):
    def test_readings(self):
        groups = {
            1: "blue day eyes guard heart light moon rain sky smiled songs street walked world",
            2: "changes choir dances faces guitar music pages player rhythm roses singer someone voices wanted",
            3: "anyone beautiful harmony idea melody piano radio stereo violin",
        }
        for expected, examples in groups.items():
            for word in examples.split():
                with self.subTest(word=word):
                    self.assertEqual(estimate_word_syllables(word), expected)

    def test_phrase(self):
        self.assertEqual(estimate_line_syllables("Voices faces pages"), 6)
        self.assertEqual(estimate_line_syllables("Only a rhythm"), 5)
        self.assertEqual(estimate_word_syllables(""), 0)

    def test_independent_reference_rules(self):
        lines = "beat B IY1 T\nbeat(2) B IY0 T # note\nX EH1 K S\nx(2) EH1 K AH0 S\na-b AH0"
        self.assertEqual(reference(lines), {"beat": 1})
        self.assertEqual(score([0, 0, 1, -1])["agreement_percent"], 50)
