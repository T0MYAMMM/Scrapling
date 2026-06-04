"""Request Builder page: compose a request, send it, inspect the result."""

from __future__ import annotations

import reflex as rx

from scrapling_playground.components import widgets as w
from scrapling_playground.components.layout import page_shell
from scrapling_playground.components.rules import rule_editor
from scrapling_playground.state.builder import (
    BODY_TYPES,
    FETCHER_OPTIONS,
    METHOD_OPTIONS,
    WAIT_STATES,
    BuilderState,
)


# --------------------------------------------------------------------------- #
# Request panel
# --------------------------------------------------------------------------- #
def _request_tabs() -> rx.Component:
    return rx.tabs.root(
        rx.tabs.list(
            rx.tabs.trigger("Headers", value="headers"),
            rx.tabs.trigger("Params", value="params"),
            rx.tabs.trigger("Cookies", value="cookies"),
            rx.tabs.trigger("Body", value="body"),
        ),
        rx.tabs.content(
            w.kv_editor(
                BuilderState.header_rows,
                BuilderState.add_header,
                BuilderState.remove_header,
                BuilderState.set_header_key,
                BuilderState.set_header_value,
                key_placeholder="Header",
                add_label="Add header",
            ),
            value="headers",
            padding_top="3",
        ),
        rx.tabs.content(
            w.kv_editor(
                BuilderState.param_rows,
                BuilderState.add_param,
                BuilderState.remove_param,
                BuilderState.set_param_key,
                BuilderState.set_param_value,
                key_placeholder="Param",
                add_label="Add query param",
            ),
            value="params",
            padding_top="3",
        ),
        rx.tabs.content(
            w.kv_editor(
                BuilderState.cookie_rows,
                BuilderState.add_cookie,
                BuilderState.remove_cookie,
                BuilderState.set_cookie_key,
                BuilderState.set_cookie_value,
                key_placeholder="Cookie",
                add_label="Add cookie",
            ),
            value="cookies",
            padding_top="3",
        ),
        rx.tabs.content(
            rx.cond(
                BuilderState.supports_body,
                rx.vstack(
                    rx.select(
                        BODY_TYPES,
                        value=BuilderState.body_type,
                        on_change=lambda v: BuilderState.set_field("body_type", v),
                        width="160px",
                    ),
                    rx.cond(
                        BuilderState.body_type != "none",
                        rx.text_area(
                            value=BuilderState.body_text,
                            on_change=lambda v: BuilderState.set_field("body_text", v),
                            placeholder='{"key": "value"}  (JSON)  •  or  key=value lines (form)',
                            rows="6",
                            width="100%",
                            font_family="monospace",
                        ),
                        rx.fragment(),
                    ),
                    spacing="2",
                    width="100%",
                ),
                rx.text(
                    "Body applies only to POST/PUT/DELETE on the basic/async fetchers.",
                    size="1",
                    color_scheme="gray",
                ),
            ),
            value="body",
            padding_top="3",
        ),
        default_value="headers",
        width="100%",
    )


def _browser_options() -> rx.Component:
    return rx.cond(
        BuilderState.is_browser_fetcher,
        w.section(
            "Browser options",
            rx.grid(
                w.toggle("headless", BuilderState.headless, lambda v: BuilderState.set_field("headless", v)),
                w.toggle("network_idle", BuilderState.network_idle, lambda v: BuilderState.set_field("network_idle", v)),
                w.toggle("disable_resources", BuilderState.disable_resources, lambda v: BuilderState.set_field("disable_resources", v)),
                w.toggle("block_ads", BuilderState.block_ads, lambda v: BuilderState.set_field("block_ads", v)),
                w.toggle("dns_over_https", BuilderState.dns_over_https, lambda v: BuilderState.set_field("dns_over_https", v)),
                w.toggle("google_search", BuilderState.google_search, lambda v: BuilderState.set_field("google_search", v)),
                w.toggle("load_dom", BuilderState.load_dom, lambda v: BuilderState.set_field("load_dom", v)),
                columns="2",
                spacing="3",
                width="100%",
            ),
            rx.cond(
                BuilderState.is_stealthy,
                rx.grid(
                    w.toggle("solve_cloudflare", BuilderState.solve_cloudflare, lambda v: BuilderState.set_field("solve_cloudflare", v)),
                    w.toggle("block_webrtc", BuilderState.block_webrtc, lambda v: BuilderState.set_field("block_webrtc", v)),
                    w.toggle("hide_canvas", BuilderState.hide_canvas, lambda v: BuilderState.set_field("hide_canvas", v)),
                    w.toggle("allow_webgl", BuilderState.allow_webgl, lambda v: BuilderState.set_field("allow_webgl", v)),
                    columns="2",
                    spacing="3",
                    width="100%",
                ),
                rx.fragment(),
            ),
            rx.grid(
                w.labeled(
                    "wait (ms)",
                    rx.input(value=BuilderState.wait, on_change=lambda v: BuilderState.set_field("wait", v), type="number"),
                ),
                w.labeled(
                    "wait_selector",
                    rx.input(
                        value=BuilderState.wait_selector,
                        on_change=lambda v: BuilderState.set_field("wait_selector", v),
                        placeholder="#content",
                    ),
                ),
                w.labeled(
                    "selector state",
                    rx.select(
                        WAIT_STATES,
                        value=BuilderState.wait_selector_state,
                        on_change=lambda v: BuilderState.set_field("wait_selector_state", v),
                    ),
                ),
                columns="3",
                spacing="3",
                width="100%",
            ),
        ),
        rx.fragment(),
    )


def _request_panel() -> rx.Component:
    return rx.vstack(
        w.section(
            "Request",
            rx.grid(
                w.labeled(
                    "Fetcher",
                    rx.select(
                        FETCHER_OPTIONS,
                        value=BuilderState.fetcher,
                        on_change=lambda v: BuilderState.set_field("fetcher", v),
                    ),
                ),
                w.labeled(
                    "Method",
                    rx.select(
                        METHOD_OPTIONS,
                        value=BuilderState.method,
                        on_change=lambda v: BuilderState.set_field("method", v),
                        disabled=BuilderState.is_browser_fetcher,
                    ),
                ),
                columns="2",
                spacing="3",
                width="100%",
            ),
            w.labeled(
                "URL",
                rx.input(
                    value=BuilderState.url,
                    on_change=lambda v: BuilderState.set_field("url", v),
                    placeholder="https://example.com",
                    font_family="monospace",
                    width="100%",
                ),
            ),
            _request_tabs(),
            rx.grid(
                w.labeled(
                    "Proxy",
                    rx.input(
                        value=BuilderState.proxy,
                        on_change=lambda v: BuilderState.set_field("proxy", v),
                        placeholder="http://user:pass@host:port",
                    ),
                ),
                w.labeled(
                    "Impersonate (basic/async)",
                    rx.input(
                        value=BuilderState.impersonate,
                        on_change=lambda v: BuilderState.set_field("impersonate", v),
                        placeholder="chrome",
                        disabled=BuilderState.is_browser_fetcher,
                    ),
                ),
                columns="2",
                spacing="3",
                width="100%",
            ),
            rx.grid(
                w.labeled(
                    "Timeout (ms)",
                    rx.input(value=BuilderState.timeout_ms, on_change=lambda v: BuilderState.set_field("timeout_ms", v), type="number"),
                ),
                w.labeled(
                    "Redirects",
                    w.toggle("follow_redirects", BuilderState.follow_redirects, lambda v: BuilderState.set_field("follow_redirects", v)),
                ),
                columns="2",
                spacing="3",
                width="100%",
            ),
        ),
        _browser_options(),
        w.section(
            "Inline extraction rules (optional)",
            rule_editor(
                BuilderState.rule_rows,
                BuilderState.add_rule,
                BuilderState.remove_rule,
                BuilderState.set_rule_field,
                BuilderState.toggle_rule_first,
            ),
        ),
        rx.button(
            rx.icon("send", size=16),
            "Send request",
            on_click=BuilderState.submit,
            loading=BuilderState.is_loading,
            size="3",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )


# --------------------------------------------------------------------------- #
# Result panel
# --------------------------------------------------------------------------- #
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
            rx.code_block(
                r["values"].to_string(),
                language="json",
                wrap_long_lines=True,
                width="100%",
            ),
        ),
        padding="2",
        border=f"1px solid {rx.color('gray', 5)}",
        border_radius="medium",
        width="100%",
        margin_bottom="2",
    )


def _result_table(rows) -> rx.Component:
    return rx.table.root(
        rx.table.body(
            rx.foreach(
                rows,
                lambda item: rx.table.row(
                    rx.table.cell(rx.text(item["key"], weight="medium", font_family="monospace")),
                    rx.table.cell(rx.text(item["value"], font_family="monospace", size="1")),
                ),
            )
        ),
        width="100%",
    )


def _result_panel() -> rx.Component:
    return w.section(
        "Result",
        rx.cond(
            BuilderState.is_loading,
            rx.center(rx.vstack(rx.spinner(size="3"), rx.text("Running…"), align="center"), padding="6", width="100%"),
            rx.cond(
                BuilderState.error_message != "",
                w.error_panel(BuilderState.error_kind, BuilderState.error_message, BuilderState.error_detail),
                rx.cond(
                    BuilderState.has_result,
                    rx.vstack(
                        rx.hstack(
                            w.status_badge(
                                BuilderState.res_status.to_string() + " " + BuilderState.res_reason,
                                BuilderState.status_color,
                            ),
                            w.status_badge("anti-bot: " + BuilderState.res_anti_bot, BuilderState.anti_bot_color),
                            rx.spacer(),
                            rx.text(BuilderState.res_elapsed_ms.to_string() + "ms", size="1", color_scheme="gray"),
                            rx.text(BuilderState.res_payload_human, size="1", color_scheme="gray"),
                            width="100%",
                            align="center",
                            wrap="wrap",
                        ),
                        rx.text("→ " + BuilderState.res_final_url, size="1", font_family="monospace", color_scheme="gray"),
                        rx.tabs.root(
                            rx.tabs.list(
                                rx.tabs.trigger("Parsed", value="parsed"),
                                rx.tabs.trigger("HTML", value="html"),
                                rx.tabs.trigger("Headers", value="headers"),
                                rx.tabs.trigger("Cookies", value="cookies"),
                                rx.tabs.trigger("Redirects", value="history"),
                            ),
                            rx.tabs.content(
                                rx.cond(
                                    BuilderState.res_rules,
                                    rx.vstack(rx.foreach(BuilderState.res_rules, _rule_result), width="100%"),
                                    rx.text("No inline rules were applied.", color_scheme="gray"),
                                ),
                                value="parsed",
                                padding_top="3",
                            ),
                            rx.tabs.content(
                                rx.vstack(
                                    rx.cond(
                                        BuilderState.res_html_truncated,
                                        w.status_badge("HTML truncated for display", "amber"),
                                        rx.fragment(),
                                    ),
                                    w.code_block(BuilderState.res_html, "markup"),
                                    width="100%",
                                ),
                                value="html",
                                padding_top="3",
                            ),
                            rx.tabs.content(_result_table(BuilderState.res_headers), value="headers", padding_top="3"),
                            rx.tabs.content(_result_table(BuilderState.res_cookies), value="cookies", padding_top="3"),
                            rx.tabs.content(
                                rx.cond(
                                    BuilderState.res_history,
                                    rx.vstack(
                                        rx.foreach(
                                            BuilderState.res_history,
                                            lambda h: rx.text(h, font_family="monospace", size="1"),
                                        ),
                                        width="100%",
                                    ),
                                    rx.text("No redirects.", color_scheme="gray"),
                                ),
                                value="history",
                                padding_top="3",
                            ),
                            value=BuilderState.active_tab,
                            on_change=lambda v: BuilderState.set_field("active_tab", v),
                            width="100%",
                        ),
                        spacing="3",
                        width="100%",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.icon("inbox", size=32, color=rx.color("gray", 8)),
                            rx.text("No result yet — send a request.", color_scheme="gray"),
                            align="center",
                        ),
                        padding="8",
                        width="100%",
                    ),
                ),
            ),
        ),
    )


def builder_page() -> rx.Component:
    return page_shell(
        "Request Builder",
        rx.grid(
            _request_panel(),
            _result_panel(),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
            align="start",
        ),
    )
