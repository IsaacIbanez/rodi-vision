"""pytest configuration for eval/: the `lento` marker (calls Gemini) is excluded by default.

    py -m pytest eval -q             # without the slow ones
    py -m pytest eval -q -m lento    # only the slow ones
    RODI_LENTOS=1 py -m pytest eval -q   # everything
"""
import os


def pytest_configure(config):
    config.addinivalue_line("markers", "lento: calls an external LLM (Gemini); needs GEMINI_API_KEY")
    if not config.option.markexpr and os.environ.get("RODI_LENTOS") != "1":
        config.option.markexpr = "not lento"
