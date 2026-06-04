"""Application shell: sidebar navigation + header + content slot."""

from __future__ import annotations

import reflex as rx

from scrapling_playground.state.dashboard import DashboardState

_NAV = [
    ("Dashboard", "/", "layout-dashboard"),
    ("Request Builder", "/builder", "send"),
    ("Parser Playground", "/parser", "code"),
    ("Benchmark", "/benchmark", "gauge"),
]


def _nav_link(label: str, href: str, icon: str) -> rx.Component:
    return rx.link(
        rx.hstack(
            rx.icon(icon, size=18),
            rx.text(label, size="2"),
            spacing="3",
            align="center",
            width="100%",
            padding="2",
            border_radius="medium",
            _hover={"background_color": rx.color("gray", 4)},
        ),
        href=href,
        width="100%",
        underline="none",
        color="inherit",
    )


def sidebar() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.icon("bug", size=24, color=rx.color("iris", 9)),
            rx.heading("Scrapling", size="4"),
            spacing="2",
            align="center",
        ),
        rx.text("Testing Playground", size="1", color_scheme="gray"),
        rx.divider(margin_y="3"),
        rx.vstack(*[_nav_link(*item) for item in _NAV], spacing="1", width="100%"),
        rx.spacer(),
        rx.divider(),
        rx.hstack(
            rx.box(
                width="8px",
                height="8px",
                border_radius="full",
                background_color=rx.cond(DashboardState.reachable, rx.color("green", 9), rx.color("red", 9)),
            ),
            rx.text(
                rx.cond(DashboardState.reachable, "worker online", "worker offline"),
                size="1",
                color_scheme="gray",
            ),
            spacing="2",
            align="center",
        ),
        rx.text("scrapling " + DashboardState.scrapling_version, size="1", color_scheme="gray"),
        spacing="2",
        padding="4",
        height="100vh",
        width="260px",
        border_right=f"1px solid {rx.color('gray', 5)}",
        position="sticky",
        top="0",
    )


def page_shell(title: str, *children: rx.Component) -> rx.Component:
    """Wrap page content in the sidebar + header layout."""
    return rx.hstack(
        sidebar(),
        rx.box(
            rx.vstack(
                rx.hstack(
                    rx.heading(title, size="6"),
                    rx.spacer(),
                    rx.color_mode.button(),
                    width="100%",
                    align="center",
                ),
                rx.divider(),
                *children,
                spacing="4",
                width="100%",
                padding="6",
            ),
            width="100%",
            min_height="100vh",
        ),
        spacing="0",
        align="start",
        width="100%",
    )
