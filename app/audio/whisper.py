import ctypes
import importlib.util
from pathlib import Path

import ctranslate2
import numpy as np
from faster_whisper import WhisperModel

CUDA_LIBRARIES = ("libcublas.so.12", "libcudnn.so.9")


def load_cuda_libraries():
    """Raises OSError if they're missing. Finds pip-installed ones, which the system doesn't."""
    nvidia = importlib.util.find_spec("nvidia")
    folders = nvidia.submodule_search_locations if nvidia else []
    for name in CUDA_LIBRARIES:
        found = [path for folder in folders for path in Path(folder).glob(f"*/lib/{name}")]
        ctypes.CDLL(str(found[0]) if found else name, mode=ctypes.RTLD_GLOBAL)


def load_whisper(size, cpu_size=None, **options):
    """Load a Whisper model on the GPU if it really works, otherwise on the CPU.

    cpu_size: a smaller model to use instead when there's no GPU.
    """
    if ctranslate2.get_cuda_device_count() > 0:
        try:
            load_cuda_libraries()
            model = WhisperModel(size, device="cuda", compute_type="int8", **options)
            # Some GPU problems only show up once it processes audio
            segments, _ = model.transcribe(np.zeros(16000, np.float32), language="en")
            list(segments)
            print(f"Whisper {size}: using GPU")
            return model
        except (OSError, RuntimeError) as error:
            print(f"Whisper {size}: GPU unavailable ({error})")

    size = cpu_size or size
    print(f"Whisper {size}: using CPU")
    return WhisperModel(size, device="cpu", compute_type="int8", **options)
