"""P10-SR concept sizing. SI units except where indicated. No Isaac Sim required."""
from math import ceil, cos, pi, radians, sin
from pathlib import Path

G = 1.62
RADIUS = 0.24
SPEED = 0.20  # chassis m/s
SLIP = 0.20  # 1 - v/(r*omega)
ACCEL = 0.06
RATIO, EFF = 126, 0.60
MOTOR, GEAR = 0.325, 0.460  # kg
KT, I0, RESISTANCE, KV = 0.0273, 0.164, 0.331, 350
ROTOR_J, GEAR_J = 72.8e-7, 14e-7  # kg m^2, input side
MOTOR_LIMIT = 0.112  # N m, catalog nominal
AL = 2700  # kg/m^3
MASS_RESERVE = 0.20
TORQUE_FACTOR = 1.5
PAYLOAD = 1.0
REACH = 0.65
DIG_FORCE = 20.0
FINAL_RATIO, FINAL_EFF = 5, 0.85
ARM_LINK = AL * 0.65 * (0.04**2 - 0.036**2)
SCOOP = AL * 0.055 * 0.002 + 0.15
WRIST = MOTOR + GEAR + 0.18
CELLS_SERIES = 7
CELL_WH = 15.5
CELL_KG = 0.070
USABLE = 0.8 * 0.8
TRAVEL_H, SAMPLE_H, MISSION_H = 0.50, 0.75, 2.0
BASE_W = {"Compute": 15, "Cameras and navigation": 7, "Radio": 8,
          "Thermal control": 18, "Supervision and conversion": 5}
DRIVE_W, ARM_W = 45, 40  # pack-side incremental allowances
SAMPLE_DENSITY = 1.2  # kg/L, loose planning assumption
SCOOP_L, FILL = 0.15, 0.60
STATIONS = 3


def battery():
    energy = sum(BASE_W.values()) * MISSION_H + DRIVE_W * TRAVEL_H + ARM_W * SAMPLE_H
    required = energy * 1.2 / USABLE
    parallel = ceil(required / (CELLS_SERIES * CELL_WH))
    return energy, required, parallel


def parts():
    cells = CELLS_SERIES * battery()[2]
    # Each entry specifies a part, quantity, unit mass and basis.
    return [
        ("Frame", 1, AL * 7.5 * (0.03**2 - 0.026**2), "7.5 m of 30 mm square tube, 2 mm wall"),
        ("Deck and covers", 1, AL * 2.2 * 0.001, "2.2 m² of 1 mm sheet"),
        ("Brackets and fasteners", 1, 1.2, "Allocation"),
        ("Wheel drums", 4, AL * 2*pi*RADIUS * 0.18 * 0.0015, "1.5 mm skin, 180 mm wide"),
        ("Wheel webs", 4, AL * pi*RADIUS**2 * 0.002 * 0.4, "2 mm web, 40% solid area"),
        ("Hubs and cleats", 4, 0.45, "Rotating allocation"),
        ("Wheel motors", 4, MOTOR, "DCX 32 L reference"),
        ("Wheel reducers", 4, GEAR, "GP 42 C reference"),
        ("Bearing blocks, mounts and brakes", 4, 0.55, "Allocation"),
        ("Battery cells", cells, CELL_KG, "P45B maximum cell mass"),
        ("Battery housing, BMS and busbars", 1, 0.65, "Allocation"),
        ("Power distribution and drives", 1, 1.25, "Allocation for six drives and converters"),
        ("Harness and connectors", 1, 1.0, "Allocation"),
        ("Computer and avionics", 1, 1.30, "Allocation"),
        ("Mast, stereo cameras and IMU", 1, 1.10, "Allocation"),
        ("Communications", 1, 0.65, "Allocation"),
        ("Insulation, heaters and dust covers", 1, 1.80, "Allocation"),
        ("Arm link", 1, ARM_LINK, "650 mm of 40 mm square tube, 2 mm wall"),
        ("Scoop and cutting edge", 1, SCOOP, "0.055 m² of 2 mm sheet plus 150 g edge"),
        ("Shoulder and wrist motors", 2, MOTOR, "Same reference motor as wheels"),
        ("Shoulder and wrist reducers", 2, GEAR, "Same reference reducer as wheels"),
        ("Wrist bracket", 1, 0.18, "Allocation"),
        ("Shoulder structure and final drive", 1, 1.1, f"Allocation including {FINAL_RATIO}:1 final stage"),
        ("Sample bins with closures", 3, 0.25, "0.5 L each, allocation"),
        ("Bin selector, seals and latch", 1, 0.65, "Allocation"),
    ]


def masses():
    dry = sum(q*m for _, q, m, _ in parts())
    return dry, dry + PAYLOAD, dry * (1 + MASS_RESERVE) + PAYLOAD


def drive(mass, grade=10, crr=0.12, mu=0.55, accel=ACCEL, slip=SLIP):
    """Straight uphill motion, equal torque sharing and constant longitudinal slip."""
    if mass <= 0 or not 0 <= slip < 1 or not 0 <= grade < 90 or min(crr, mu, accel) < 0:
        raise ValueError("Invalid terrain or motion parameters")
    a = radians(grade)
    normal = mass * G * cos(a)
    force = mass * (G * sin(a) + accel) + crr * normal
    wheel_mass = sum(m for name, _, m, _ in parts() if name in
                     ("Wheel drums", "Wheel webs", "Hubs and cleats"))
    omega = SPEED / (RADIUS * (1-slip))
    alpha = accel / (RADIUS * (1-slip))
    wheel = force * RADIUS / 4 + wheel_mass * RADIUS**2 * alpha
    motor = wheel / (RATIO * EFF) + (ROTOR_J + GEAR_J) * RATIO * alpha
    rpm = omega * 60 / (2*pi)
    current = motor / KT + I0
    voltage = rpm * RATIO / KV + current * RESISTANCE
    return dict(normal=normal, force=force, traction=mu*normal, mu_min=force/normal,
                wheel=wheel, motor=motor, rpm=rpm, amp=current, volt=voltage,
                watts=4 * current * voltage / 0.90, power=wheel*omega)


def sampler(force=DIG_FORCE):
    # Worst aligned moments about each joint. A 0.10 m tool extends beyond the wrist.
    tool = SCOOP + 0.25
    shoulder = force * (REACH+0.10) + G * (
        ARM_LINK * REACH/2 + WRIST * REACH + tool * (REACH+0.10))
    wrist = (force + G*tool) * 0.10
    return shoulder, wrist


def arm_drive(joint_nm, degrees_s, reduction=1):
    efficiency = FINAL_EFF if reduction > 1 else 1
    gear_output = joint_nm * TORQUE_FACTOR / (reduction * efficiency)
    motor = gear_output / (RATIO * EFF)
    rpm = degrees_s / 6 * RATIO * reduction
    amp = motor / KT + I0
    return motor, gear_output, rpm, amp, (rpm / KV + amp * RESISTANCE) * amp / 0.90


def report():
    dry, loaded, design = masses()
    energy, required, parallel = battery()
    capacity = parallel * CELLS_SERIES * CELL_WH
    d = drive(design)
    climb = drive(design, accel=0)
    shoulder, wrist = sampler()
    arm = arm_drive(shoulder, 10, FINAL_RATIO)
    curl = arm_drive(wrist, 20)
    four = arm_drive(shoulder, 10, 4)
    hard = arm_drive(sampler(30)[0], 10, FINAL_RATIO)
    dry_sum = sum(q*m for _, q, m, basis in parts() if "Allocation" in basis)
    lines = [
        "# P10-SR · Calculated budgets",
        "",
        "Generated by [sizing.py](sizing.py). Read the [mission assumptions](mission.md) before using these estimates.",
        "",
        "## Mass breakdown",
        "",
        "| Part | Qty | Each (kg) | Total (kg) | Basis |",
        "| --- | ---: | ---: | ---: | --- |",
    ]
    for name, q, kg, basis in parts():
        lines.append(f"| {name} | {q} | {kg:.3f} | {q*kg:.3f} | {basis} |")
    lines.extend([
        "",
        f"Dry estimate **{dry:.2f} kg**. With 1 kg payload **{loaded:.2f} kg**. "
        f"Adding {dry*MASS_RESERVE:.2f} kg dry mass growth gives **{design:.2f} kg** for sizing "
        f"({design*G:.2f} N on the Moon). Totals use unrounded values.",
        f"Explicit allocation rows account for {dry_sum:.2f} kg. Several mixed rows also contain allowances.",
        "",
        "## Straight uphill drive",
        "",
        "| Case | Grade | Crr | μ | Required N | Available N | Min μ | N·m/wheel | Traction |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ])
    for case, grade, crr, mu in [("Level", 0, .12, .55), ("Design", 10, .12, .55),
                                  ("Steeper", 15, .12, .55), ("Loose", 10, .22, .35)]:
        v = drive(design, grade, crr, mu)
        result = "Pass" if v["traction"] >= v["force"] else "Fail"
        lines.append(f"| {case} | {grade}° | {crr} | {mu} | {v['force']:.2f} | "
                     f"{v['traction']:.2f} | {v['mu_min']:.3f} | {v['wheel']:.3f} | {result} |")
    lines.extend([
        "",
        f"At {SPEED} m/s and {SLIP:.0%} slip the wheels turn at {d['rpm']:.2f} rpm "
        f"({d['rpm']*6:.2f}°/s) and each motor turns at {d['rpm']*RATIO:.0f} rpm.",
        "",
        "| Per wheel or motor | Steady 10° climb | Accelerating at 0.06 m/s² | Sizing target (1.5× accelerating torque) |",
        "| --- | ---: | ---: | ---: |",
        f"| Wheel torque (N·m) | {climb['wheel']:.3f} | {d['wheel']:.3f} | {d['wheel']*TORQUE_FACTOR:.3f} |",
        f"| Motor torque (mN·m) | {1000*climb['motor']:.2f} | {1000*d['motor']:.2f} | {1000*d['motor']*TORQUE_FACTOR:.2f} |",
        f"| Motor current (A) | {climb['amp']:.2f} | {d['amp']:.2f} | {d['motor']*TORQUE_FACTOR/KT+I0:.2f} |",
        f"| Wheel power (W) | {climb['power']:.2f} | {d['power']:.2f} | {d['power']*TORQUE_FACTOR:.2f} |",
        "",
        f"Approximate accelerating operating point per motor **{d['volt']:.2f} V**. "
        f"Estimated pack draw for four drives **{d['watts']:.1f} W**. "
        f"At equal normal loads the design terrain limits useful rim torque to "
        f"{d['traction']*RADIUS/4:.2f} N·m per wheel before slip.",
        "",
        "## Sampling checks",
        "",
        f"One scoop holds about {SCOOP_L*FILL*SAMPLE_DENSITY*1000:.0f} g of loose soil. "
        f"Budget {ceil(0.2/(SCOOP_L*FILL*SAMPLE_DENSITY))} soil passes per station plus rock collection. "
        f"At {STATIONS} stations, two nominal passes and 50 g of chips per site yield "
        f"{STATIONS*(2*SCOOP_L*FILL*SAMPLE_DENSITY+0.05):.3f} kg.",
        "",
        "| Joint | Static N·m | Factored N·m | Gear output N·m before final stage | Motor mN·m | Motor rpm | Motor A |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| Shoulder, 10°/s | {shoulder:.2f} | {shoulder*TORQUE_FACTOR:.2f} | {arm[1]:.2f} | {arm[0]*1000:.1f} | {arm[2]:.0f} | {arm[3]:.2f} |",
        f"| Wrist, 20°/s | {wrist:.2f} | {wrist*TORQUE_FACTOR:.2f} | {curl[1]:.2f} | {curl[0]*1000:.1f} | {curl[2]:.0f} | {curl[3]:.2f} |",
        "",
        f"At a 20 N cut a 4:1 shoulder stage needs {four[0]/MOTOR_LIMIT:.1%} of nominal motor torque. "
        f"The selected {FINAL_RATIO}:1 needs {arm[0]/MOTOR_LIMIT:.1%}. Estimated simultaneous arm input "
        f"is {arm[4]+curl[4]:.1f} W at these factored operating points. "
        f"A 30 N cut would need {hard[0]*1000:.1f} mN·m at the shoulder motor with margin "
        f"versus the {MOTOR_LIMIT*1000:.0f} mN·m reference rating.",
        "",
        f"Level, empty vehicle, horizontal reaction only. Braked traction at μ = 0.55 is "
        f"{0.55*dry*G:.2f} N versus a {DIG_FORCE:.0f} N cut. At μ = 0.35 it is {0.35*dry*G:.2f} N. "
        f"Equal-load wheel holding torque for the cut is {DIG_FORCE*RADIUS/4:.2f} N·m per brake. "
        f"Allow {DIG_FORCE*RADIUS/4*TORQUE_FACTOR:.2f} N·m with margin.",
        "",
        "## Time and battery",
        "",
        f"240 m at {SPEED} m/s takes {240/SPEED/60:.0f} min. "
        f"Travel allocation {TRAVEL_H*60:.0f} min, sampling {SAMPLE_H*60:.0f} min, "
        f"other operations and contingency {(MISSION_H-TRAVEL_H-SAMPLE_H)*60:.0f} min.",
        "",
        "| Pack-side load | W | Hours | Wh |",
        "| --- | ---: | ---: | ---: |",
    ])
    for name, watts, hours in ([(k, v, MISSION_H) for k, v in BASE_W.items()] +
                               [("Drive", DRIVE_W, TRAVEL_H), ("Sampling", ARM_W, SAMPLE_H)]):
        lines.append(f"| {name} | {watts} | {hours} | {watts*hours:.1f} |")
    lines.extend([
        "",
        f"Estimated use {energy:.1f} Wh, with 20% reserve {energy*1.2:.1f} Wh. "
        f"Required nominal capacity **{required:.1f} Wh**. Reference arrangement "
        f"**{CELLS_SERIES}S{parallel}P**, {CELLS_SERIES*3.6:.1f} V nominal, "
        f"{capacity:.1f} Wh at minimum cell energy, {capacity*USABLE:.1f} Wh usable. "
        f"Remaining usable energy above the reserved load is {capacity*USABLE-energy*1.2:.1f} Wh.",
    ])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    path = Path(__file__).with_name("budgets.md")
    path.write_text(report(), encoding="utf-8")
    print("Wrote", path.name)
