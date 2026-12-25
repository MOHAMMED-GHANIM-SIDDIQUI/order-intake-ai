import unittest

from order_intake import check_order, read_order

TEXT = "PO-1\n12 mm clear 1200 x 2100 mm, qty 8"
GOOD = dict(glass="clear", thickness_mm=12, width_mm=1200, height_mm=2100, quantity=8, source="12 mm clear 1200 x 2100 mm, qty 8")


def problems(text=TEXT, **changes):
    draft = check_order(text, {"reference": "PO-1", "lines": [{**GOOD, **changes}]})
    return [p.text for p in draft.lines[0].problems]


class EveryValueNeedsWords(unittest.TestCase):
    def test_good_line_is_ready_and_points_at_its_words(self):
        draft = check_order(TEXT, {"reference": "PO-1", "lines": [GOOD]})
        self.assertTrue(draft.ready)
        spans = {k: TEXT[a:b] for k, (a, b) in draft.lines[0].spans.items()}
        self.assertEqual(spans, {"glass": "clear", "thickness_mm": "12", "width_mm": "1200", "height_mm": "2100", "quantity": "8"})

    def test_invented_line(self):
        self.assertEqual(problems(source="10 mm frosted 500 x 500 mm, qty 2"), ["These words are not in the document."])

    def test_changed_number(self):
        self.assertEqual(problems(quantity=80), ["The quantity 80 is not written here."])

    def test_part_of_a_longer_number_does_not_count(self):
        self.assertIn("The width 120 is not written here.", problems(width_mm=120))
        self.assertIn("The quantity 21 is not written here.", problems(quantity=21))

    def test_wrong_glass(self):
        self.assertEqual(problems(glass="frosted"), ["'frosted' is not written here."])

    def test_one_number_cannot_vouch_for_two_fields(self):
        text = "PO-1\n12 mm clear 1200 x 2100 mm"
        self.assertEqual(problems(text, source="12 mm clear 1200 x 2100 mm", quantity=12), ["The quantity 12 is not written here."])

    def test_equal_numbers_find_the_right_words(self):
        text = "PO-1\n12 pcs 12 mm clear 1200 x 2100 mm"
        draft = check_order(text, {"reference": "PO-1", "lines": [{**GOOD, "source": text[5:], "quantity": 12}]})
        self.assertTrue(draft.ready)
        self.assertEqual(draft.lines[0].spans["quantity"], (5, 7))
        self.assertEqual(draft.lines[0].spans["thickness_mm"], (12, 14))

    def test_invented_reference_is_dropped(self):
        draft = check_order(TEXT, {"reference": "PO-999", "lines": [GOOD]})
        self.assertIsNone(draft.reference)
        self.assertFalse(draft.ready)


class ValuesMustMakeSense(unittest.TestCase):
    def test_empty_stays_empty_and_hides_the_total(self):
        draft = check_order(TEXT, {"reference": "PO-1", "lines": [{**GOOD, "quantity": None}]})
        self.assertIsNone(draft.lines[0].quantity)
        self.assertIsNone(draft.total_area_sqm)
        self.assertEqual(draft.lines[0].problems[0].text, "The quantity could not be read.")

    def test_odd_thickness_and_size(self):
        text = "PO-1\n7 mm clear 60 x 600 mm, qty 1"
        found = [p.text for p in read_order(text).lines[0].problems]
        self.assertEqual(found, ["7 mm is not a standard thickness.", "60 mm is outside 100 to 6000 mm. Check the unit."])

    def test_area_must_agree(self):
        text = "PO-1\n12 mm clear 900 x 2100 mm, 6 nos, 13.34 sqm"
        self.assertEqual([p.text for p in read_order(text).lines[0].problems], ["The order says 13.34 sqm but the sizes give 11.34 sqm."])

    def test_repeated_line(self):
        draft = check_order(TEXT, {"reference": "PO-1", "lines": [GOOD, GOOD]})
        self.assertEqual([l.ready for l in draft.lines], [True, False])

    def test_no_lines(self):
        self.assertFalse(read_order("Please call me about some glass").ready)
