"""No microphone, SSH, tmux, speech model or third-party modules needed."""
import unittest
from unittest.mock import patch
from voice import server


class VoiceTests(unittest.TestCase):
    def test_drop_unsafe_inputs(self):
        with patch.object(server, "tmux") as call:
            for value in ("", "a\nb", "\x1b[20~", "/quit", "!ls", "a\tb",
                          "\u202ebidi", "a" * 801):
                self.assertEqual(server.draft(value)["state"], "unsafe")
            call.assert_not_called()

    def test_require_attached_grok(self):
        for target in ("cz-grok 0 %0 grok 0 0", "cz-grok 1 %0 bash 0 0",
                       "other 1 %0 grok 0 0", "cz-grok 1 %0 grok 1 0",
                       "cz-grok 1 %0 grok 0 1", "cz-grok 1 %0 grok 0 0\nanother"):
            with patch.object(server, "tmux", return_value=target) as call:
                self.assertEqual(server.draft("试一下")["state"], "no-grok")
                self.assertEqual(call.call_count, 1)

    def test_stage_and_paste_only(self):
        for changed in (False, True):
            info = "cz-grok 1 %0 grok 0 0"
            after = info.replace("%0", "%1") if changed else info
            text = "写一首歌"
            with patch.object(server, "tmux", side_effect=[info,"",after,"",""]) as call:
                state = server.draft(text)["state"]
                steps = [c.args[0] for c in call.call_args_list]
                self.assertEqual(state, "no-grok" if changed else "pasted")
                self.assertNotIn("send-keys",steps)
                self.assertEqual("paste-buffer" in steps,not changed)
                self.assertEqual(steps[-1],"delete-buffer")
                self.assertEqual(call.call_args_list[1].kwargs["data"], text.encode())
                self.assertTrue(all(text not in str(c.args) for c in call.call_args_list))

    def test_limit(self):
        for n in (100, 9797, 2*server.RATE*server.LIMIT+2):
            self.assertEqual(server.recognize(bytes(n))["state"], "short")


if __name__ == "__main__":
    unittest.main()
