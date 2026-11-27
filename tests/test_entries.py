"""Work time entries: recorded at the end of a cycle, named in a form, written as .ics."""
import json

from support import ModeTestCase, PomoTestCase


class MergeSegmentsTest(ModeTestCase):
    GAP = 5 * 60  # short break of the default profile

    def seg(self, work: int, start: float, end: float) -> dict:
        return {"work": work, "start": start * 60, "end": end * 60}

    def merge(self, segments: list[dict], gap: float = GAP) -> list[dict]:
        return self.pomo.entries.merge_segments(segments, gap)

    def test_pauses_up_to_a_short_break_merge_the_pieces_of_a_work(self):
        merged = self.merge([self.seg(1, 0, 10), self.seg(1, 14, 20), self.seg(1, 25, 30)])  # 4 and 5 min
        self.assertEqual(merged, [self.seg(1, 0, 30)])

    def test_short_breaks_are_included(self):
        # works separated by a short break (a little over 5 min, as measured) or a skipped one
        segments = [self.seg(1, 0, 25), self.seg(2, 30 + 0.1 / 60, 55), self.seg(3, 55, 80)]
        self.assertEqual(self.merge(segments), [self.seg(1, 0, 80)])

    def test_longer_gaps_keep_the_pieces_apart(self):
        segments = [self.seg(1, 0, 25), self.seg(2, 31, 56), self.seg(3, 71, 96)]  # 6 min, long break
        self.assertEqual(self.merge(segments), segments)

    def test_the_gap_follows_the_short_break_of_the_profile(self):
        segments = [self.seg(1, 0, 30), self.seg(2, 40, 70)]  # 10 min break (classicII)
        self.assertEqual(self.merge(segments, 10 * 60), [self.seg(1, 0, 70)])
        self.assertEqual(self.merge(segments), segments)

    def test_input_is_not_modified_and_merging_is_idempotent(self):
        segments = [self.seg(1, 0, 10), self.seg(1, 12, 20)]
        copy = [dict(s) for s in segments]
        merged = self.merge(segments)
        self.assertEqual(segments, copy)
        self.assertEqual(self.merge(merged), merged)  # recovery merges again

    def test_short_pieces_count_together_towards_the_minimum(self):
        keep = self.pomo.entries.keep_entries
        self.assertEqual(keep([self.seg(1, 0, 3), self.seg(1, 4, 7)], self.GAP), [self.seg(1, 0, 7)])
        self.assertEqual(keep([self.seg(1, 0, 3), self.seg(1, 9, 12)], self.GAP), [])  # 6 min apart


class CycleEntriesTest(PomoTestCase):
    async def test_cycle_end_records_named_entries(self):
        async with self.run_app(cycles=2):
            await self.press("space")
            await self.advance(10 * 60)
            await self.press("space")          # a pause longer than the short break splits the work
            await self.advance(6 * 60)
            await self.press("space")
            await self.advance(13 * 60)
            await self.press("n")               # 1st work: 10 + 13 min, ended early by n
            await self.press("n")               # break skipped: the 2nd work joins the 13 min piece
            await self.advance(2 * 60)
            await self.press(*["minus"] * 5)    # 2nd work: 2 min; the 5th - ends it and the cycle
            self.assertEqual(self.screen_name(), "EntryForm")
            preview = str(self.app.screen.query_one("#preview").render())
            self.assertIn("…_work_1.1", preview)
            self.assertIn("(10 min)", preview)
            self.assertIn("(15 min)", preview)
            self.assertNotIn("work_2", preview)

            await self.press("ctrl+s")          # the title is required
            self.assertEqual(self.screen_name(), "EntryForm")
            await self.press(*"API", "enter", *"Refacto", "ctrl+s")
            self.assertEqual(self.screen_name(), "Screen")

            entries = self.recorded_entries()
            self.assertEqual([e["title"] for e in entries], ["API_work_1.1", "API_work_1.2"])
            self.assertEqual([round((e["end"] - e["start"]) / 60) for e in entries], [10, 15])
            self.assertEqual({e["description"] for e in entries}, {"Refacto"})
            ics_files = list(self.ics_dir.glob("*.ics"))
            self.assertEqual(len(ics_files), 1)
            self.assertIn("SUMMARY:API_work_1.2", ics_files[0].read_text())

    async def test_short_pauses_are_merged_into_one_entry(self):
        async with self.run_app(cycles=1):
            await self.press("space")
            await self.advance(3 * 60)
            await self.press("space")          # 4 min pause: under 5 min, kept in the entry
            await self.advance(4 * 60)
            await self.press("space")
            await self.advance(3 * 60)
            await self.press("n")               # 3 + 3 min of work: each piece alone would be dropped
            self.assertEqual(self.screen_name(), "EntryForm")
            await self.press(*"Merged", "ctrl+s")
            entries = self.recorded_entries()
            self.assertEqual([e["title"] for e in entries], ["Merged"])
            self.assertEqual(round((entries[0]["end"] - entries[0]["start"]) / 60), 10)

    async def test_key_ending_the_cycle_is_not_typed_into_the_title(self):
        async with self.run_app(cycles=1):
            await self.press("space")
            await self.advance(10 * 60)
            await self.press("n")
            self.assertEqual(self.screen_name(), "EntryForm")
            self.assertEqual(self.app.screen.query_one("#title").value, "")

    async def test_single_entry_uses_the_title(self):
        async with self.run_app(cycles=1):
            await self.press("space")
            await self.advance(25 * 60)
            self.assertEqual(self.screen_name(), "EntryForm")
            await self.press(*"Solo", "ctrl+s")
            self.assertEqual([e["title"] for e in self.recorded_entries()], ["Solo"])

    async def test_short_work_is_not_recorded(self):
        async with self.run_app(cycles=1):
            await self.press("space")
            await self.advance(4 * 60)
            await self.press("n")
            self.assertEqual(self.screen_name(), "Screen")
            self.assertIn("No work to record", self.notifications()[-1])

    async def test_discard(self):
        async with self.run_app(cycles=1):
            await self.press("space")
            await self.advance(25 * 60)
            await self.pilot.click("#discard")
            await self.pilot.pause(0.3)
            self.assertEqual(self.recorded_entries(), [])
            self.assertEqual(self.notifications()[-1], "Work discarded")


class UnfinishedCycleTest(PomoTestCase):
    async def test_reset_asks_then_resets(self):
        async with self.run_app():
            await self.press("space")
            await self.advance(12 * 60)
            await self.press("r")
            self.assertEqual(self.screen_name(), "EntryForm")
            self.assertEqual(str(self.app.screen.query_one("#form-title").render()),
                             "Unfinished cycle: record your work")
            await self.press(*"Half", "ctrl+s")
            self.assertEqual([e["title"] for e in self.recorded_entries()], ["Half"])
            self.assertEqual(self.clock_text(), "25:00")
            self.assertEqual(self.info_text(), "Profile: classic  ·  Pomodoros: 0  ·  cycle 1/4")

    async def test_quit_asks_then_quits(self):
        async with self.run_app():
            await self.press("space")
            await self.advance(7 * 60)
            await self.press("q")
            self.assertEqual(self.screen_name(), "EntryForm")
            self.assertTrue(self.app.is_running)
            await self.pilot.click("#discard")
            await self.pilot.pause(0.3)
            self.assertFalse(self.app.is_running)


class RecoveryTest(PomoTestCase):
    async def test_work_of_a_dead_instance_is_offered(self):
        now = self.clock.time()
        self.pomo.DATA_DIR.mkdir(parents=True, exist_ok=True)
        (self.pomo.DATA_DIR / "current-999999.json").write_text(json.dumps({
            "profile": "deep", "ics_dir": str(self.ics_dir), "pending": [],
            "cycle": [{"work": 1, "start": now - 3600, "end": now - 3500}],   # 100 s: dropped
            "segment": {"work": 2, "start": now - 2000}, "last_seen": now - 800}))
        async with self.run_app():
            self.assertEqual(self.screen_name(), "EntryForm")
            self.assertEqual(str(self.app.screen.query_one("#form-title").render()),
                             "Unrecorded work from a previous session")
            await self.press(*"Late", "ctrl+s")
            entries = self.recorded_entries()
            self.assertEqual([(e["title"], e["profile"]) for e in entries], [("Late", "deep")])
            self.assertEqual(round((entries[0]["end"] - entries[0]["start"]) / 60), 20)
            self.assertFalse((self.pomo.DATA_DIR / "current-999999.json").exists())
