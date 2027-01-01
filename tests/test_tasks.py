import unittest

from tasks import filter_records, process_data, summarize_numbers


class TaskTests(unittest.TestCase):
    def test_process_data_normalizes_whitespace(self):
        self.assertEqual(process_data.apply(args=("  hello\n  celery ",)).get(), "HELLO CELERY")

    def test_summarize_numbers(self):
        result = summarize_numbers.apply(args=([1, 2, 8],)).get()
        self.assertEqual(result, {"count": 3, "mean": 11 / 3, "median": 2, "min": 1, "max": 8})

    def test_summarize_empty_list(self):
        result = summarize_numbers.apply(args=([],)).get()
        self.assertEqual(result["count"], 0)
        self.assertIsNone(result["mean"])

    def test_filter_records(self):
        records = [{"team": "A"}, {"team": "B"}, {"team": "A"}]
        result = filter_records.apply(args=(records, "team", "A")).get()
        self.assertEqual(result, [records[0], records[2]])


if __name__ == "__main__":
    unittest.main()