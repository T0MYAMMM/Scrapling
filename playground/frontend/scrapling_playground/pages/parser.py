"""Parser Playground page: paste HTML, build rules, view extraction results."""

from __future__ import annotations

import reflex as rx

from scrapling_playground.components import widgets as w
from scrapling_playground.components.layout import page_shell
from scrapling_playground.components.rules import rule_editor
from scrapling_playground.state.parser import ParserState


def _rule_result(r: dict) -> rx.Component:
    return rx.box(
        rx.hstack(
            rx.text(r["name"], weight="bold", font_family="monospace"),
            w.status_badge(r["kind"], "iris"),
            rx.spacer(),
            rx.text(r["match_count"].to_string() + " matches", size="1", color_scheme="gray"),
            rx.text(r["elapsed_ms"].to_string() + "ms", size="1", color_scheme="gray"),
            width="100%",
            align="center",
        ),
        rx.cond(
            r["error"],
            w.status_badge(r["error"], "red"),
            rx.code_block(r["values"].to_string(), language="json", wrap_long_lines=True, width="100%"),
        ),
        padding="2",
        border=f"1px solid {rx.color('gray', 5)}",
        border_radius="medium",
        width="100%",
        margin_bottom="2",
    )


def parser_page() -> rx.Component:
    return page_shell(
        "Parser Playground",
        rx.grid(
            w.section(
                "Source HTML",
                rx.hstack(
                    w.labeled(
                        "Base URL",
                        rx.input(
                            value=ParserState.base_url,
                            on_change=lambda v: ParserState.set_field("base_url", v),
                            font_family="monospace",
                        ),
                    ),
                    rx.button("Load sample", on_click=ParserState.load_sample, variant="soft", size="1"),
                    width="100%",
                    align="end",
                    spacing="3",
                ),
                rx.text_area(
                    value=ParserState.html,
                    on_change=lambda v: ParserState.set_field("html", v),
                    placeholder="<html>…</html>",
                    rows="18",
                    width="100%",
                    font_family="monospace",
                ),
            ),
            w.section(
                "Extraction rules",
                rule_editor(
                    ParserState.rule_rows,
                    ParserState.add_rule,
                    ParserState.remove_rule,
                    ParserState.set_rule_field,
                    ParserState.toggle_rule_first,
                ),
                rx.button(
                    rx.icon("play", size=16),
                    "Parse",
                    on_click=ParserState.submit,
                    loading=ParserState.is_loading,
                    size="3",
                    width="100%",
                ),
                rx.divider(),
                rx.cond(
                    ParserState.error_message != "",
                    w.error_panel(ParserState.error_kind, ParserState.error_message, ParserState.error_detail),
                    rx.cond(
                        ParserState.has_result,
                        rx.vstack(
                            rx.text(
                                "Parsed in " + ParserState.elapsed_ms.to_string() + "ms",
                                size="1",
                                color_scheme="gray",
                            ),
                            rx.foreach(ParserState.results, _rule_result),
                            width="100%",
                            spacing="2",
                        ),
                        rx.text("Results will appear here.", color_scheme="gray"),
                    ),
                ),
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
            align="start",
        ),
    )
