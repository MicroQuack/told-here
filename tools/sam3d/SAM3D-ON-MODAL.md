# SAM 3D Objects on Modal: notes (Claude cloud round 16B, 29 Oct 2026; untested)

- **Licence (SAM License, 19 Nov 2025):** use, share and commercial use allowed; we own outputs. No fixed credit
  wording outside research papers. Credit line for site and video: "3D model generated with SAM 3D Objects by Meta
  (SAM License)" + link. Forbidden: sanctions, military/weapons/nuclear/espionage, reverse-engineering, privacy
  breaches (blur faces and number plates in photos). Meta can change terms. Not legal advice.
  https://github.com/facebookresearch/sam-3d-objects/blob/main/LICENSE
- **Access:** Hugging Face gated form (legal name, date of birth, organisation; no edits after submitting). Wait:
  30 minutes to 14 days; some 2026 requests pending for months (issue #5). Then a Read token ->
  Modal secret `huggingface-secret` with key `HF_TOKEN` (Steve creates it; Claude never types tokens).
- **GPU:** needs 32 GB+. Use **L40S (48 GB), $1.95/h**. Avoid Blackwell (RTX PRO 6000, B200, B300): no kernels for
  torch 2.5.1+cu121. Estimate: image build 1-3 attempts (~$0-1 each), weights 13.2 GB (<$0.10), each run
  $0.20-0.45; total about **$3-6**. Starter plan gives $30/month free; the $100 hackathon credit is spare.
- **Buildings:** made for objects. Coarse (64^3 voxels, mesh simplified 95%): windows become colour, not shape.
  Hidden sides invented. No real-world scale (scale in Blender to one known measurement). Use a corner photo with two
  facades and the whole roofline, no trees/cars, under ~2000 px; try 2-3 seeds. One study (overhead NYC imagery,
  arXiv 2512.22452) found it better than TRELLIS on roofs.
- **Mask:** PNG same size as the photo, white = building. Draw by hand (Photopea) or use SAM 2 with a box on the Mac
  (Apache 2.0, weights not gated; `SAM2_BUILD_CUDA=0 pip install -e .`, `device="cpu"`). SAM 3 needs a second
  gated approval.
- **Unsure steps:** pip instead of conda; CUDA builds without a GPU (if "Not compiled with GPU support", add
  `gpu="L40S"` to the PyTorch3D and gsplat build steps); apt libraries guessed; whether `output["glb"]` exists
  (splat .ply is returned either way); Modal build time limits.
- **Known problems:** PyTorch3D build fails on old glibc (Ubuntu 22.04 is fine); out of memory under 32 GB; pale GLB
  colours (#75); results not saved unless exported (handled).

## 29 Oct log
- Build 1 failed: `nvidia-pyindex` (in requirements.txt) would not build, and pypi.ngc.nvidia.com is unreachable from
  Modal's builder. Fix in sam3d_app.py: sed it out of requirements.txt after clone; extra index = PyTorch cu121 only.
- Mask for the Church's test: SAM 3.1 (tools/sam/sam_mask.py, prompt "the brick factory building on the corner",
  confidence 0.89). **Gotcha:** the mask came back in a 1280-wide frame pasted top-left on the 1920 canvas; rescaled
  (crop 1280x774, resize to 1920x1161) -> out/reconstruction/churchs/sam3d/mask-fixed.png. Overlay checked: building
  covered; cars cut the bottom edge; a bit of the next building on the right included.
- SAM 3D build 2 failed at PyTorch3D link step (no clang++); added apt clang before that layer; build 3 running (build-3.log).
- Build 3 failed: .[inference] rebuilt gsplat in an isolated env without torch. Fix: sed gsplat out of requirements.inference.txt + --no-build-isolation. Build 4 running (build-4.log).
- Build 4 failed: `pip install --no-build-isolation -e '.[inference]'` could not import hatchling.build (repo's build
  backend). Fix: pip_install hatchling + hatch-requirements-txt before that layer. Build 5 then wanted `editables`; added. Build 6 running (build-6.log).
- Build 6: image BUILT (im-jWntAADXWI2smMYdjR9YJk). But Modal stops any run of this app with "Please add a payment
  method to use L40S GPU functions", even the CPU-only download_weights. Needs a card on the Modal account (Steve).
- Steve added a card to Modal (29 Oct, usage limit $120; card unlocks $30/month free on top of the $100 credit).
  download_weights done (19 files, ~6.5 min, weights.log). Church's run started ~14:35 (run-churchs.log).
- Church's run 1 FAILED: lightning needs pkg_resources (missing in new setuptools). Modal kept restarting the GPU
  container for ~20 min before Claude stopped it (watch for crash loops: stop at the first repeated Traceback).
  Fix: pip_install("setuptools<75") after patching/hydra.
- **Church's run 2 WORKED (29 Oct 14:44).** Output in out/reconstruction/churchs/sam3d/: churchs-sam3d.glb (23 MB,
  572k vertices, photo colours baked in), .ply (74 MB Gaussian splat), _pose.json. Quick Blender views
  churchs-sam3d-view1..3.png. Claude's verdict: front reads as the real building (tower, top light, slate slope,
  arched door, roundel, real brick colour); soft and blurry close up; the back is invented (a second gable);
  23 MB is too big for the map without decimating. Unit cube size: needs scaling to metres for the map.
  Licence: the photo's pixels are baked into the model, so it is a derivative of the CC BY-SA 3.0 photo: credit
  Cj1340 and share the model under CC BY-SA 3.0. (Codex models use the photo only as reference.)
