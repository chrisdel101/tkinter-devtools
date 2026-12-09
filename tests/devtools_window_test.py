import tkinter as tk
import unittest
from unittest import mock

from tkinter_devtools.DevtoolsWindow import DevtoolsWindow, DEVTOOLS_OPTIONS_DEFAULTS

_DEFAULTS = DEVTOOLS_OPTIONS_DEFAULTS


class DevtoolsWindowTests(unittest.TestCase):
    def test_build_window_geometry_uses_option_defaults(self):
        self.assertEqual(
            DevtoolsWindow._build_window_geometry(**_DEFAULTS),
            f"{_DEFAULTS['width']}x{_DEFAULTS['height']}"
            f"+{_DEFAULTS['x_coord']}+{_DEFAULTS['y_coord']}",
        )

    def test_build_window_geometry_uses_all_kwargs(self):
        self.assertEqual(
            DevtoolsWindow._build_window_geometry(width=400, height=300, x_coord=100, y_coord=80),
            "400x300+100+80",
        )

    def test_options_fill_missing_kwargs_with_defaults(self):
        # no_render_devtools returns before the window is built, so only the merged options are made
        window = DevtoolsWindow(None, no_render_devtools=True, width=400, y_coord=50)
        self.assertEqual(
            DevtoolsWindow._build_window_geometry(**window._devtools_options),
            f"400x{_DEFAULTS['height']}+{_DEFAULTS['x_coord']}+50",
        )


class DevtoolsWindowToggleTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        # nothing is drawn or focused - tk only puts a window on screen when idle tasks run
        for target, name in ((tk.Misc, "update_idletasks"), (tk.Misc, "focus_force"),
                             (DevtoolsWindow, "deiconify"), (DevtoolsWindow, "withdraw")):
            patcher = mock.patch.object(target, name)
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

    def tearDown(self):
        self.root.destroy()

    # builds devtools on the test root without drawing it, so no window opens during tests
    def _build_window(self, **kwargs):
        return DevtoolsWindow(self.root, skip_runtime_checks=True, **kwargs)

    def assert_shown(self, window):
        self.assertFalse(window._devtools_options["hide_devtools"])
        self.assertEqual(len(window.winfo_children()), 2)

    def assert_hidden(self, window):
        self.assertTrue(window._devtools_options["hide_devtools"])
        self.assertEqual(window.winfo_children(), [])

    def test_starts_shown_when_not_hide_devtools(self):
        window = self._build_window(hide_devtools=False)
        self.assert_shown(window)
        self.withdraw.assert_not_called()

    def test_starts_hidden_with_no_panes_when_hide_devtools(self):
        window = self._build_window(hide_devtools=True)
        self.assert_hidden(window)
        self.withdraw.assert_called_once()

    def test_toggle_hides_then_shows(self):
        window = self._build_window(hide_devtools=False)
        window.toggle_window()
        self.assert_hidden(window)
        self.withdraw.assert_called_once()
        window.toggle_window()
        self.assert_shown(window)
        self.deiconify.assert_called_once()

    def test_toggle_shows_then_hides_when_started_hidden(self):
        window = self._build_window(hide_devtools=True)
        window.toggle_window()
        self.assert_shown(window)
        self.deiconify.assert_called_once()
        window.toggle_window()
        self.assert_hidden(window)
        self.assertEqual(self.withdraw.call_count, 2)


if __name__ == "__main__":
    unittest.main()
