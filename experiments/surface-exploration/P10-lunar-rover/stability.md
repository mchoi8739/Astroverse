# P10-SR · Battery and sample tray placement

[Calculated states and tensors](stability-results.md) · [Mass ledger](budgets.md) · [Mission](mission.md) · [Model](stability.py)

## Decision for the next simulation

Use the forward battery position and central indexed tray in the [results](stability-results.md) as a prototype for **bidirectional vertical tool reactions**. The controlling case is a 20 N upward reaction at first cut, which unloads the front wheels. The design trades downhill braking margin for resistance to rocking back during excavation. This decision depends on the sign and magnitude of the reaction. Without upward loads, the grid prefers an aft battery.

Do not rely on placement alone to sustain the 1.5× design load. The 30 N upward case tips in this model. Use 15 N upward as an initial simulation cutoff for the vertical component only, below the nominal threshold divided by 1.5. This is a provisional test setting. Verify actual wrench direction, tool geometry, braking, sliding, sinkage and dynamic transfer before choosing any operating limit. The original 20 N horizontal cutting assumption is a separate traction and arm sizing case.

## Geometry and loading

- Origin at ground level halfway between the axles on the longitudinal centreline. +X points forward, +Y left, +Z up. Wheel contact centres are at (±0.42, ±0.55, 0) m. Use point supports and a rigid, planar surface.
- Use all 25 mass ledger rows, excluding unallocated growth mass. The 20% reserve in the motor calculation has no known location. The assembled mass ranges from 39.227 kg dry to 40.227 kg fully loaded. The original 44 kg demonstration remains separate.
- The shoulder is at (0.59, 0, 0.68) m. A straight 0.65 m link carries a 0.10 m tool. The centre of the tool and its contents lies 65 mm beyond the wrist. The ideal tip reaches the ground at X = 0.9064 m. Model the wrist as straight during the sweep. The stowed arm points backward above the deck. The scoop curls for discharge, a separate clearance problem.
- Packaging is a proposed redesign. Symmetric outboard camera heads leave the arm plane free. The reference layout puts the pack aft and the tray near centre. Both layouts use the same mass and arm assumptions. The old mock-up solar panel has no dedicated mass in the sample-return ledger.
- A 220 × 140 × 110 mm pack encloses the 21 cells and housing. The equipment bay spans X = ±500 mm, Y = ±240 mm, Z = 320–525 mm. A 140 mm radius tray with a fixed centre height of 445 mm has three 44 mm radius bins at 80 mm pitch radius. Each inner cavity is approximately 40 mm in radius and 100 mm deep. The selector sits below the bins. Keep at least 20 mm between tray perimeter and pack. The nearest indexed opening must fall within 20 mm of the X coordinate of the folded wrist. The forward solution uses that full tolerance. Verify with a funnel mock-up.
- Search pack X on a 10 mm grid, Y on a 20 mm grid and Z at 380, 400, 420, 440, 450 and 460 mm. Search tray X on a 10 mm grid with Y fixed at zero. Reject overlaps and envelope violations. These are clearance screens only. Detailed routing, connector space, mounts, tool sweep and tolerances still require CAD checks.

## Mass properties

For each pose, reduce parts to distributed boxes, cylinders and thin wheel drums. Approximate the open wheel webs as disks with the ledger mass. The frame, wiring, insulation and covers are equivalent distributions. See `elements()` for all centres and dimensions. Loose contents are approximated by bottom-filled cylinders at 1.2 kg/L, including an equivalent volume for chips.

$$
c=\frac{\sum_i m_i p_i}{\sum_i m_i}, \quad d_i=p_i-c
$$
$$
I_c=\sum_i \left[R_i I_{i,local}R_i^T+m_i((d_i^T d_i)\mathbf{1}-d_i d_i^T)\right].
$$

The identity here is 3 × 3. Off-diagonal entries use the negative product-of-inertia convention. The [tensor tables](stability-results.md) describe the full assembly locked at each pose. Do not assign this whole-vehicle tensor to the hull of an articulated simulation with separate massive wheels or links. Dynamic joint torques require link-level inertias. See [Modern Robotics on rigid-body inertia](https://modernrobotics.northwestern.edu/nu-gm-book-resource/8-2-dynamics-of-a-single-rigid-body-part-1-of-2/).

## Stability and optimization

Let $g_n=g\cos\theta$ and let $q$ be the in-plane gravity vector minus vehicle acceleration. With a vertical reaction $F_z$ at a ground-level tool point $t$, total wheel normal force and the ground centre of pressure are

$$
N=mg_n-F_z,\qquad p=\frac{mg_n c_{xy}+mc_z q-F_z t_{xy}}{N}.
$$

A horizontal tool force applied exactly in the ground plane contributes no roll or pitch moment about that plane. It can still cause sliding or yaw. At height $h$ its moment contribution to the numerator would be $h F_{xy}$. This model excludes external couples and angular acceleration. The reported static gravity-only tip angles assume no slip and no support from the tool. See [NASA's rover tip-over analysis](https://ntrs.nasa.gov/citations/20220013310) for background.

For each edge with outward unit normal $u$ and origin-to-edge distance $b$, the signed restoring moment is $N(b-u^T p)$. A positive value means the resultant lies inside that edge. A zero value is the two-wheel pivot boundary. Four normal loads cannot be determined from force and moment equilibrium alone. Assume equal linear vertical stiffness and zero preload offsets. For a corner at $(s_xX,s_yY)$ with signs ±1,

$$
N_i=\frac{N}{4}(1+s_x p_x/X+s_y p_y/Y).
$$

A nonpositive corner load flags wheel lift. Recompute the contact set before interpreting any further reaction. Geometric tip boundaries are distinct from first wheel unloading.

The grid maximizes the minimum signed restoring moment over all four edges and the following 480 cases. It rejects any layout whose minimum estimated wheel load is nonpositive. Ties favour lower battery height, then higher minimum wheel load and smaller lateral pack offset. Height is a tie-break because a vertical cut on level ground depends only on horizontal mass distribution. The search uses exact first-moment updates for pack translations. The tests independently rebuild the selected and reference layouts to verify their scores.

- Stowed driving at ±10° along the track, with acceleration opposing downhill gravity by sign in the vehicle equation to give maximum transfer (magnitude 0.06 m/s²). Cross-slopes at ±10° without lateral acceleration.
- Level arm positions at ground contact, 0°, 45°, 90°, 135° and 180°. Only the ground pose receives additional vertical tool reactions of ±20 N. The sign envelope bounds roll and pitch effects for a 20 N force at a ground-level tip.
- Empty and full extremes for each bin in all three indexing positions. Include empty tool, a 250 g scoop before transfer and partial fills up to the total 1 kg limit. The table adds intermediate mission targets. Discrete poses do not establish a continuous swept-volume guarantee.

## Reproduce

Run from the repository root. The analysis rewrites only `stability-results.md`.

```powershell
$dir = "experiments/surface-exploration/P10-lunar-rover"
.\.venv\Scripts\python.exe -B "$dir/analyse_stability.py"
.\.venv\Scripts\python.exe -B -m unittest discover -s $dir -p "test_*.py" -v
```

The next validation should instrument normal loads on each wheel, apply the scoop wrench at its measured position, and compare initial wheel unloading to this calculation under slow changes. Repeat with movable samples and measured component properties before relying on the selected layout.
