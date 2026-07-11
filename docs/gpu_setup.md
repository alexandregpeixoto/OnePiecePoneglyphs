# RTX 3070 GPU Setup

The core workbench runs without GPU dependencies. GPU support is for heavier segmentation and embedding experiments.

## Check Current Environment

```powershell
$env:PYTHONPATH='src'
py -m poneglyphs.cli env --gpu
```

## Recommended Install Order

1. Install a CUDA-compatible PyTorch build for your local driver.
2. Install the workbench UI and visualization extras.
3. Install SAM2 from the official repository.

Example commands, adjusted as needed for the current PyTorch CUDA selector:

```powershell
py -m pip install --upgrade pip
py -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
py -m pip install -e .[ui,viz]
py -m pip install git+https://github.com/facebookresearch/sam2.git
```

After installation:

```powershell
$env:PYTHONPATH='src'
py -m poneglyphs.cli env --gpu
```

Expected result:

```text
torch.cuda True
cuda.device NVIDIA GeForce RTX 3070
```

## Current SAM2 Integration Boundary

The implemented CLI uses OpenCV segmentation as the reliable fallback. SAM2 is intentionally treated as an assisted segmentation layer:

- use SAM2 to generate/refine stone and text-region masks
- save masks/prompts under `data/segments/`
- feed accepted masks into the glyph review workflow

This avoids treating neural masks as ground truth. Human review remains the authority for the glyph inventory.
