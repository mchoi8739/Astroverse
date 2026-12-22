# Astroverse on Windows

[Home](../README.md) · [Gravity experiment](gravity.md) · [First run](log/2026-12-17.md)

If this PC is already configured, start with **Launch**. The examples use PowerShell and portable paths. Versions and measurements describe the setup verified on December 17, 2026.

## Launch

```powershell
Set-Location "$HOME\Documents\Astroverse"
.\launch.cmd Comparison
```

From left to right, the blue, orange and white spheres represent Earth, Mars and the Moon. The animation loops every three seconds. Pause at frame 60 to compare their heights. Run the commands below individually.

| Goal | Command |
| --- | --- |
| Run live lunar physics | `.\launch.cmd Moon` or `.\launch.cmd`, then press Play |
| Simulate and render the [P07 galaxy collision](../experiments/particle-dynamics/P07-galaxy-collision/README.md) with CUDA and FFmpeg | `.\launch.cmd Galaxy` |
| Run the [gas-rich encounter and comparison](../experiments/particle-dynamics/P07-galaxy-collision/starburst.md) with CUDA and FFmpeg including drawtext | `.\launch.cmd Galaxy gas` |
| Run the [high-resolution gas encounter](../experiments/particle-dynamics/P07-galaxy-collision/deep.md) with CUDA, FFmpeg and 90 GB of free space | [Serial run, restart and rendering commands](../experiments/particle-dynamics/P07-galaxy-collision/deep.md#reproduce-the-experiment) |
| Drive the [P10 rover](../experiments/surface-exploration/P10-lunar-rover/README.md) | `.\launch.cmd Rover` |
| Test rover physics without a window | `.\launch.cmd Rover --check` |
| Run the [P10-SR arm demonstration](../experiments/surface-exploration/P10-lunar-rover/sample-return.md) | `.\launch.cmd SR` |
| Verify a full payload in P10-SR | `.\launch.cmd SR --check --payload 1` |
| Watch the [granular collection experiment](../experiments/surface-exploration/P10-lunar-rover/regolith.md) with live measurements | `.\launch.cmd Regolith` |
| Verify collection and record a fresh take at 20 Hz | `.\launch.cmd Regolith --check` |
| [Compare five sampling tools](../experiments/surface-exploration/P10-lunar-rover/scoops.md) in their own output folders | `.\launch.cmd Scoops --seeds 731 732 733` |
| Replay the recorded excavator trial | `.\launch.cmd Scoops --tool excavator --seeds 733 --play` |
| Cycle the [three interdigitating tools and the sweep arm](../experiments/surface-exploration/P10-lunar-rover/fingers.md) without soil and export a four-way video | `.\launch.cmd Fingers --bench` |
| Run the four powered tools on the same packings as the five reference tools | `.\launch.cmd Fingers --seeds 731 732 733` |
| Compare all nine tools after both sets have run | `.\launch.cmd Fingers --compare --seeds 731 732 733` |
| Run the [Talon + Sweep hybrid](../experiments/surface-exploration/P10-lunar-rover/hybrid.md) in its own output folder | `.\launch.cmd Hybrid --seeds 731 732 733` |
| Audit ten tools after running Scoops, Fingers and Hybrid | `.\launch.cmd Hybrid --compare --seeds 731 732 733` |
| Prepare [100 matched packings for three tools](../experiments/surface-exploration/P10-lunar-rover/survey.md) | `.\launch.cmd Survey --prepare` |
| Run or resume independent CPU PhysX trials | `.\launch.cmd Survey --run --workers 4` |
| Show trial and matched packing counts | `.\launch.cmd Survey --status` |
| Audit the complete study and calculate motor power, g/J and failure intervals | `.\launch.cmd Survey --report` |
| Record the second cut for the [comparison movie](../experiments/surface-exploration/P10-lunar-rover/survey.md#comparison-movie) | `.\launch.cmd Survey --clips` |
| Combine the pilot and load stop with the final 100-packing results | `.\launch.cmd Survey --movie` |
| Compare [fixed and adaptive Talon](../experiments/surface-exploration/P10-lunar-rover/adaptive.md) after `Survey --prepare` | `.\launch.cmd Talon --run --workers 4` |
| Check Talon progress or validate both controllers | `.\launch.cmd Talon --status` or `.\launch.cmd Talon --report` |
| Reproduce the Talon clips and assemble the comparison | `.\launch.cmd Talon --clips` then `.\launch.cmd Talon --movie` |
| Record the [granular replay](../experiments/surface-exploration/P10-lunar-rover/fines.md) boundary motion from adaptive Talon 731 | `.\launch.cmd Fines --motion` |
| Run the two Warp contact models on CUDA and trace material IDs | `.\launch.cmd Fines --solve`, `.\launch.cmd Fines --control`, then `.\launch.cmd Fines --audit` |
| Export the new RTX footage and comparison | `.\launch.cmd Fines --render` then `.\launch.cmd Fines --movie` |
| Watch the latest successful take with RTX materials and moving cameras | `.\launch.cmd Lunar` |
| Export eight 1600 × 900 PNG frames including the open cut and downward pour | `.\launch.cmd Lunar --stills` |
| [Export the current scene to an MP4](../experiments/surface-exploration/P10-lunar-rover/regolith.md) with FFmpeg | `.\launch.cmd Lunar --video` |
| Generate both scenes | `.\.venv\Scripts\python.exe gravity.py` |
| Select the CPU | `.\.venv\Scripts\python.exe gravity.py --device cpu` |
| Select the GPU | `.\.venv\Scripts\python.exe gravity.py --device cuda:0` |
| Run unit tests | `.\.venv\Scripts\python.exe -m unittest -v` |
| Generate scenes and check lunar physics | `.\launch.cmd --check` |
| Open the standard Isaac Sim application | `C:\isaacsim\isaac-sim.bat` |

The drop launcher overwrites both drop scenes. The Rover command regenerates only `out\P10_Rover.usda`. Save manual edits under another name. To inspect existing files, use **File → Open** in Isaac Sim, select `out\Comparison.usda` or `out\Moon.usda` and switch the viewport camera to `/World/Overview`.

### Which processor runs the simulation?

These are the hardware paths used for the recorded experiments. The serial launcher checks access to a shared machine even when a particular solver runs on the CPU.

| Project | Physics | Rendering and playback |
| --- | --- | --- |
| [P01 orbits](../experiments/orbital-mechanics/P01-solar-system/README.md#omniverse-stack) | NumPy on the CPU, double precision | HTML playback and OpenUSD export |
| [P07 galaxy encounters](../experiments/particle-dynamics/P07-galaxy-collision/README.md#omniverse-stack) | All four production models use Warp on one GeForce RTX 5070 Ti at `cuda:0`. The baseline and original gas pair use direct gravity. Both high-resolution pairs use a GPU octree. | Warp projects the light on the same GPU. FFmpeg encodes the videos on the CPU. |
| [P10 lunar rover](../experiments/surface-exploration/P10-lunar-rover/README.md#omniverse-stack) | CPU PhysX for the rover, arm and sample contacts. Separate fine-grain and arm feedback experiments use Warp on CUDA. | Isaac Sim and Kit use RTX for the recorded views. |

### Run the P10-SR mission

The [sample-return guide](../experiments/surface-exploration/P10-lunar-rover/sortie.md#run-from-powershell) lists the commands in order. `.\launch.cmd Mission sites` launches three headless CPU PhysX workers. Use `--workers 1` to run them sequentially. The `hill`, `transit` and `report` actions check mobility and delivery. The `render` action needs RTX and FFmpeg. The separate `feedback` experiment requires a CUDA-capable GPU and the earlier Talon motion trace. Generated results go to `out/sortie/`.

### Run one experiment at a time

For a shared NVIDIA GPU, prefix each foreground simulation, render or GPU test with [the serial runner](../tools/serial_run.py). This example checks the launch path without starting a simulation.

```powershell
.\.venv\Scripts\python.exe -B tools/serial_run.py .\.venv\Scripts\python.exe --version
```

Replace the second Python command with the program and arguments for one experiment. The runner holds an operating-system lock on `out/simulation.lock` while the child runs. It also checks for compute processes reported by `nvidia-smi` twice, one second apart. Exit code 75 indicates a busy slot or GPU during these checks. Wait for the other job to finish and retry. Leave the lock file in place. The operating system releases the lock when the runner exits.

The lock covers only cooperating commands in the same checkout. Finish any independent run first. A program started elsewhere after the checks can still use the GPU. Keep the child in the foreground so that the lock covers its entire run.

## 1. Inspect the machine and tools

```powershell
nvidia-smi
nvidia-smi --query-gpu=name,memory.total,memory.free,driver_version --format=csv
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,BuildNumber,TotalVisibleMemorySize,FreePhysicalMemory
Get-PhysicalDisk
Get-Volume
Get-Command git,gh,uv,py,python -ErrorAction SilentlyContinue
```

| Component | Initial observation |
| --- | --- |
| OS | Windows 11 Home x64, build 26300 |
| CPU | Ryzen 7 9800X3D, 8 physical cores, 16 logical processors |
| RAM | 32 GB |
| GPU | GeForce RTX 5070 Ti, 16,303 MiB VRAM, 12,674 MiB free at inspection |
| Driver | 596.49 |
| Storage | 2 TB NVMe SSD, approximately 778 GiB free on C |

We chose Windows to use the local RTX GPU. We reviewed the [Isaac Sim requirements](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/requirements.html) and verified operation by running the application. RAM and VRAM were at the listed minimum capacities. We did not benchmark large scenes or training.

## 2. Get the repository

On a new PC, clone the existing project.

```powershell
Set-Location "$HOME\Documents"
git clone https://github.com/mchoi8739/Astroverse.git
Set-Location Astroverse
git status --short --branch
```

The following commands document the original creation of the public repository. Skip them for existing checkouts. We configured a GitHub noreply address for this repository only.

```powershell
gh auth status
gh api user --jq .login
gh repo create mchoi8739/Astroverse --public
git init -b main "$HOME\Documents\Astroverse"
Set-Location "$HOME\Documents\Astroverse"
git remote add origin https://github.com/mchoi8739/Astroverse.git
```

## 3. Separate the Python environments

| Component | Generator | Viewer |
| --- | --- | --- |
| Entry point | `.venv\Scripts\python.exe` | `C:\isaacsim\python.bat` |
| Runtime | CPython 3.12.16 | Bundled CPython 3.12 |
| Warp | 1.20.1 | 1.17.0 |
| USD | usd-core 26.11 | Bundled USD |
| Workload | NumPy 2.5.5, GPU computation and USD authoring | Kit, PhysX, RTX and UI |

The processes exchange USD files. Keep the generator packages separate from the bundled runtime to avoid dependency conflicts. Use an ordinary PowerShell session without an active virtual environment and call each interpreter explicitly.

On the original machine, the Windows `python.exe` alias did not resolve to a working interpreter. We used another available interpreter to install [uv](https://github.com/astral-sh/uv) in a temporary directory. This example assumes a working Python. If uv is already on PATH, set `$uv = 'uv'` and skip the first block.

```powershell
# Bootstrap uv with an existing Python interpreter.
$tools = Join-Path $env:TEMP 'astroverse-uv'
python -m pip install --target $tools uv
$uv = Join-Path $tools 'bin\uv.exe'
```

```powershell
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.runtime"
& $uv venv --managed-python --python 3.12 --seed .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import warp as wp; wp.init(); print(wp.get_devices()); from pxr import Usd; print(Usd.GetVersion())"
```

The original install used `pip install usd-core==26.11 warp-lang numpy`. We pinned the resolved versions in [requirements.txt](../requirements.txt). With Python 3.12 and the Windows launcher already installed, `py -3.12 -m venv .venv` also works. We left the system PATH and GPU driver unchanged.

Warp identified `cuda:0` as an RTX 5070 Ti with `sm_120`. Its startup log reported CUDA Toolkit 13.4 and Driver 13.2. The Windows display driver was 596.49. We ran a GPU kernel without installing a separate full CUDA Toolkit.

## 4. Install Isaac Sim 6.2.0 for Windows

Follow the [official download page](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/download.html) and [workstation instructions](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_workstation.html). Review the license and choose a fresh directory. After the user accepted the license during initial setup, we passed `OMNI_KIT_ACCEPT_EULA=YES` to the launch processes. The repository launcher does not accept terms automatically.

```powershell
$zip = Join-Path $env:TEMP 'isaac62.zip'
curl.exe -fL --retry 2 -o $zip https://downloads.isaacsim.nvidia.com/isaac-sim-standalone-6.2.0-windows-x86_64.zip
if ($LASTEXITCODE -ne 0) { throw 'Download failed' }
if ((Get-FileHash $zip -Algorithm MD5).Hash -ne '86dabd127e9e8c225c239b41a8e3909b') {
    throw 'Checksum mismatch'
}
if (Test-Path C:\isaacsim) { throw 'Installation directory already exists' }
New-Item -ItemType Directory C:\isaacsim
tar.exe -xf $zip -C C:\isaacsim
if ($LASTEXITCODE -ne 0) { throw 'Check extraction before continuing' }
```

The original archive contained 10,528,731,217 bytes. We compared its MD5 digest with the published value to detect transfer errors. Windows tar skipped one file with a Unicode name. To audit extraction, run this check from the project root while the ZIP is available.

```powershell
@'
import sys, zipfile
from pathlib import Path
root = Path("C:/isaacsim")
with zipfile.ZipFile(sys.argv[1]) as z:
    files = [f for f in z.infolist() if not f.is_dir()]
    bad = [f.filename for f in files if not (root / f.filename).is_file()
           or (root / f.filename).stat().st_size != f.file_size]
    print(len(files), len(bad))
    for name in bad:
        print(ascii(name))
'@ | .\.venv\Scripts\python.exe - $zip
```

We restored the single missing file with Python's `zipfile` module and compared its bytes with the archive. The second check returned `145135 0` for total files and missing or size-mismatched files. We did not hash every extracted file. We removed the temporary archive after verification.

```powershell
C:\isaacsim\post_install.bat
```

This machine lacked permission to create a symbolic link. We used a directory junction for the examples. Only create it if the link is missing and the target exists.

```powershell
$examples = 'C:\isaacsim\exts\isaacsim.examples.interactive\isaacsim\examples\interactive'
if ((Test-Path $examples) -and !(Test-Path C:\isaacsim\extension_examples)) {
    New-Item -ItemType Junction -Path C:\isaacsim\extension_examples -Target $examples
}
```

For a custom installation, set `$env:ISAACSIM_PATH` to the directory containing `python.bat`. If the window stops responding during startup, check the Kit log for continuing `Waiting for RtPso async group async compilation` messages. Shader preparation took over a minute on one run.

## 5. Explore the installation

| Path under `C:\isaacsim` | Contents |
| --- | --- |
| `apps\` and `config\` | Kit application definitions and settings |
| `exts\` and `extscache\` | Isaac Sim extensions and bundled dependencies |
| `extsDeprecated\` and `extsInternal\` | Deprecated and internal extensions |
| `kit\` and `python_packages\` | Kit runtime and Python packages |
| `standalone_examples\`, `tests\` and `tools\` | Standalone examples, tests and developer tools |
| `isaac-sim.compatibility_check.bat` | Separate compatibility checker, not run during initial setup |

Explore the source in [NVIDIA Warp](https://github.com/NVIDIA/warp), [OpenUSD](https://github.com/PixarAnimationStudios/OpenUSD), [Isaac Sim](https://github.com/isaac-sim/IsaacSim) and [Kit App Template](https://github.com/NVIDIA-Omniverse/kit-app-template). This setup used official binaries and packages.
