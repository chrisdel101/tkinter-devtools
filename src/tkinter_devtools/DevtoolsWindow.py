from __future__ import annotations
import logging
from .logging_utils import logger
import tkinter as tk
from typing import TypedDict, Unpack
from .components.observable import Observable, Action
from .components.store import Store
from .constants import DEVTOOLS_TOGGLE_SHORTCUT, DEVTOOLS_TOP_LEVEL_NAME, IS_DEVTOOLS_SENTINEL, ActionType, ListBoxEntryInputAction
from .decorators.decorators import class_fn_try_except_catcher
from .components.widgets.windows.LeftWindowFrame import LeftWindowFrame
from .components.widgets.windows.RightWindowFrame import RightWindowFrame
from .logging_utils import LoggingUtils
from .style import Style
from .tcl_runtime_utils import TclRunTimeUtility


class DevtoolsWindowKwargs(TypedDict, total=False):
    show_unmapped_widgets: bool 
    devtools_title: str
    skip_runtime_checks: bool
    width: int
    height: int
    x_coord: int
    y_coord: int
    logging_level: int
    no_render_devtools: bool
    hide_devtools: bool

# every option's default in one place, filled in for whatever the caller leaves out
DEVTOOLS_OPTIONS_DEFAULTS: DevtoolsWindowKwargs = {
    "show_unmapped_widgets": True,
    "devtools_title": "Tkinter-devtools",
    "skip_runtime_checks": False,
    "width": 700,
    "height": 500,
    "x_coord": 700,
    "y_coord": 0,
    "logging_level": logging.ERROR,
    "no_render_devtools": False,
    "hide_devtools": False
}

class DevtoolsWindow(tk.Toplevel):
    def __init__(self,
            master: tk.Misc, # app
            **kwargs: Unpack[DevtoolsWindowKwargs]
        ):
        # caller values override the defaults
        self._devtools_options: DevtoolsWindowKwargs = {**DEVTOOLS_OPTIONS_DEFAULTS, **kwargs}
        ## remove devtools access
        if self._devtools_options.get("no_render_devtools"): 
            return
        super().__init__(master, name=DEVTOOLS_TOP_LEVEL_NAME)
        # hide first so update_idletasks below never shows it
        self._devtools_options["hide_devtools"] and self.withdraw()

        self.devtools_marker = IS_DEVTOOLS_SENTINEL
        # run to update page render for before tree maps
        master.update_idletasks()
        
        # run runtime checks of tcl bridge
        not self._devtools_options["skip_runtime_checks"] and TclRunTimeUtility.runtime_checks(master)
        # add styles for window size
        window_geometry = self._build_window_geometry(**self._devtools_options)
        # set logging level
        LoggingUtils.set_logging_level(self._devtools_options["logging_level"])
        self.title(self._devtools_options["devtools_title"])
        self.master = master
        # apply app styles
        self.style = Style(master=master)
        # hidden start leaves the panes unbuilt - the shortcut builds them on open
        not self._devtools_options["hide_devtools"] and self._map_window_panes()
        # Deactivate tracks when focus is lost - focus out USELESS in tk
        self.bind("<Deactivate>", self._on_focus_out)
        self.bind("<FocusIn>", self._on_focus_in)
        self.wm_geometry(window_geometry)
        # bind show/hide shortcut
        master.winfo_toplevel().bind(DEVTOOLS_TOGGLE_SHORTCUT, self.toggle_window, add=True)
        self.bind(DEVTOOLS_TOGGLE_SHORTCUT, self.toggle_window)
        self.protocol("WM_DELETE_WINDOW", self._on_close_button)

    # builds a new store, tree and listbox so every open starts clean from the app as it is now
    @class_fn_try_except_catcher
    def _map_window_panes(self):
        self._observable = Observable()
        # load the store
        self._store = Store(
            observable=self._observable,
            **self._devtools_options)

        self.left_window = LeftWindowFrame(
            master=self.master,
            parent=self,
            observable=self._observable,
            store=self._store)

        self.right_window = RightWindowFrame(
            parent=self,
            observable=self._observable,
            store=self._store)
        # pack left window
        self.left_window.pack(side="left", fill="both", expand=True, padx=0, pady=0, ipady=0, ipadx=0)
        # pack right window
        self.right_window.pack(side="left", fill="both", expand=True, padx=0, pady=0, ipady=0, ipadx=0)

    # opens or closes devtools without restarting the app - close destroys the panes so their app handlers come off, open rebuilds them fresh
    @class_fn_try_except_catcher
    def toggle_window(self, _=None):
        if self._devtools_options["hide_devtools"]:
            self._map_window_panes()
            self.deiconify()
        else:
            # destroying the tree runs its cleanup - the border and devtools handlers come off the app
            self.left_window.destroy()
            self.right_window.destroy()
            self.withdraw()
            # hiding leaves no active window, so the next F12 goes nowhere - make the app window active
            self.master.winfo_toplevel().focus_force()
        self._devtools_options["hide_devtools"] = not self._devtools_options["hide_devtools"]

    # red X hides instead of destroying, so F12 can open devtools again
    def _on_close_button(self):
        self.toggle_window()

    # builds the wm_geometry string from the merged options so the window opens at the set size and position
    @staticmethod
    def _build_window_geometry(**kwargs: Unpack[DevtoolsWindowKwargs]) -> str:
        return f"{kwargs['width']}x{kwargs['height']}+{kwargs['x_coord']}+{kwargs['y_coord']}"

    @class_fn_try_except_catcher
    def _on_focus_out(self, _):
        if self._store.devtools_window_in_focus:
            self._store.devtools_window_in_focus = False
            if len(self._store.existing_combobox_wrappers) > 0:
                self._observable.notify_observers(Action(type=ActionType.CANCEL_UPDATE_LISTBOX,
                    data=self._store.existing_combobox_wrappers))
                # remove all comboxes from state
                self._store.remove_existing_store_wrappers()
                if self._store.listbox_entry_input_action == ListBoxEntryInputAction.CREATE:
                    self._observable.notify_observers(Action(type=ActionType.HANDLE_SUBTRACT_INDEX, data=0))
                self._store.block_active_adding = False
        
    @class_fn_try_except_catcher
    def _on_focus_in(self, _):
        # if state if false
        if not self._store.devtools_window_in_focus:
            # if focus on window
            if self.focus_displayof():
                logger.trace("focus back")
                # set state to true
                self._store.devtools_window_in_focus = True