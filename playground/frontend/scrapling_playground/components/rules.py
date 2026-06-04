"""Shared extraction-rule editor used by the Builder and Parser pages."""

from __future__ import annotations

from typing import Callable

import reflex as rx

RULE_KINDS = ["css", "xpath", "text", "regex", "find_all"]


def rule_editor(
    rows,
    on_add: Callable,
    on_remove: Callable,
    on_field: Callable,
    on_first: Callable,
) -> rx.Component:
    """Add/remove editor for extraction rules bound to a list[dict] state var."""

    def row(item, index):
        return rx.hstack(
            rx.input(
                value=item["name"],
                placeholder="name",
                on_change=lambda v: on_field(index, "name", v),
                width="18%",
            ),
            rx.select(
                RULE_KINDS,
                value=item["kind"],
                on_change=lambda v: on_field(index, "kind", v),
                width="120px",
            ),
            rx.input(
                value=item["query"],
                placeholder="selector / pattern",
                on_change=lambda v: on_field(index, "query", v),
                width="100%",
                font_family="monospace",
            ),
            rx.input(
                value=item["attribute"],
                placeholder="attr",
                on_change=lambda v: on_field(index, "attribute", v),
                width="14%",
            ),
            rx.tooltip(
                rx.checkbox(
                    "first",
                    checked=item["first_only"],
                    on_change=lambda v: on_first(index, v),
                ),
                content="Return only the first match",
            ),
            rx.icon_button(
                rx.icon("trash-2", size=16),
                on_click=lambda: on_remove(index),
                color_scheme="red",
                variant="soft",
                type="button",
            ),
            width="100%",
            spacing="2",
            align="center",
        )

    return rx.vstack(
        rx.foreach(rows, row),
        rx.button(
            rx.icon("plus", size=16),
            "Add rule",
            on_click=on_add,
            variant="soft",
            size="1",
            type="button",
        ),
        spacing="2",
        width="100%",
    )
