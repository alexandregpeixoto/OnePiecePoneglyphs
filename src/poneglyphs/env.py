from __future__ import annotations

import importlib.util
import platform
import sys

import pandas as pd


CORE_MODULES = ["numpy", "pandas", "PIL", "cv2", "sklearn"]
OPTIONAL_MODULES = ["matplotlib", "gradio", "torch", "torchvision", "sam2", "hdbscan"]


def module_available(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def environment_table(include_gpu: bool = False) -> pd.DataFrame:
    rows = [
        {"component": "python", "available": True, "detail": sys.version.replace("\n", " ")},
        {"component": "platform", "available": True, "detail": platform.platform()},
    ]
    for name in CORE_MODULES + OPTIONAL_MODULES:
        rows.append({"component": name, "available": module_available(name), "detail": ""})

    if include_gpu and module_available("torch"):
        try:
            import torch

            rows.append({"component": "torch.cuda", "available": torch.cuda.is_available(), "detail": ""})
            rows.append(
                {
                    "component": "cuda.device",
                    "available": torch.cuda.is_available(),
                    "detail": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "",
                }
            )
        except Exception as exc:
            rows.append({"component": "torch.cuda", "available": False, "detail": str(exc)})
    return pd.DataFrame(rows)


def install_hint() -> str:
    return (
        "Recommended setup:\n"
        "  py -m pip install -e .[ui,viz]\n"
        "For RTX/CUDA experiments, install a CUDA-compatible PyTorch build first, then SAM2 from its official repository.\n"
        "The core OpenCV pipeline works without SAM2."
    )
