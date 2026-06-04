"""Dashboard page: worker status, host metrics, and the fetcher catalog."""

from __future__ import annotations

import reflex as rx

from scrapling_playground.components import widgets as w
from scrapling_playground.components.layout import page_shell
from scrapling_playground.state.builder import BuilderState
from scrapling_playground.state.dashboard import DashboardState


def _fetcher_row(f: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(f["label"], weight="medium")),
        rx.table.cell(f["engine"]),
        rx.table.cell(rx.text(f["description"], size="1", color_scheme="gray")),
        rx.table.cell(
            rx.cond(
                f["available"],
                w.status_badge("ready", "green"),
                w.status_badge("unavailable", "amber"),
            )
        ),
    )


def _recent_row(t: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(w.status_badge(t["status"].to_string(), "gray")),
        rx.table.cell(t["method"]),
        rx.table.cell(rx.text(t["url"], size="1")),
        rx.table.cell(t["fetcher"]),
        rx.table.cell(t["elapsed"]),
        rx.table.cell(t["size"]),
    )


def dashboard_page() -> rx.Component:
    return page_shell(
        "Dashboard",
        rx.cond(
            ~DashboardState.reachable,
            w.error_panel("connection_error", "Backend unreachable.", DashboardState.error),
            rx.fragment(),
        ),
        rx.grid(
            w.stat_card(
                "Worker",
                rx.cond(DashboardState.worker_online, "Online", "Offline"),
                "scrapling " + DashboardState.scrapling_version,
            ),
            w.metric_bar("CPU", DashboardState.cpu_percent, DashboardState.cpu_cores.to_string() + " cores"),
            w.metric_bar("Memory", DashboardState.memory_percent, DashboardState.memory_summary),
            columns="3",
            spacing="4",
            width="100%",
        ),
        rx.cond(
            DashboardState.notes,
            rx.callout.root(
                rx.callout.icon(rx.icon("info")),
                rx.vstack(
                    rx.foreach(DashboardState.notes, lambda n: rx.callout.text(n, size="1")),
                    spacing="1",
                ),
                color_scheme="amber",
                variant="surface",
                width="100%",
            ),
            rx.fragment(),
        ),
        w.section(
            "Available fetchers",
            rx.table.root(
                rx.table.header(
                    rx.table.row(
                        rx.table.column_header_cell("Fetcher"),
                        rx.table.column_header_cell("Engine"),
                        rx.table.column_header_cell("Description"),
                        rx.table.column_header_cell("Status"),
                    )
                ),
                rx.table.body(rx.foreach(DashboardState.fetchers, _fetcher_row)),
                width="100%",
            ),
        ),
        w.section(
            "Recent tasks",
            rx.cond(
                BuilderState.recent_tasks,
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("Status"),
                            rx.table.column_header_cell("Method"),
                            rx.table.column_header_cell("URL"),
                            rx.table.column_header_cell("Fetcher"),
                            rx.table.column_header_cell("Time"),
                            rx.table.column_header_cell("Size"),
                        )
                    ),
                    rx.table.body(rx.foreach(BuilderState.recent_tasks, _recent_row)),
                    width="100%",
                ),
                rx.text("No requests yet — try the Request Builder.", color_scheme="gray"),
            ),
        ),
        rx.button(
            rx.icon("refresh-cw", size=16),
            "Refresh",
            on_click=DashboardState.load,
            variant="soft",
            loading=DashboardState.loading,
        ),
    )
