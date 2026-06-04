"""Benchmark page: compare fetcher latency over N runs."""

from __future__ import annotations

import reflex as rx

from scrapling_playground.components import widgets as w
from scrapling_playground.components.layout import page_shell
from scrapling_playground.state.benchmark import BenchmarkState


def _row(r: dict) -> rx.Component:
    return rx.table.row(
        rx.table.cell(rx.text(r["fetcher"], weight="medium")),
        rx.table.cell(r["ok"]),
        rx.table.cell(r["success_rate"]),
        rx.table.cell(r["mean"]),
        rx.table.cell(r["median"]),
        rx.table.cell(r["p95"]),
        rx.table.cell(r["min"]),
        rx.table.cell(r["max"]),
        rx.table.cell(r["size"]),
        rx.table.cell(
            rx.cond(r["error"], w.status_badge(r["error"], "red"), rx.text("—", color_scheme="gray"))
        ),
    )


def benchmark_page() -> rx.Component:
    return page_shell(
        "Benchmark",
        w.section(
            "Configuration",
            w.labeled(
                "URL",
                rx.input(
                    value=BenchmarkState.url,
                    on_change=lambda v: BenchmarkState.set_field("url", v),
                    font_family="monospace",
                    width="100%",
                ),
            ),
            rx.grid(
                w.labeled(
                    "Runs per fetcher",
                    rx.input(value=BenchmarkState.runs, on_change=lambda v: BenchmarkState.set_field("runs", v), type="number"),
                ),
                w.labeled(
                    "Timeout (ms)",
                    rx.input(value=BenchmarkState.timeout_ms, on_change=lambda v: BenchmarkState.set_field("timeout_ms", v), type="number"),
                ),
                w.labeled(
                    "Proxy (optional)",
                    rx.input(value=BenchmarkState.proxy, on_change=lambda v: BenchmarkState.set_field("proxy", v), placeholder="http://…"),
                ),
                columns="3",
                spacing="3",
                width="100%",
            ),
            w.labeled(
                "Fetchers",
                rx.hstack(
                    rx.checkbox("basic", checked=BenchmarkState.use_basic, on_change=lambda v: BenchmarkState.set_field("use_basic", v)),
                    rx.checkbox("async", checked=BenchmarkState.use_async, on_change=lambda v: BenchmarkState.set_field("use_async", v)),
                    rx.checkbox("dynamic", checked=BenchmarkState.use_dynamic, on_change=lambda v: BenchmarkState.set_field("use_dynamic", v)),
                    rx.checkbox("stealthy", checked=BenchmarkState.use_stealthy, on_change=lambda v: BenchmarkState.set_field("use_stealthy", v)),
                    spacing="4",
                ),
            ),
            rx.button(
                rx.icon("gauge", size=16),
                "Run benchmark",
                on_click=BenchmarkState.submit,
                loading=BenchmarkState.is_loading,
                size="3",
            ),
        ),
        rx.cond(
            BenchmarkState.error_message != "",
            w.error_panel(BenchmarkState.error_kind, BenchmarkState.error_message, ""),
            rx.fragment(),
        ),
        rx.cond(
            BenchmarkState.has_result,
            w.section(
                "Results",
                rx.text(
                    "Total wall-clock: " + BenchmarkState.total_elapsed_ms.to_string() + "ms",
                    size="1",
                    color_scheme="gray",
                ),
                rx.table.root(
                    rx.table.header(
                        rx.table.row(
                            rx.table.column_header_cell("Fetcher"),
                            rx.table.column_header_cell("OK"),
                            rx.table.column_header_cell("Rate"),
                            rx.table.column_header_cell("Mean"),
                            rx.table.column_header_cell("Median"),
                            rx.table.column_header_cell("p95"),
                            rx.table.column_header_cell("Min"),
                            rx.table.column_header_cell("Max"),
                            rx.table.column_header_cell("Avg size"),
                            rx.table.column_header_cell("Error"),
                        )
                    ),
                    rx.table.body(rx.foreach(BenchmarkState.rows, _row)),
                    width="100%",
                ),
            ),
            rx.fragment(),
        ),
    )
