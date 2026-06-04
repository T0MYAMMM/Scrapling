"""Small, reusable presentational components."""

from __future__ import annotations

from typing import Callable

import reflex as rx


def stat_card(label: str, value, sub=None) -> rx.Component:
    """A labelled metric card."""
    body = [
        rx.text(label, size="1", color_scheme="gray", weight="medium"),
        rx.heading(value, size="6"),
    ]
    if sub is not None:
        body.append(rx.text(sub, size="1", color_scheme="gray"))
    return rx.card(rx.vstack(*body, spacing="1"), size="2")


def metric_bar(label: str, percent, sub=None) -> rx.Component:
    """A progress bar for CPU / memory usage."""
    return rx.card(
        rx.vstack(
            rx.hstack(
                rx.text(label, size="1", weight="medium", color_scheme="gray"),
                rx.spacer(),
                rx.text(rx.cond(percent, percent.to_string() + "%", "0%"), size="1"),
                width="100%",
            ),
            rx.progress(value=percent.to(int), max=100, width="100%"),
            rx.cond(sub, rx.text(sub, size="1", color_scheme="gray"), rx.fragment()),
            spacing="2",
            width="100%",
        ),
        size="2",
    )


def status_badge(text, color: str = "gray") -> rx.Component:
    """A coloured pill for status codes / anti-bot / worker state."""
    return rx.badge(text, color_scheme=color, variant="soft", radius="full")


def code_block(content, language: str = "markup") -> rx.Component:
    """A scrollable, syntax-highlighted code panel with empty-state handling."""
    return rx.box(
        rx.cond(
            content,
            rx.code_block(
                content,
                language=language,
                wrap_long_lines=True,
                show_line_numbers=False,
                width="100%",
            ),
            rx.text("Nothing to show yet.", color_scheme="gray", padding="4"),
        ),
        max_height="55vh",
        overflow="auto",
        width="100%",
    )


def error_panel(kind, message, detail) -> rx.Component:
    """Renders a typed backend error cleanly (PRD N4)."""
    return rx.callout.root(
        rx.callout.icon(rx.icon("triangle-alert")),
        rx.vstack(
            rx.hstack(
                rx.callout.text(message, weight="bold"),
                status_badge(kind, "red"),
                align="center",
                spacing="2",
            ),
            rx.cond(detail, rx.callout.text(detail, size="1"), rx.fragment()),
            spacing="1",
            align="start",
        ),
        color_scheme="red",
        variant="surface",
        width="100%",
    )


def kv_editor(
    rows,
    on_add: Callable,
    on_remove: Callable,
    on_key: Callable,
    on_value: Callable,
    *,
    key_placeholder: str = "key",
    value_placeholder: str = "value",
    add_label: str = "Add row",
) -> rx.Component:
    """Generic add/remove key-value editor bound to a list[dict] state var."""

    def row(item, index):
        return rx.hstack(
            rx.input(
                value=item["key"],
                placeholder=key_placeholder,
                on_change=lambda v: on_key(index, v),
                width="40%",
            ),
            rx.input(
                value=item["value"],
                placeholder=value_placeholder,
                on_change=lambda v: on_value(index, v),
                width="100%",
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
        )

    return rx.vstack(
        rx.foreach(rows, row),
        rx.button(
            rx.icon("plus", size=16),
            add_label,
            on_click=on_add,
            variant="soft",
            size="1",
            type="button",
        ),
        spacing="2",
        width="100%",
    )


def section(title: str, *children, **props) -> rx.Component:
    """A titled section card."""
    return rx.card(
        rx.vstack(
            rx.heading(title, size="3"),
            rx.divider(),
            *children,
            spacing="3",
            width="100%",
        ),
        width="100%",
        **props,
    )


def labeled(label: str, control: rx.Component) -> rx.Component:
    """A label stacked above a control."""
    return rx.vstack(
        rx.text(label, size="1", weight="medium", color_scheme="gray"),
        control,
        spacing="1",
        align="start",
        width="100%",
    )


def toggle(label: str, checked, on_change: Callable) -> rx.Component:
    """A switch with an inline label."""
    return rx.hstack(
        rx.switch(checked=checked, on_change=on_change),
        rx.text(label, size="2"),
        spacing="2",
        align="center",
    )
