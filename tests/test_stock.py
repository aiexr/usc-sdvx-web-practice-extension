import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock, call

from fixture import create
from native import stock


class StockTests(unittest.TestCase):
    def setUp(self):
        staging = tempfile.TemporaryDirectory()
        self.addCleanup(staging.cleanup)
        self.root = Path(staging.name).resolve()
        self.chart = create(self.root / "songs" / "case")

    def test_fixture_mid_measure_tempo_and_offset(self):
        raw = self.chart.read_bytes()
        self.assertEqual(stock.boundaries(raw, 3, 4), (2600, 4600))
        self.assertEqual(stock.boundaries(raw.replace(b"\r", b""), 1, 1), (100, 1600))
        self.assertEqual(stock.boundaries(raw, 11, 11), (10600, 11600))

    def test_integer_tick_resolution_and_meter_change(self):
        note = b"1000|00|--\n"
        raw = b"t=120-240\no=50\n--\nbeat=3/4\n" + note * 7 + b"--\nt=240\nbeat=5/8\n" + note * 5 + b"--\n"
        # 720 // 7 ticks per row, followed by five eighth notes at 240 BPM.
        self.assertEqual(stock.boundaries(raw, 2, 2), (1538, 2163))

    def test_bad_timing_and_range(self):
        for raw in (b"t=0\n--\n1000|00|--\n--\n", b"t=100\n--\n--\n",
                    b"t=120\n--\nbeat=3/0\n1000|00|--\n--\n", b"no chart"):
            with self.assertRaises(stock.PracticeError):
                stock.boundaries(raw, 1, 1)

    def test_game_directory_contains_only_selected_difficulty(self):
        runtime = self.root / "game"
        for name in ("fonts", "audio", "profiles"):
            (runtime / name).mkdir(parents=True)
        for name in stock.HOOKS:
            path = runtime / "skins/Default/scripts" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("-- skin")
        (runtime / "Main.cfg").write_text("CurrentProfileName = \"Test\"\nSongFolder = original\nKey_BT0 = 12\n")
        (runtime / "profiles/Test.cfg").write_text("ButtonInputDevice = Controller\nKey_BT0 = 19\n")
        self.chart.with_name("other.ksh").write_text("other")
        session = self.root / "session"
        (runtime / "PracticeStart.dll").touch()
        with patch.object(stock, "__file__", str(runtime / "stock.py")):
            staged, keyboard = stock.prepare(runtime, session, self.chart)
        self.assertFalse(keyboard)
        self.assertNotIn(b"\r", (session / "Main.cfg").read_bytes())
        self.assertEqual(list(session.rglob("*.ksh")), [staged])
        self.assertTrue((staged.parent / "silence.wav").exists())
        self.assertIn("Key_BT0 = 19", (session / "Main.cfg").read_text())
        self.assertNotIn("SongFolder", (session / "Main.cfg").read_text())
        self.assertEqual((runtime / "skins/Default/scripts/gameplay.lua").read_text(), "-- skin")

    def test_reject_mismatched_index(self):
        with sqlite3.connect(self.root / "maps.db") as db:
            db.execute("CREATE TABLE Charts(path TEXT)")
            db.execute("INSERT INTO Charts VALUES ('other.ksh')")
        db.close()
        with self.assertRaises(stock.PracticeError):
            stock.save_range(self.root, self.chart, 2600, 4600)

    @patch.object(stock, "save_range")
    @patch.object(stock, "send_key")
    @patch.object(stock, "wait_event")
    def test_wrong_range_never_starts(self, event, key, save):
        event.side_effect = ["song", "menu 0 0 true 1 Set"]
        game = Mock()
        with self.assertRaises(stock.PracticeError):
            stock.navigate(game, self.root, self.chart, 2600, 4600, True)
        self.assertEqual(key.call_args_list, [call(game, "refresh"), call(game, "practice")])

    @patch.object(stock, "save_range")
    @patch.object(stock, "send_key")
    @patch.object(stock, "wait_event")
    @patch.object(stock, "focus_game")
    def test_gamepad_keeps_start_binding(self, focus, event, key, save):
        event.side_effect = ["song", "menu 2600 4600 true 1 Set", "menu 2600 4600 true 8 Exit",
                             "menu 2600 4600 true 7 Start practice", "playing"]
        (self.root / "practice.button").write_text("7")
        game = Mock()
        result = stock.navigate(game, self.root, self.chart, 2600, 4600, False)
        focus.assert_not_called()
        self.assertEqual(result, {"ok": True})
        self.assertEqual((self.root / "practice.start").read_text(), "7")
        self.assertNotIn(call(game, "start"), key.call_args_list)

    @patch.object(stock, "save_range")
    @patch.object(stock, "send_key")
    @patch.object(stock, "wait_event")
    @patch.object(stock, "focus_game")
    def test_focus_before_start(self, focus, event, key, save):
        for keyboard, granted in [(True, False), (False, True)]:
            with self.subTest(keyboard=keyboard):
                event.side_effect = ["song", "menu 2600 4600 true 1 Set", "menu 2600 4600 true 8 Exit",
                                     "menu 2600 4600 true 7 Start practice", "playing"]
                game = Mock()
                if not keyboard:
                    (self.root / "practice.button").write_text("7")
                focus.return_value = granted
                result = stock.navigate(game, self.root, self.chart, 2600, 4600, keyboard, focus=True)
                focus.assert_called_once_with(game)
                self.assertEqual(result["focused"], granted)
                self.assertTrue(result["ok"])
                self.assertEqual(call(game, "start") in key.call_args_list, keyboard)
                focus.reset_mock()

    @patch.object(stock, "game_window")
    @patch.object(stock.time, "sleep")
    def test_focus_uses_only_the_game_window_and_respects_denial(self, sleep, window):
        user = Mock()
        window.return_value = user, 123
        user.IsIconic.return_value = True
        user.GetForegroundWindow.return_value = 456
        self.assertFalse(stock.focus_game(Mock()))
        user.ShowWindowAsync.assert_called_once_with(123, 9)
        user.SetForegroundWindow.assert_called_once_with(123)
        user.IsIconic.return_value = False
        user.GetForegroundWindow.return_value = 123
        self.assertTrue(stock.focus_game(Mock()))
        user.SetForegroundWindow.assert_called_once_with(123)
