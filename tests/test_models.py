import unittest
from datetime import date, time

from races.exceptions import ValidationError
from races.models import (
    Horse, Jockey, Owner, Race, Result, format_run_time, parse_run_time,
)


def make_horse(**kw) -> Horse:
    data = dict(name="Буран", sex="жеребец", age=4, owner_id=1)
    data.update(kw)
    return Horse(**data)


def make_jockey(**kw) -> Jockey:
    data = dict(name="Ильдар Хасанов", age=31, rating=91.0)
    data.update(kw)
    return Jockey(**data)


def make_race(**kw) -> Race:
    data = dict(race_date=date(2026, 9, 20), start_time=time(14, 0),
                hippodrome="Центральный Московский ипподром", title="Кубок осени")
    data.update(kw)
    return Race(**data)


class HorseValidationTest(unittest.TestCase):
    def test_valid_horse(self):
        make_horse().validate()

    def test_empty_name(self):
        with self.assertRaises(ValidationError):
            make_horse(name=" ").validate()

    def test_unknown_sex(self):
        with self.assertRaises(ValidationError):
            make_horse(sex="конь").validate()

    def test_age_bounds(self):
        for age in (1, 31):
            with self.subTest(age=age), self.assertRaises(ValidationError):
                make_horse(age=age).validate()


class JockeyValidationTest(unittest.TestCase):
    def test_valid_jockey(self):
        make_jockey().validate()

    def test_too_young(self):
        with self.assertRaises(ValidationError):
            make_jockey(age=15).validate()

    def test_rating_out_of_range(self):
        for rating in (-1, 101):
            with self.subTest(rating=rating), self.assertRaises(ValidationError):
                make_jockey(rating=rating).validate()


class OtherModelsTest(unittest.TestCase):
    def test_owner_bad_phone(self):
        with self.assertRaises(ValidationError):
            Owner("Иванов", phone="звоните").validate()

    def test_race_without_hippodrome(self):
        with self.assertRaises(ValidationError):
            make_race(hippodrome="").validate()

    def test_race_label(self):
        self.assertEqual(make_race().label(), "«Кубок осени» 20.09.2026 14:00, Центральный Московский ипподром")

    def test_result_place_and_time(self):
        with self.assertRaises(ValidationError):
            Result(1, 1, place=0, run_time=100).validate()
        with self.assertRaises(ValidationError):
            Result(1, 1, place=1, run_time=0).validate()


class RunTimeTest(unittest.TestCase):
    def test_parse_minutes(self):
        self.assertEqual(parse_run_time("1:58.40"), 118.4)

    def test_parse_seconds_only_and_comma(self):
        self.assertEqual(parse_run_time("59,5"), 59.5)

    def test_parse_rejects_garbage(self):
        for text in ("быстро", "1:75.0", ""):
            with self.subTest(text=text), self.assertRaises(ValidationError):
                parse_run_time(text)

    def test_format(self):
        self.assertEqual(format_run_time(118.4), "1:58.40")
        self.assertEqual(format_run_time(parse_run_time("2:00.65")), "2:00.65")


if __name__ == "__main__":
    unittest.main()
