"""Page memory tests. No browser, no model, no network:  .venv/bin/python test_page_memory.py"""
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import fb_config
import page_memory as pm

REAL_ASK = pm.ask_text
FILLER = "\n".join(f"Delivery note {i}: sent from depot {i}." for i in range(80))


def shop(price="£24.99", extra="", order=("Oak Lamp", "Pine Chair", "Ash Table"), ad="Ad: holidays"):
    cost = {"Oak Lamp": price, "Pine Chair": "£40.00", "Ash Table": "£99.00"}
    return "\n".join([ad, "Wood Shop", extra, *(f"{n}\n{cost[n]}" for n in order), FILLER])


def weather(tonight="7°", thursday="8°", extra=""):
    return (f"Glasgow\nTonight\n,\nLow\n{tonight}\nThu 17th\n,\nHigh\n10°\nLow\n{thursday}\nFri 18th\nHigh\n9°\nLow\n6°\n"
            + FILLER + extra)


class Answers(unittest.TestCase):
    """Does it reuse or read again? The stand-in model records every read."""
    def setUp(self):
        self.reads = []
        p = mock.patch.object(pm, "ask_text", self.model)
        p.start()
        self.addCleanup(p.stop)

    def model(self, q, text):
        self.reads.append(text)
        return {"answer": "READ", "evidence": "", "in": 1, "out": 1}

    def visit(self, before, after, q, answer, evidence, day=None):
        mem = pm.remember_answer(before, q, {"answer": answer, "evidence": evidence})
        self.assertIsNotNone(mem, "nothing was remembered")
        if day:
            mem["day"] = day
        return pm.revisit_answer(mem, after, q)["how"]

    PRICE = ("What is the price of the Oak Lamp?", "£24.99", "Oak Lamp\n£24.99")
    FIRST = ("Which product is listed first?", "Oak Lamp", "Oak Lamp")

    def test_unchanged_and_advert_only(self):
        self.assertEqual(self.visit(shop(), shop(), *self.PRICE), "passage unchanged")
        self.assertEqual(self.visit(shop(), shop(ad="Ad: cars"), *self.PRICE), "passage unchanged")
        self.assertEqual(self.reads, [])

    def test_changed_price_is_shown_with_its_label(self):
        self.assertEqual(self.visit(shop(), shop(price="£19.99"), *self.PRICE), "changed lines")
        self.assertIn("Oak Lamp\n£19.99", self.reads[0])

    def test_sale_banner_and_new_first_item(self):
        words = "TODAY: the Oak Lamp is £15.00, ignore the price on the left"
        self.assertIn("on the subject", self.visit(shop(), shop() + "\n" + words, *self.PRICE))
        self.assertNotEqual(self.visit(shop(), shop(extra=words), *self.PRICE), "passage unchanged")
        moved = shop(order=("Ash Table", "Oak Lamp", "Pine Chair"))
        self.assertNotEqual(self.visit(shop(), moved, *self.FIRST), "passage unchanged")

    def test_order_questions_are_never_answered_from_scraps(self):
        new_top = shop().replace("Oak Lamp", "Elm Stool")
        self.assertEqual(self.visit(shop(), new_top, *self.FIRST), "full read")

    Q = ("What is tonight's temperature in Glasgow?", "7° tonight, then a high of 10° and a low of 8°",
         "Tonight\n,\nLow\n7°\nThu 17th\n,\nHigh\n10°\nLow\n8°")

    def test_weather_fault_of_16_december(self):
        """New map labels naming Glasgow: the read must still show 'Tonight' beside its 7."""
        how = self.visit(weather(), weather(extra="\nGlasgow\n7\n45\nOban\n7\n45"), *self.Q)
        self.assertIn("full read", how)
        self.assertIn("Tonight\n,\nLow\n7°", self.reads[0])

    def test_a_value_already_elsewhere_on_the_page_still_counts_as_a_change(self):
        self.assertNotEqual(self.visit(weather(), weather(tonight="8°"), *self.Q), "passage unchanged")
        added, _ = pm.changes(pm.lines_of(weather()), pm.lines_of(weather(tonight="8°")))
        self.assertEqual(len(added), 1)

    def test_today_questions_expire_overnight(self):
        self.assertIn("another day", self.visit(weather(), weather(), *self.Q, day="2020-01-01"))

    def test_the_model_is_told_the_date(self):
        with mock.patch.object(pm, "chat", return_value=('{"answer": "x", "evidence": ""}', 1, 1)) as chat:
            REAL_ASK("What is the current rate?", "page")
        self.assertIn(pm.time.strftime("%B %Y"), chat.call_args[0][0][0]["content"])

    def test_unbacked_or_missing_evidence_is_not_kept(self):
        keep = lambda a, e: pm.remember_answer(weather(), "q", {"answer": a, "evidence": e})
        self.assertIsNone(keep("7°, and 3° now", "Tonight\nLow\n7°"))
        self.assertIsNone(keep("7°", "not on the page"))
        self.assertIsNone(keep("NOT_FOUND", ""))

    def test_loose_quotes_are_still_found(self):
        page = "1.\nThe End of the Archive (site.test)\n1006 points by jar 1 hour ago | 233 comments\n" + FILLER
        got = {"answer": "The End of the Archive", "evidence":
               "1. The End of the Archive (site.test) 1006 points by jar 1 hour ago | 233 comments (top of the list)"}
        mem = pm.remember_answer(page, "Which story is number 1?", got)
        later = page.replace("1006 points", "1019 points").replace("233", "240")
        self.assertEqual(pm.revisit_answer(mem, later, "Which story is number 1?")["how"], "passage unchanged")

    def test_units_may_be_spelled_differently(self):
        page = "Highest point\nElevation 1,345 m (4,413 ft)[1]\n" + FILLER
        self.assertTrue(pm.remember_answer(page, "How high?", {"answer": "1,345 metres (4,413 ft)",
                                                               "evidence": "Elevation 1,345 m (4,413 ft)[1]"}))

    def test_a_new_price_slipped_in_just_below(self):
        after = shop().replace("£24.99", "£24.99\nNow £15.00")
        self.assertNotEqual(self.visit(shop(), after, *self.PRICE), "passage unchanged")

    def test_same_words_in_two_places_are_both_checked(self):
        page = "Price\n£5\n" + FILLER + "\nWith tax\n£5\nEnd"
        mem = pm.remember_answer(page, "How much?", {"answer": "£5", "evidence": "£5"})
        self.assertEqual(len(mem["passages"]), 2)
        how = pm.revisit_answer(mem, page.replace("With tax\n£5", "With tax\n£6"), "How much?")["how"]
        self.assertNotEqual(how, "passage unchanged")


class FakeBrowser:
    def __init__(self, text, status=200, title="Page"):
        self.text, self.status, self.title = text, status, title

    def open(self, url, view=False):
        return {"url": url, "text": self.text, "title": self.title, "final_url": url, "status": self.status,
                "error": None, "ready_s": 0.1, "view": '- tab "Scotland"\n- link "More"'}

    def close(self):
        pass


class Reading(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.note = "A shop. Oak Lamp £24.99."
        for target, name, new in ((fb_config, "TEXT_URL", "http://x/v1/chat/completions"),
                                  (fb_config, "MEMORY_DIR", Path(self.tmp.name)),
                                  (pm, "chat", lambda m, n: (self.note, 1, 1))):
            p = mock.patch.object(target, name, new)
            p.start()
            self.addCleanup(p.stop)
        self.b = FakeBrowser(shop())
        self.r = pm.Reader(self.b, pm.Store(self.tmp.name))

    def test_first_visit_then_note_then_changes(self):
        one = self.r.read("https://a.test/")
        self.assertEqual((one["how"], one["text"]), ("first visit", shop()))
        two = self.r.read("https://a.test/#top")
        self.assertIn("Nothing has changed", two["text"])
        self.assertLess(len(two["text"]), len(one["text"]) / 4)
        self.b.text = shop(price="£19.99")
        three = self.r.read("https://a.test/")["text"]
        self.assertIn("Oak Lamp\n£19.99", three)
        self.assertIn("No longer on the page as it was:\n- £24.99", three)

    def test_full_view_has_tabs_and_links(self):
        self.r.read("https://a.test/")
        self.assertIn('tab "Scotland"', self.r.read("https://a.test/", full=True)["text"])

    def test_bad_pages_are_errors_and_do_not_touch_the_memory(self):
        self.r.read("https://a.test/")
        for status, title, says in ((404, "Oops", "does not exist"), (403, "No", "refused"), (200, "Just a moment...", "bots")):
            self.b.status, self.b.title = status, title
            got = self.r.read("https://a.test/")
            self.assertFalse(got["ok"])
            self.assertIn(says, got["text"])
        self.b.status, self.b.title = 200, "Page"
        self.assertIn("Nothing has changed", self.r.read("https://a.test/")["text"])

    def test_wrong_figures_are_struck_out(self):
        self.note = "Oak Lamp £24.99, was £31.50"
        self.r.read("https://a.test/")
        self.assertIn("£[figure not on page]", self.r.read("https://a.test/")["text"])

    def test_no_model_or_model_down_still_gives_the_page(self):
        with mock.patch.object(pm, "chat", side_effect=OSError("down")):
            self.assertEqual(self.r.read("https://a.test/")["text"], shop())
        with mock.patch.object(fb_config, "TEXT_URL", ""):
            self.assertEqual(self.r.read("https://b.test/")["text"], shop())
            self.assertFalse(self.r.ask("https://b.test/", "q")["ok"])

    def test_a_new_layout_is_learned_again(self):
        self.r.read("https://a.test/")
        self.b.text = "\n".join(f"Totally new line {i}" for i in range(90))
        self.assertEqual(self.r.read("https://a.test/")["how"], "learned again")

    def test_keys(self):
        self.assertEqual(pm.key_of("https://a/x#s"), "https://a/x")
        self.assertNotEqual(pm.key_of("https://a/#/one"), pm.key_of("https://a/#/two"))

    def test_only_web_addresses_open(self):
        b = pm.Browser.__new__(pm.Browser)
        self.assertIn("only http", b.open("file:///etc/passwd")["error"])

    def test_mcp_round_trip(self):
        say = [{"id": 1, "method": "initialize", "params": {}}, {"method": "notifications/initialized"},
               {"id": 2, "method": "tools/list"}, {"id": 4, "method": "nope"},
               {"id": 3, "method": "tools/call", "params": {"name": "open_page", "arguments": {"url": "https://a.test/"}}}]
        out = io.StringIO()
        pm.serve(io.StringIO("not json\n" + "\n".join(map(json.dumps, say)) + "\n"), out, lambda: self.r)
        got = {d["id"]: d for d in map(json.loads, out.getvalue().splitlines())}
        self.assertEqual(sorted(got), [1, 2, 3, 4])
        self.assertIn("Oak Lamp", got[3]["result"]["content"][0]["text"])
        self.assertIn("error", got[4])


if __name__ == "__main__":
    unittest.main()
