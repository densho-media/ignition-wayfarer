"""The crew's rounds in the habitat rings: nobody walks or works inside the fit-out, blocks the through-passage or runs into somebody else."""
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src/wayfarer')]
import crew_routines
from spec import load


class CrewRounds(unittest.TestCase):
    def test_nothing_stands_in_the_way_of_a_round(self):
        self.assertEqual(crew_routines.in_the_way(load(ROOT)[0]), [])

    def test_hands_are_done_before_the_person_walks_on(self):
        for person in crew_routines.document(load(ROOT)[0])['crew']:
            for duty in person['duties']:
                for act in duty['acts']:
                    self.assertTrue(0.0 <= act['from_s'] < act['to_s'] < duty['lasts_s'], (person['id'], duty['id']))


if __name__ == '__main__':
    unittest.main()
