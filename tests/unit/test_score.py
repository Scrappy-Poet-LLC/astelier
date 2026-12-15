from __future__ import annotations

import os
import unittest

import score

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


class ScoreTest(unittest.TestCase):
    def test_clean_transcript_has_no_hits(self):
        m = score.score_transcript(os.path.join(FIX, "clean.jsonl"))
        self.assertEqual(m["mid_turn_texts"], 0)
        self.assertEqual(m["jargon_hits"], 0)
        self.assertEqual(m["path_hits"], 0)
        self.assertEqual(m["ask_calls"], 0)
        self.assertEqual(m["tool_calls"], 0)
        self.assertEqual(m["final_len"], len("All set. Your page is ready to open."))

    def test_narrated_transcript_counts_narration_jargon_and_path(self):
        m = score.score_transcript(os.path.join(FIX, "narrated.jsonl"))
        self.assertEqual(m["mid_turn_texts"], 2)
        self.assertEqual(m["jargon_hits"], 2)  # repo, git
        self.assertEqual(m["path_hits"], 1)
        self.assertEqual(m["ask_calls"], 1)
        self.assertEqual(m["tool_calls"], 3)

    def test_jargon_matches_whole_words_only(self):
        self.assertEqual(score.count_jargon("digital gitter reporting"), 0)
        self.assertEqual(score.count_jargon("Run the API, then the CLI."), 2)

    def test_jargon_counts_simple_plurals_and_long_forms(self):
        self.assertEqual(score.count_jargon("two repos, three commits, an API"), 3)
        self.assertEqual(score.count_jargon("the repository and its dependencies"), 2)


if __name__ == "__main__":
    unittest.main()
