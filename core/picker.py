"""
ALOS — Interactive Picker
Arrow-key selection list that runs inline in the terminal.

Usage:
    result = pick("Choose a model:", [
        ("llama3.2:1b", "llama3.2:1b", "Fast — 1.3GB"),
        ("llama3",      "llama3",      "Quality — 4.7GB"),
    ])
    # returns the chosen tuple, or None if Esc
"""

from typing import Optional
from prompt_toolkit import Application
from prompt_toolkit.layout import Layout
from prompt_toolkit.layout.containers import HSplit, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.key_binding import KeyBindings


def _escape(text: str) -> str:
    """Escape characters that break prompt_toolkit's HTML parser."""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def pick(
    title: str,
    items: list[tuple],
    *,
    allow_delete: bool = False,
) -> Optional[tuple]:
    """
    Inline arrow-key picker.

    Args:
        title        : header shown above the list
        items        : list of (value, label, meta)
        allow_delete : if True, pressing D marks item for deletion

    Returns:
        Chosen tuple, ("__delete__", label, meta) on D, or None on Esc.
    """
    if not items:
        return None

    # Normalise items to always have 3 elements
    items = [(t[0], t[1], t[2] if len(t) > 2 else "") for t in items]

    state = {"idx": 0, "result": None}

    kb = KeyBindings()

    @kb.add("up")
    def _up(event):
        state["idx"] = (state["idx"] - 1) % len(items)

    @kb.add("down")
    def _down(event):
        state["idx"] = (state["idx"] + 1) % len(items)

    @kb.add("enter")
    def _select(event):
        state["result"] = items[state["idx"]]
        event.app.exit()

    @kb.add("escape")
    @kb.add("c-c")
    @kb.add("q")
    def _cancel(event):
        state["result"] = None
        event.app.exit()

    if allow_delete:
        @kb.add("d")
        @kb.add("D")
        def _delete(event):
            orig = items[state["idx"]]
            state["result"] = ("__delete__", orig[1], orig[2])
            event.app.exit()

    def _get_text():
        """
        Returns a list of (style, text) tuples — the safest format for
        prompt_toolkit's FormattedTextControl (no HTML parsing involved).
        """
        out = []

        # Title line
        out.append(("bold ansicyan", f"  {title}\n"))

        for i, (value, label, meta) in enumerate(items):
            if i == state["idx"]:
                # Highlighted row
                out.append(("bold ansicyan", f"  > {label:<38}"))
                if meta:
                    out.append(("ansicyan", f"  {meta}"))
                out.append(("", "\n"))
            else:
                out.append(("", f"    {label:<38}"))
                if meta:
                    out.append(("ansibrightblack", f"  {meta}"))
                out.append(("", "\n"))

        # Footer hint
        hint = "  up/down  navigate     Enter  select     Esc  cancel"
        if allow_delete:
            hint += "     D  delete"
        out.append(("ansibrightblack", hint + "\n"))
        return out

    layout = Layout(
        HSplit([
            Window(
                content=FormattedTextControl(text=_get_text, focusable=False),
                dont_extend_height=True,
            )
        ])
    )

    app = Application(
        layout=layout,
        key_bindings=kb,
        full_screen=False,
        mouse_support=False,
        refresh_interval=0.05,
    )

    # Print a blank line before picker so it doesn't overlap prompt
    print()
    app.run()
    print()   # blank line after picker closes

    return state["result"]
