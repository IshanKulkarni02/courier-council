# Phase 2 setup: WSL2 on the RTX 3050 laptop

Unsloth's Windows-native support -- especially the `llama.cpp` build step that
GGUF export triggers -- is meaningfully less reliable than under a standard
Linux build toolchain. Recommended path: WSL2 + Ubuntu, not native Windows
Python.

1. Install WSL2 + Ubuntu (`wsl --install -d Ubuntu` from an elevated
   PowerShell).
2. Install the NVIDIA CUDA-on-WSL driver on the **Windows side** (not inside
   WSL2) -- this is the one Windows-side step; everything else happens inside
   WSL2.
3. Inside the Ubuntu WSL2 shell, verify the GPU is visible before installing
   anything else:
   ```
   nvidia-smi
   ```
   If this doesn't show the RTX 3050, stop and fix the driver install first --
   nothing downstream will work without it.
4. Install a CUDA-matched `torch` build, then the rest of `requirements.txt`:
   ```
   pip install torch --index-url https://download.pytorch.org/whl/cu121
   pip install -r requirements.txt
   ```
5. Copy `ml/common/` and `ml/phase2_finetune/` (this folder) into the WSL2
   filesystem, then run `finetune_navigator.py` from there.

If you use native Windows anyway: training itself may well succeed, but expect
the GGUF export step (`model.save_pretrained_gguf`, which builds `llama.cpp`
on first use) to be the most likely failure point, since it needs a working
CMake + MSVC/clang toolchain. If that happens, you don't need to redo
training -- just run the GGUF export step inside WSL2 against the
already-trained checkpoint under `outputs/`.
