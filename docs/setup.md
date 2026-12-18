# Windows에서 Astroverse 구축하기

[처음으로](../README.md) · [실험 해설](gravity.md) · [최초 구축 일지](log/2026-12-17.md)

이미 구축한 PC에서는 아래 **실행** 단락만 따라가면 된다. 명령은 PowerShell 기준이다. 예시는 사용자별 경로를 일반화했다. 아래 버전과 결과는 2026-12-17에 확인한 구성이다.

## 실행

```powershell
Set-Location "$HOME\Documents\Astroverse"
.\launch.cmd Comparison
```

파란색 지구, 주황색 화성, 흰색 달이 왼쪽부터 보인다. 3초 주기로 반복 재생한다. 일시 정지한 뒤 60프레임을 보면 세 구의 높이 차이가 잘 보인다. 다음 명령은 하나씩 골라 실행한다.

| 목적 | 명령 |
| --- | --- |
| 달에서 직접 물리 실험 | `.\launch.cmd Moon` 또는 `.\launch.cmd` 후 Play |
| 두 장면만 생성 | `.\.venv\Scripts\python.exe gravity.py` |
| CPU 지정 | `.\.venv\Scripts\python.exe gravity.py --device cpu` |
| GPU 지정 | `.\.venv\Scripts\python.exe gravity.py --device cuda:0` |
| 단위 테스트 | `.\.venv\Scripts\python.exe -m unittest -v` |
| 달 장면까지 자동 검사 | `.\launch.cmd --check` |
| 기본 Isaac Sim 열기 | `C:\isaacsim\isaac-sim.bat` |

`launch.cmd`가 매번 두 장면을 덮어쓴다. 직접 수정한 장면은 다른 이름으로 저장한다. 이미 만든 파일을 열려면 Isaac Sim의 File → Open에서 `out\Comparison.usda` 또는 `out\Moon.usda`를 선택하고 카메라를 `/World/Overview`로 맞춘다.

## 1. 장비와 도구 확인

```powershell
nvidia-smi
nvidia-smi --query-gpu=name,memory.total,memory.free,driver_version --format=csv
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,BuildNumber,TotalVisibleMemorySize,FreePhysicalMemory
Get-PhysicalDisk
Get-Volume
Get-Command git,gh,uv,py,python -ErrorAction SilentlyContinue
```

| 항목 | 최초 확인값 |
| --- | --- |
| Windows | Windows 11 Home x64, 빌드 26300 |
| CPU | Ryzen 7 9800X3D, 물리 8코어, 논리 16개 |
| RAM | 32 GB |
| GPU | GeForce RTX 5070 Ti, VRAM 16,303 MiB 중 당시 12,674 MiB 여유 |
| 드라이버 | 596.49 |
| 저장장치 | 2 TB NVMe SSD, C 드라이브 약 778 GiB 여유 |

로컬 RTX 환경을 활용하려고 Windows를 선택했다. [Isaac Sim 요구 사양](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/requirements.html)과 대조한 뒤 실제 구동으로 확인했다. 당시 RAM과 VRAM은 최소 용량 수준이었다. 대규모 장면이나 학습 성능은 측정하지 않았다.

## 2. Git 저장소

기존 프로젝트를 새 PC로 가져오는 명령이다.

```powershell
Set-Location "$HOME\Documents"
git clone https://github.com/mchoi8739/Astroverse.git
Set-Location Astroverse
git status --short --branch
```

아래는 첫날 공개 저장소를 만들 때의 이력이다. 기존 리포에서는 반복하지 않는다. Git 작성자 이메일은 프로젝트 범위에서 GitHub noreply 주소로 지정했다.

```powershell
gh auth status
gh api user --jq .login
gh repo create mchoi8739/Astroverse --public
git init -b main "$HOME\Documents\Astroverse"
Set-Location "$HOME\Documents\Astroverse"
git remote add origin https://github.com/mchoi8739/Astroverse.git
```

## 3. Python을 두 환경으로 분리

| | 생성기 | 뷰어 |
| --- | --- | --- |
| 진입점 | `.venv\Scripts\python.exe` | `C:\isaacsim\python.bat` |
| 런타임 | CPython 3.12.16 | Isaac Sim 내장 CPython 3.12 |
| Warp | 1.20.1 | 1.17.0 |
| USD | usd-core 26.11 | Isaac Sim 내장 USD |
| 용도 | NumPy 2.5.5, GPU 계산, USD 작성 | Kit, PhysX, RTX, UI |

두 프로세스는 USD 파일을 주고받는다. 생성기의 패키지를 Isaac Sim 내장 Python에 설치하면 의존성 충돌이 생길 수 있다. 가상환경을 활성화하지 않은 PowerShell에서 각 실행 파일을 명시한다.

처음에는 Windows의 `python.exe`가 실행 가능한 개발용 Python으로 연결되지 않았다. 사용 가능한 별도 Python의 pip로 [uv](https://github.com/astral-sh/uv)를 임시 작업 폴더에 받아 사용했다. 아래는 같은 방법을 일반화한 예다. uv가 이미 PATH에 있으면 `$uv = 'uv'`로 대체한다.

```powershell
# 실행 가능한 기존 Python이 있을 때만 사용하는 준비 단계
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

처음 설치할 때는 `pip install usd-core==26.11 warp-lang numpy`로 받은 뒤 [requirements.txt](../requirements.txt)에 실제 버전을 고정했다. Python 3.12와 `py`가 이미 있다면 `py -3.12 -m venv .venv`도 가능하다. 시스템 PATH와 GPU 드라이버는 변경하지 않았다.

생성기에서 Warp가 `cuda:0`, RTX 5070 Ti, `sm_120`을 인식했다. 시작 로그의 CUDA Toolkit 13.4와 Driver 13.2는 Warp가 보고한 CUDA 정보다. Windows 디스플레이 드라이버 버전은 596.49다. 별도 CUDA Toolkit 전체 설치 없이 GPU 커널을 실행했다.

## 4. Isaac Sim 6.2.0 Windows Standalone

[공식 다운로드](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/download.html)와 [워크스테이션 설치 절차](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_workstation.html)를 기준으로 했다. 라이선스를 확인하고 새 설치 경로에서 진행한다. 최초 설치 당시 사용자가 동의했고 테스트 프로세스에만 `OMNI_KIT_ACCEPT_EULA=YES`를 전달했다. 리포의 실행 스크립트는 자동 동의하지 않는다.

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

원본 크기는 10,528,731,217바이트였다. 공식 MD5로 전송 오류를 확인했다. 최초 설치에서는 tar가 유니코드 파일명 하나를 건너뛰었다. 원본 ZIP과 대조할 때는 프로젝트 루트에서 아래처럼 검사할 수 있다.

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

해당 파일만 Python `zipfile`로 복구하고 원본 바이트와 비교했다. 전체 파일의 존재 여부와 크기 재검사 결과는 `145135 0`이었다. 모든 파일을 개별 해싱한 것은 아니다. 검증 후 임시 ZIP을 삭제했다.

```powershell
C:\isaacsim\post_install.bat
```

이 PC에서는 심볼릭 링크 생성 권한이 없어 예제 폴더에 다음 Junction을 사용했다. 기존 연결이 없고 대상이 존재할 때만 적용한다.

```powershell
$examples = 'C:\isaacsim\exts\isaacsim.examples.interactive\isaacsim\examples\interactive'
if ((Test-Path $examples) -and !(Test-Path C:\isaacsim\extension_examples)) {
    New-Item -ItemType Junction -Path C:\isaacsim\extension_examples -Target $examples
}
```

다른 설치 위치에서는 `$env:ISAACSIM_PATH`를 `python.bat`이 있는 폴더로 지정한다. 첫 실행 중 창이 잠시 응답하지 않으면 Kit 로그에서 `Waiting for RtPso async group async compilation`이 계속 갱신되는지 확인한다. 이 PC에서도 셰이더 준비에 1분 이상 걸린 실행이 있었다.

## 5. 설치 폴더에서 구현 찾아보기

| `C:\isaacsim` 아래 경로 | 살펴볼 내용 |
| --- | --- |
| `apps\`, `config\` | Kit 앱 구성, 설정 |
| `exts\`, `extscache\` | Isaac Sim Extension과 함께 배포된 의존성 |
| `extsDeprecated\`, `extsInternal\` | 사용 중단 대상과 내부 Extension |
| `kit\`, `python_packages\` | Kit 런타임과 Python 패키지 |
| `standalone_examples\`, `tests\`, `tools\` | 독립 실행 예제, 테스트, 도구 |
| `isaac-sim.compatibility_check.bat` | 별도 호환성 검사기. 최초 구축에서는 미실행 |

[NVIDIA Warp](https://github.com/NVIDIA/warp), [OpenUSD](https://github.com/PixarAnimationStudios/OpenUSD), [Isaac Sim](https://github.com/isaac-sim/IsaacSim), [Kit App Template](https://github.com/NVIDIA-Omniverse/kit-app-template)은 소스 탐색을 위한 출발점이다. 이번에는 공식 바이너리와 패키지만 사용했다.
