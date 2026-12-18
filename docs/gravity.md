# 실험 01 · 4m 자유낙하

[실행 방법](setup.md) · [최초 측정 기록](log/2026-12-17.md) · [생성기](../gravity.py) · [뷰어](../viewer.py) · [테스트](../test_gravity.py)

**60프레임에서 멈춰 보자.** 왼쪽 지구의 공은 바닥에 닿아 있다. 가운데 화성의 공은 하단이 바닥에서 2.145m, 오른쪽 달은 3.19m 위에 있다. 동일한 1초 동안 세 물체가 이동한 거리가 서로 다르다.

## 계산 경로

```text
launch.cmd
  ├─ .venv / gravity.py
  │    ├─ Warp 커널 → 시간별 위치 → out/Comparison.usda
  │    └─ OpenUSD → 초기 상태와 물리 속성 → out/Moon.usda
  └─ Isaac Sim / python.bat viewer.py
       ├─ Kit → USD Stage → Overview 카메라 → RTX 뷰포트
       ├─ Comparison → Timeline에서 기록된 위치를 반복 재생
       └─ Moon → PhysX가 각 스텝의 위치와 접촉을 계산
```

| 관찰 | Comparison | Moon |
| --- | --- | --- |
| 위치 결정 | Warp로 미리 구한 해석해 | 초기 조건에서 시작하는 PhysX |
| 충돌 처리 | 하단 높이를 0으로 제한 | 강체와 바닥의 접촉 |
| 시간 이동 | 저장된 프레임을 선택 | 물리 상태를 다시 계산 |
| 중력 변경 | `BODIES` 수정 후 재생성 | 정지 상태에서 `/World/Physics`의 Gravity Magnitude 변경 후 Play |

## 해석해와 GPU 샘플링

반지름 $r=0.18$ m인 구의 **하단**이 지면에서 $h_0=4$ m에 있다. 중심은 4.18m에서 시작한다. 초기 속도는 0이고 중력은 일정하며 공기 저항을 무시한다. 지면에 닿으면 정지시키는 비교 장면에서

$$
h(t)=\max(0,h_0-\tfrac12gt^2),\qquad z(t)=h(t)+r,\qquad
t_{\mathrm{impact}}=\sqrt{2h_0/g}.
$$

| 천체 | g (m/s²) | 이론 착지 (s) | 첫 접지 프레임 | 해당 시각 (s) |
| --- | ---: | ---: | ---: | ---: |
| 지구 | 9.81 | 0.9030 | 55 | 0.9167 |
| 화성 | 3.71 | 1.4684 | 89 | 1.4833 |
| 달 | 1.62 | 2.2222 | 134 | 2.2333 |

0부터 180까지 양 끝을 포함한 181개 시점에 세 천체를 샘플링한다. 시간 간격은 1/60초다. 첫 접지 프레임은 이론 시각에 60을 곱하고 올림한 값이다. 표의 차이는 프레임 간격보다 작다.

[gravity.py](../gravity.py)의 `fall`은 한 스레드가 한 천체의 한 시점을 맡는다. `wp.launch`가 3 × 181개의 원소를 계산하고 `result.numpy()`로 CPU 쪽에 결과를 돌려준다. CUDA가 없으면 기본 실행은 CPU를 선택한다. 이 작은 문제의 목적은 CUDA 경로 검증이며 성능 우위는 측정하지 않았다.

```python
@wp.kernel
def fall(g: wp.array(dtype=float), height: float, fps: float,
         clearance: wp.array2d(dtype=float)):
    i, frame = wp.tid()
    t = float(frame) / fps
    clearance[i, frame] = wp.max(0.0, height - 0.5 * g[i] * t * t)
```

이 모델은 지표 부근의 균일장에 적합하다. 쌍성계나 성단을 다룰 때는 물체의 상대 위치와 질량으로 가속도를 갱신하는 모델과 시간 적분이 추가로 필요하다.

## OpenUSD에서 장면 읽기

Stage는 장면 전체이고 Prim은 경로로 찾을 수 있는 장면 요소다. 오른쪽 Stage 패널에서 Prim을 선택하고 Property에서 속성을 확인한다. `.usda`는 텍스트로 읽을 수 있는 USD 형식이다.

```text
/World
├─ Sky, Sun       돔 조명과 원거리 조명
├─ Overview       카메라
├─ Pad            바닥
├─ Earth, Mars    비교 장면에만 존재
├─ Moon           두 장면에 모두 존재
└─ Physics        생성기가 달 단독 장면에 작성하는 물리 설정
```

Kit이 실행 중에 추가 Prim을 만들 수도 있다. 좌표는 Z축이 위쪽이고 1단위가 1m다. 두 장면에서 `/World/Moon`의 `xformOp:translate`가 어떻게 다른지 비교하면 계산 경로가 보인다.

```python
UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
ball = UsdGeom.Sphere.Define(stage, "/World/Moon")
ball.CreateRadiusAttr(0.18)
ball.CreateDisplayColorAttr([(0.86, 0.9, 1.0)])
```

비교 장면에서는 `move = ball.AddTranslateOp()`로 변환을 만들고 `move.Set((x, 0, float(z) + RADIUS), frame)`으로 기록한다. 여기서 코드의 `z`는 하단 높이다. `stage.GetRootLayer().Export(str(path))`가 결과를 저장한다.

달 단독 장면에서는 구 중심의 초기 좌표를 (0, 0, 4.18)로 놓고 아래 속성을 작성한다.

```python
physics = UsdPhysics.Scene.Define(stage, "/World/Physics")
physics.CreateGravityDirectionAttr((0, 0, -1))
physics.CreateGravityMagnitudeAttr(1.62)
UsdPhysics.CollisionAPI.Apply(base.GetPrim())
UsdPhysics.CollisionAPI.Apply(ball.GetPrim())
UsdPhysics.RigidBodyAPI.Apply(ball.GetPrim())
UsdPhysics.MassAPI.Apply(ball.GetPrim()).CreateMassAttr(1.0)
```

바닥은 고정 충돌체, 구는 1kg 동적 강체다. 중력 크기를 바꿔 실험하려면 먼저 복사본을 저장한다. 자동 검사는 원래 달의 조건을 가정한다.

## Isaac Sim과 Kit 실행 흐름

[launch.cmd](../launch.cmd)는 폴더를 프로젝트 루트로 맞추고 생성기에 이어 Isaac Sim의 Python으로 [viewer.py](../viewer.py)를 실행한다. 뷰어는 자체 인수를 처리한 후 `sys.argv`에서 제거한다. Kit이 같은 인수를 다시 해석하는 것을 방지한다.

| 호출 | 역할 |
| --- | --- |
| `SimulationApp({"headless": args.check})` | Kit 초기화. 검사 모드에서는 창을 숨긴다 |
| `omni.usd.get_context().open_stage(str(path))` | 장면을 열고 초기 업데이트 후 카메라 확인 |
| `get_active_viewport()` | `omni.kit.viewport.utility`에서 뷰포트를 받아 카메라를 `/World/Overview`로 설정 |
| `omni.timeline.get_timeline_interface()` | 비교 장면에서 `set_looping(True)`와 `play()` 호출 |
| `while app.is_running()` | GUI가 열려 있는 동안 `app.update()` 반복 |
| `omni.physx.get_physx_interface()` | 화면 없는 달 검사에서 시뮬레이션을 직접 진행 |
| `app.close()` | 종료 시 Kit 정리 |

현재 사용한 구성은 Warp와 CUDA, OpenUSD, Kit, PhysX, RTX, Timeline이다. 사용자 정의 Kit UI, Isaac Lab, Replicator, ROS 2와 Nucleus를 이용하는 실험은 아직 구현하지 않았다.

## 검증과 오차 해석

```powershell
.\.venv\Scripts\python.exe gravity.py --device cuda:0
.\.venv\Scripts\python.exe -m unittest -v
C:\isaacsim\python.bat viewer.py --check
```

1. **GPU 확인** — `cuda:0`을 명시해 CPU 대체 실행과 구분한다. 생성기의 첫 접지 시각을 위 표와 비교한다.
2. **수치 검증** — `test_positions`는 CPU와 사용 가능한 CUDA의 각 결과를 NumPy 해석해와 비교한다. `np.testing.assert_allclose`의 `atol=1e-6`과 기본 상대 허용 오차를 사용한다.
3. **파일 검증** — `test_stages`는 임시 디렉터리에 장면을 쓴 뒤 다시 열어 달 강체와 중력, 각 구의 위치 샘플 181개와 최종 중심 높이 0.18m를 확인한다.
4. **동역학 검증** — `viewer.py --check`는 1/60초씩 150회 PhysX를 진행하고 변환을 갱신한다. 두 시점 모두 기대 중심 높이와의 차이가 0.08m 이내여야 한다.

```text
Moon step 60: z=3.3565 m
Moon step 150: z=0.1800 m
ASTROVERSE_PHYSICS_OK
```

1초의 해석해는 3.3700m다. 관측값이 0.0135m 낮은 이유를 가늠하기 위해 반암시적 오일러법으로 속도를 먼저 갱신한다고 가정해 보자. 일정한 중력에서 $n$스텝 뒤의 중심 높이는 접촉 전까지 다음과 같다.

$$
z_n=z_0-\frac{g\Delta t^2}{2}n(n+1),\qquad
z(n\Delta t)-z_n=\frac{g t \Delta t}{2}.
$$

$t=1$ s를 대입하면 $1.62/(2\times60)=0.0135$ m다. 수치는 일치하지만 엔진 내부 구현과 원인은 별도로 검증하지 않았다. 다음 검증에서는 스텝을 절반으로 줄여 같은 시각의 오차를 비교할 수 있다. 2.5초에는 이미 바닥에 닿아 있으므로 중심 높이는 반지름과 같다.

두 헤드리스 검사에서 물리 검사가 통과한 뒤 `Unexpected reference count of 2 for UsdStage` 경고가 남았다. 장면 해제와 반복 실행 시 영향은 추가 확인 대상이다. GUI에서는 비교 장면의 세 구, Overview 카메라, 재생 상태를 육안으로 확인했다.
