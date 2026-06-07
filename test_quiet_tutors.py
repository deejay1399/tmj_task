import unittest
from contextlib import redirect_stdout
from datetime import date
from io import StringIO

from quiet_tutors import alias_match, build_report, last_seen_per_tutor, parse_date


class QuietTutorTests(unittest.TestCase):
    def test_parse_date_accepts_supported_formats(self):
        self.assertEqual(parse_date("2026-05-29"), date(2026, 5, 29))
        self.assertEqual(parse_date("29/05/2026"), date(2026, 5, 29))
        self.assertEqual(parse_date("05/29/2026"), date(2026, 5, 29))

    def test_alias_match_handles_initials_and_short_names(self):
        roster = ["maria santos", "benjamin cruz", "patricia dizon"]

        self.assertEqual(alias_match("M. Santos", roster), "maria santos")
        self.assertEqual(alias_match("Ben Cruz", roster), "benjamin cruz")
        self.assertEqual(alias_match("P. Dizon", roster), "patricia dizon")

    def test_last_seen_uses_alias_and_fuzzy_matches(self):
        tutors = {
            "maria santos": {"name": "Maria Santos"},
            "jose villanueva": {"name": "Jose Villanueva"},
        }
        sessions = [
            {"tutor_name": "M. Santos", "_date": date(2026, 5, 20)},
            {"tutor_name": "Jose Vilanueva", "_date": date(2026, 5, 22)},
        ]

        with redirect_stdout(StringIO()):
            last_seen, unmatched = last_seen_per_tutor(sessions, tutors)

        self.assertEqual(last_seen["maria santos"], date(2026, 5, 20))
        self.assertEqual(last_seen["jose villanueva"], date(2026, 5, 22))
        self.assertEqual(unmatched, [])

    def test_build_report_includes_only_quiet_tutors(self):
        tutors = {
            "active tutor": {
                "tutor_id": "T001",
                "name": "Active Tutor",
                "subject": "Math",
                "phone": "09170000000",
                "email": "active@example.com",
            },
            "quiet tutor": {
                "tutor_id": "T002",
                "name": "Quiet Tutor",
                "subject": "Science",
                "phone": "09171111111",
                "email": "quiet@example.com",
            },
        }
        last_seen = {
            "active tutor": date(2026, 5, 20),
            "quiet tutor": date(2026, 4, 20),
        }

        report = build_report(tutors, last_seen, date(2026, 5, 29), 21)

        self.assertEqual(len(report), 1)
        self.assertEqual(report[0]["name"], "Quiet Tutor")
        self.assertEqual(report[0]["days_inactive"], 39)


if __name__ == "__main__":
    unittest.main()
