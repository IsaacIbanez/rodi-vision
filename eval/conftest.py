"""Configuración de pytest para eval/: marca `lento` (llama a Gemini) excluida por defecto.

    py -m pytest eval -q             # sin los lentos
    py -m pytest eval -q -m lento    # solo los lentos
    RODI_LENTOS=1 py -m pytest eval -q   # todo
"""
import os


def pytest_configure(config):
    config.addinivalue_line("markers", "lento: llama a un LLM externo (Gemini); requiere GEMINI_API_KEY")
    if not config.option.markexpr and os.environ.get("RODI_LENTOS") != "1":
        config.option.markexpr = "not lento"
