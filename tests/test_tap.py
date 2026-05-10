"""Tests for TAP CLI."""

import pytest
from tap.cli import (
    color_status,
    format_time,
)
from rich.syntax import Syntax


class TestColorStatus:
    """Tests for color_status function."""

    def test_success_codes(self):
        """2xx codes should return green."""
        assert color_status(200) == "green"
        assert color_status(201) == "green"
        assert color_status(204) == "green"

    def test_redirect_codes(self):
        """3xx codes should return yellow."""
        assert color_status(301) == "yellow"
        assert color_status(302) == "yellow"
        assert color_status(304) == "yellow"

    def test_client_error_codes(self):
        """4xx codes should return red."""
        assert color_status(400) == "red"
        assert color_status(401) == "red"
        assert color_status(404) == "red"

    def test_server_error_codes(self):
        """5xx codes should return bold red."""
        assert color_status(500) == "bold red"
        assert color_status(502) == "bold red"
        assert color_status(503) == "bold red"


class TestFormatTime:
    """Tests for format_time function."""

    def test_milliseconds(self):
        """Times under 1 second should show ms."""
        assert format_time(0.1) == "100.00ms"
        assert format_time(0.5) == "500.00ms"
        assert format_time(0.999) == "999.00ms"

    def test_seconds(self):
        """Times under 60 seconds should show seconds."""
        assert format_time(1.0) == "1.00s"
        assert format_time(10.5) == "10.50s"
        assert format_time(59.99) == "59.99s"

    def test_minutes(self):
        """Times over 60 seconds should show minutes."""
        assert format_time(60.0) == "60.0s"
        assert format_time(120.5) == "120.5s"
