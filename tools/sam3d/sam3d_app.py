# sam3d_app.py: SAM 3D Objects on Modal (client 1.x). One photo + mask in, GLB out.
# Written by Claude cloud round 16B (29 Oct 2026); NOT yet tested end to end. Notes: SAM3D-ON-MODAL.md
#   1) modal secret create huggingface-secret HF_TOKEN=hf_xxx   (Steve does this, or uses Modal's dashboard)
#   2) modal run sam3d_app.py::download_weights      (first run also builds the big image: 30-90 min)
#   3) modal run sam3d_app.py --image building.jpg --mask mask.png
from pathlib import Path
import modal

REPO_URL = "https://github.com/facebookresearch/sam-3d-objects.git"
REPO_SHA = "f91db411c50efee93d8db7aeb323885650f6f722"  # main on 2026-10-29
REPO_DIR = "/root/sam-3d-objects"
WEIGHTS_DIR = "/weights"
CKPT_DIR = f"{WEIGHTS_DIR}/checkpoints"

TORCH_CU121 = "https://download.pytorch.org/whl/cu121"
KAOLIN_LINKS = "https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.5.1_cu121.html"
PYTORCH3D = "git+https://github.com/facebookresearch/pytorch3d.git@75ebeeaea0908c5527e7b1e305fbc7681382db47"
GSPLAT = "git+https://github.com/nerfstudio-project/gsplat.git@2323de5905d5e90e035f792fe65bad0fedd413e7"
FLASH_ATTN = ("https://github.com/Dao-AILab/flash-attention/releases/download/v2.8.3/"
              "flash_attn-2.8.3+cu12torch2.5cxx11abiFALSE-cp311-cp311-linux_x86_64.whl")

# The image builder has no GPU, so tell the CUDA compilers which GPU to target.
BUILD_ENV = {
    "CUDA_HOME": "/usr/local/cuda",
    "FORCE_CUDA": "1",               # pytorch3d: build GPU code even without a GPU
    "TORCH_CUDA_ARCH_LIST": "8.9",   # L40S. Use "8.0;8.9;9.0" if you may switch to A100/H100
    "MAX_JOBS": "8",
    "PIP_EXTRA_INDEX_URL": TORCH_CU121,  # setup.md also lists pypi.ngc.nvidia.com; unreachable from Modal
}

image = (
    modal.Image.from_registry("nvidia/cuda:12.1.1-devel-ubuntu22.04", add_python="3.11")
    .entrypoint([])
    .apt_install("git", "build-essential", "ninja-build", "libgl1", "libegl1", "libglib2.0-0",
                 "libsm6", "libxext6", "libxrender1", "libxi6", "libxkbcommon0",
                 "libxxf86vm1", "libxfixes3", "libgomp1")
    .run_commands(f"git clone {REPO_URL} {REPO_DIR} && git -C {REPO_DIR} checkout {REPO_SHA}")
    # nvidia-pyindex only adds NVIDIA's package index, which the Modal builder cannot reach; drop it.
    .run_commands(f"sed -i '/nvidia-pyindex/d' {REPO_DIR}/requirements.txt",
                  "python -m pip install --upgrade pip setuptools wheel")
    .pip_install("torch==2.5.1", "torchvision==0.20.1", index_url=TORCH_CU121)
    # setup.md: pip install -e '.[dev]'
    .run_commands(f"cd {REPO_DIR} && python -m pip install -e '.[dev]'", env=BUILD_ENV)
    # setup.md: pip install -e '.[p3d]'  -> the two packages in requirements.p3d.txt
    # Modal's add_python build links C++ extensions with clang++; install it (layer added after the cached steps).
    .apt_install("clang")
    .run_commands(f"python -m pip install --no-build-isolation '{PYTORCH3D}'", env=BUILD_ENV)
    .pip_install(FLASH_ATTN)  # prebuilt wheel; saves an hour of compiling
    # setup.md: pip install -e '.[inference]'  (gsplat compiles here)
    .run_commands(f"python -m pip install --no-build-isolation '{GSPLAT}'", env=BUILD_ENV)
    # gsplat is already built above; drop it here so pip does not rebuild it without torch.
    # --no-build-isolation needs the repo's build backend installed first (build 4 failed on hatchling).
    .pip_install("hatchling", "hatch-requirements-txt", "editables")
    .run_commands(f"sed -i '/gsplat/d' {REPO_DIR}/requirements.inference.txt && cd {REPO_DIR} && python -m pip install --no-build-isolation -e '.[inference]'",
                  env={**BUILD_ENV, "PIP_FIND_LINKS": KAOLIN_LINKS})
    # setup.md: ./patching/hydra
    .run_commands(f"cd {REPO_DIR} && python patching/hydra")
    # lightning imports pkg_resources, which new setuptools no longer ships (first Church's run failed on it).
    .pip_install("setuptools<75")
    .env({
        "CUDA_HOME": "/usr/local/cuda",
        "CONDA_PREFIX": "/usr/local/cuda",       # notebook/inference.py crashes without this
        "LIDRA_SKIP_INIT": "true",
        "HF_HOME": f"{WEIGHTS_DIR}/hf_home",     # cache extra model downloads on the Volume
        "TORCH_HOME": f"{WEIGHTS_DIR}/torch_home",
    })
)

app = modal.App("sam3d-objects-test")
weights = modal.Volume.from_name("sam3d-weights", create_if_missing=True)
hf_secret = modal.Secret.from_name("huggingface-secret", required_keys=["HF_TOKEN"])
download_image = modal.Image.debian_slim(python_version="3.11").pip_install("huggingface_hub<1.0")


@app.function(image=download_image, volumes={WEIGHTS_DIR: weights}, secrets=[hf_secret], timeout=3600)
def download_weights():
    """Download the ~13 GB of checkpoints into the Volume, once."""
    import os, shutil
    from huggingface_hub import snapshot_download

    if Path(CKPT_DIR, "pipeline.yaml").exists():
        print("Weights already in the Volume.")
        return
    tmp = f"{WEIGHTS_DIR}/hf-download"
    snapshot_download("facebook/sam-3d-objects", local_dir=tmp, allow_patterns=["checkpoints/*"],
                      max_workers=1, token=os.environ["HF_TOKEN"])
    shutil.move(f"{tmp}/checkpoints", CKPT_DIR)
    shutil.rmtree(tmp, ignore_errors=True)
    weights.commit()
    print(sorted(os.listdir(CKPT_DIR)))


@app.cls(image=image, gpu="L40S", volumes={WEIGHTS_DIR: weights}, timeout=1800, scaledown_window=120)
class Sam3D:
    @modal.enter()
    def load(self):
        import os, sys
        os.chdir(REPO_DIR)
        sys.path.insert(0, f"{REPO_DIR}/notebook")
        from inference import Inference  # the README's public API
        self.model = Inference(f"{CKPT_DIR}/pipeline.yaml", compile=False)

    @modal.method()
    def reconstruct(self, image_bytes: bytes, mask_bytes: bytes, seed: int = 42) -> dict:
        import io, tempfile
        import numpy as np
        from PIL import Image, ImageOps

        img = np.array(ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes))).convert("RGB"))
        mask = np.array(Image.open(io.BytesIO(mask_bytes)).convert("L")) > 127
        if img.shape[:2] != mask.shape:
            raise ValueError(f"Photo is {img.shape[1]}x{img.shape[0]}, mask is "
                             f"{mask.shape[1]}x{mask.shape[0]}. They must match.")

        out = self.model(img, mask, seed=seed)
        weights.commit()  # keep anything downloaded on the first run

        result = {}
        with tempfile.TemporaryDirectory() as d:
            if out.get("glb") is not None:
                out["glb"].export(f"{d}/out.glb")
                result["glb"] = Path(f"{d}/out.glb").read_bytes()
            out["gs"].save_ply(f"{d}/out.ply")
            result["ply"] = Path(f"{d}/out.ply").read_bytes()
        result["pose"] = {k: out[k].detach().cpu().tolist()
                          for k in ("scale", "rotation", "translation") if k in out}
        return result


@app.local_entrypoint()
def main(image: str, mask: str, seed: int = 42, out: str = "building"):
    import json
    res = Sam3D().reconstruct.remote(Path(image).read_bytes(), Path(mask).read_bytes(), seed)
    if "glb" in res:
        Path(f"{out}.glb").write_bytes(res["glb"])
        print(f"Saved {out}.glb")
    else:
        print("No mesh came back, only the splat.")
    Path(f"{out}.ply").write_bytes(res["ply"])
    Path(f"{out}_pose.json").write_text(json.dumps(res["pose"], indent=2))


@app.function(image=image, timeout=600)
def build_only():
    """Builds the big image without a GPU or weights, so the slow part can run first."""
    import torch, sys
    print("Image ready. Python", sys.version.split()[0], "torch", torch.__version__)
