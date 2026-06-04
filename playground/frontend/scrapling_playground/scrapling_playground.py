"""Reflex application entrypoint — registers the theme and all pages."""

from __future__ import annotations

import reflex as rx

from scrapling_playground.pages.benchmark import benchmark_page
from scrapling_playground.pages.builder import builder_page
from scrapling_playground.pages.dashboard import dashboard_page
from scrapling_playground.pages.parser import parser_page
from scrapling_playground.state.dashboard import DashboardState

app = rx.App(
    theme=rx.theme(
        appearance="dark",
        accent_color="iris",
        gray_color="slate",
        radius="large",
        scaling="100%",
    ),
)

# The dashboard polls the backend on load.
app.add_page(dashboard_page, route="/", title="Dashboard · Scrapling Playground", on_load=DashboardState.load)
app.add_page(builder_page, route="/builder", title="Request Builder · Scrapling Playground")
app.add_page(parser_page, route="/parser", title="Parser Playground · Scrapling Playground")
app.add_page(benchmark_page, route="/benchmark", title="Benchmark · Scrapling Playground")
