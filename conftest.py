"""Root pytest configuration (T-104): keep the default run fast and light.

    pytest                  # default: fast suite, heavy tests skipped (~1 min, low RAM)
    pytest -m lento         # only the heavy ones (OCR models, video, 3D scan, LLM)
    RODI_LENTOS=1 pytest    # everything

Heavy tests are marked here by node id, so no test file of another role has to change. The `lento`
marker also covers the tests that call Gemini (`@pytest.mark.lento` in eval/). At the end of the run
the peak RAM of the pytest process is printed.
"""
import os
import sys

import pytest

# Node-id prefixes (relative to the repo root) of tests that are slow or memory-hungry.
# Measured with `pytest --durations=0` on Isaac's laptop (see coord/tablero/T-104.md).
# Each was >= 2 s there (together ~57 s of the 108 s run); the rest of the suite still covers every level.
PESADOS = (
    "nivel3/escaneo3d/test_escaneo.py",                                  # 3D scan from synthetic video, ~8 s each
    "nivel3/test_plantilla.py::test_mae_sintetico_menor_de_0_2_mm",       # synthetic bench, 7.8 s
    "nivel3/test_plantilla.py::test_medir_tres_zonas_y_sin_plantilla",    # 2.3 s
    "nivel3/test_estrias.py::test_tres_monedas_tres_estrias",             # 6.5 s
    "nivel3/test_testigo.py::test_mae_sintetico",                         # synthetic bench, 4.2 s
    "nivel3/test_testigo.py::test_resting_mode_phone_on_its_edge",        # 3.1 s
    "nivel3/test_profundidad_xr.py::test_raw_tof_burst_is_fused_over_time",  # 2.7 s
    "backend/test_main.py::test_n5",                                      # decodes a video, 6.5 s
)


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "lento: slow or heavy (OCR models, video, 3D scan) or calls an external LLM; "
        "skipped by default, run with `pytest -m lento`")
    if not config.option.markexpr and os.environ.get("RODI_LENTOS") != "1":
        config.option.markexpr = "not lento"


def pytest_collection_modifyitems(config, items):
    marca = pytest.mark.lento
    for item in items:
        nodeid = item.nodeid.replace("\\", "/")
        if any(nodeid.startswith(p) for p in PESADOS):
            item.add_marker(marca)


def _pico_ram_mb():
    """Peak resident memory of this process in MB, or None if it cannot be read."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class PMC(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                            ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                            ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

            pmc = PMC()
            pmc.cb = ctypes.sizeof(PMC)
            kernel32 = ctypes.WinDLL("kernel32")
            psapi = ctypes.WinDLL("psapi")
            kernel32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
            if psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                return pmc.PeakWorkingSetSize / 2**20
            return None
        import resource
        pico = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return pico / 2**20 if sys.platform == "darwin" else pico / 2**10
    except Exception:
        return None


def pytest_terminal_summary(terminalreporter):
    mb = _pico_ram_mb()
    if mb is not None:
        terminalreporter.write_line(f"peak RAM of the pytest process: {mb:.0f} MB")
