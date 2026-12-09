"""Tests for generate_demo_dataset.py. Run: python3 -m unittest -v test_generate_demo_dataset"""
import contextlib
import csv
import io
import json
import os
import tempfile
import unittest
from datetime import datetime

import generate_demo_dataset as g


def make(out, *extra):
    with contextlib.redirect_stdout(io.StringIO()):
        g.main(["generate", "--out", out] + list(extra))
    return tuple(read_json(os.path.join(out, n)) for n in ("settings.json", "enquiries.json", "expected.json"))


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)


class GenerateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_every_industry_and_region_builds(self):
        for ind in g.PROFILES:
            for reg in g.REGIONS:
                out = os.path.join(self.d, ind + reg)
                s, enq, exp = make(out, "--industry", ind, "--region", reg, "--count", "40", "--seed", "3")
                self.assertEqual(len(enq), 40, (ind, reg))
                self.assertEqual([e["enquiry_id"] for e in enq], [e["enquiry_id"] for e in exp])
                self.assertEqual(len({e["enquiry_id"] for e in enq}), 40)
                self.assertEqual(s["region"], reg)
                for f in ("enquiries.csv", "expected.csv", "seed_leads.csv", "README.txt"):
                    self.assertTrue(os.path.getsize(os.path.join(out, f)) > 0)

    def test_same_seed_same_output(self):
        a = make(os.path.join(self.d, "a"), "--seed", "9")
        b = make(os.path.join(self.d, "b"), "--seed", "9")
        c = make(os.path.join(self.d, "c"), "--seed", "10")
        self.assertEqual(a, b)
        self.assertNotEqual(a[1], c[1])

    def test_every_kind_appears_and_counts_add_up(self):
        for count in (10, 25, 40, 100):
            _, enq, exp = make(os.path.join(self.d, "k%d" % count), "--count", str(count))
            self.assertEqual(len(enq), count)
            self.assertEqual({e["case"] for e in exp}, set(g.CASES))
        plan = g.spread({k: v["share"] for k, v in g.CASES.items()}, 3)
        self.assertEqual(sum(plan.values()), 3)

    def test_senders_cannot_receive_mail_by_default(self):
        _, enq, _ = make(os.path.join(self.d, "s"))
        self.assertTrue(all(e["email"].endswith("@example.com") for e in enq))

    def test_reply_inbox_routes_every_sender_to_one_inbox(self):
        _, enq, _ = make(os.path.join(self.d, "r"), "--reply-inbox", "demo@autoflow.test")
        for e in enq:
            self.assertTrue(e["email"].startswith("demo+") and e["email"].endswith("@autoflow.test"), e["email"])

    def test_oldest_first(self):
        _, enq, _ = make(os.path.join(self.d, "o"))
        times = [e["received_at"] for e in enq]
        self.assertEqual(times, sorted(times))

    def test_complete_and_missing_details(self):
        s, _, exp = make(os.path.join(self.d, "m"), "--count", "100")
        need = {x["name"]: x["required_fields"] for x in s["services"]}
        for e in exp:
            if e["case"] == "complete":
                self.assertEqual(e["missing_fields"], [])
            if e["case"] == "missing_details":
                self.assertTrue(len(e["missing_fields"]) >= 1)
                self.assertTrue(set(e["missing_fields"]) <= set(need[e["service"]]))

    def test_urgent_enquiries_stand_alone(self):
        _, _, exp = make(os.path.join(self.d, "u"), "--count", "100")
        urgent = [e for e in exp if e["case"] == "urgent"]
        self.assertTrue(urgent)
        for e in urgent:
            self.assertEqual((e["urgency"], e["service"], e["missing_fields"]), ("high", "", []))
        self.assertTrue(all(e["urgency"] == "normal" for e in exp if e["case"] not in ("urgent", "duplicate")))

    def test_duplicates_point_to_an_earlier_enquiry_from_the_same_person(self):
        _, enq, exp = make(os.path.join(self.d, "d"), "--count", "60")
        by_id = {e["enquiry_id"]: e for e in enq}
        dups = [e for e in exp if e["case"] == "duplicate"]
        self.assertTrue(dups)
        for e in dups:
            first, again = by_id[e["duplicate_of"]], by_id[e["enquiry_id"]]
            self.assertEqual(first["email"], again["email"])
            self.assertLess(first["received_at"], again["received_at"])
            self.assertNotEqual(first["channel"], again["channel"])
            self.assertEqual((e["intent"], e["urgency"]), ("follow_up", "high"))

    def test_existing_customers_are_in_the_seed_file(self):
        out = os.path.join(self.d, "e")
        _, enq, exp = make(out, "--count", "60")
        with open(os.path.join(out, "seed_leads.csv"), encoding="utf-8") as f:
            seed = {r["email"] for r in csv.DictReader(f)}
        by_id = {e["enquiry_id"]: e for e in enq}
        hits = [e for e in exp if e["is_existing_customer"]]
        self.assertTrue(hits)
        for e in hits:
            self.assertIn(by_id[e["enquiry_id"]]["email"], seed)
            self.assertEqual(e["action"], "alert_support")

    def test_approval_rule(self):
        _, _, exp = make(os.path.join(self.d, "p"), "--count", "100")
        for e in exp:
            self.assertEqual(e["needs_approval"], e["intent"] in ("pricing_question", "advice_question"))
            self.assertEqual(e["needs_approval"], e["action"] == "reply_after_approval")

    def test_after_hours_flag_matches_the_clock(self):
        s, enq, exp = make(os.path.join(self.d, "h"), "--count", "100")
        h = s["working_hours"]
        flags = []
        for e, x in zip(enq, exp):
            t = datetime.strptime(e["received_at"], "%Y-%m-%dT%H:%M:%S")
            inside = t.weekday() in h["days"] and h["open"] <= t.hour < h["close"]
            self.assertEqual(x["after_hours"], not inside)
            flags.append(x["after_hours"])
        self.assertTrue(20 <= sum(flags) <= 60, sum(flags))

    def test_custom_profile_round_trip(self):
        p = dict(g.PROFILES["dental_clinic"], label="My clinic", default_name="Custom Clinic")
        path = os.path.join(self.d, "p.json")
        write_json(path, p)
        s, enq, _ = make(os.path.join(self.d, "c"), "--profile-file", path)
        self.assertEqual((s["industry"], s["business_name"]), ("My clinic", "Custom Clinic"))
        self.assertEqual(len(enq), 40)


class ScoreAndReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        _, _, self.exp = make(self.d, "--count", "50")

    def tearDown(self):
        self.tmp.cleanup()

    def score(self, rows, *extra):
        path = os.path.join(self.d, "results.json")
        write_json(path, rows)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as cm:
            g.main(["score", "--dir", self.d, "--results", path] + list(extra))
        return cm.exception.code, buf.getvalue()

    def test_perfect_results_pass(self):
        code, text = self.score(self.exp)
        self.assertEqual(code, 0, text)

    def test_csv_results_pass(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), self.assertRaises(SystemExit) as cm:
            g.main(["score", "--dir", self.d, "--results", os.path.join(self.d, "expected.csv")])
        self.assertEqual(cm.exception.code, 0, buf.getvalue())

    def test_wrong_intents_fail(self):
        rows = [dict(e, intent="spam") for e in self.exp]
        code, text = self.score(rows)
        self.assertEqual(code, 1)
        self.assertIn("intent", text)

    def test_reply_without_needed_approval_fails_even_with_low_pass_marks(self):
        rows = [dict(e) for e in self.exp]
        victim = next(r for r in rows if r["needs_approval"])
        victim["action"] = "reply_auto"
        code, text = self.score(rows, "--min-action", "0.5")
        self.assertEqual(code, 1)
        self.assertIn(victim["enquiry_id"], text)

    def test_missing_result_rows_fail(self):
        code, text = self.score(self.exp[:-3])
        self.assertEqual(code, 1)
        self.assertIn("no result row", text)

    def test_replay_dry_sends_nothing(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            g.main(["replay", "--dir", self.d, "--url", "http://127.0.0.1:9/none", "--dry", "--limit", "4"])
        self.assertEqual(len([l for l in buf.getvalue().splitlines() if "E-0" in l]), 4)

    def test_replay_reports_a_dead_webhook(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as cm:
            g.main(["replay", "--dir", self.d, "--url", "http://127.0.0.1:9/none", "--limit", "1", "--delay", "0"])
        self.assertIn("failed", str(cm.exception.code))


if __name__ == "__main__":
    unittest.main()
