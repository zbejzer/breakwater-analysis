# Theory and methodology: analysis package

Audience: someone who needs to understand **what** is computed and **why**, to judge whether the method is sound. Implementation structure is in `architecture_analyze_breakwater.md`; output organisation is in `output.md`.

## 1. The measurement problem

Two concrete fragments of a breakwater lie side by side with a gap between them. Waves make them move relative to each other, by about a millimetre to a centimetre. A person stands on one fragment (the **reference**) and films downwards by hand; the other fragment is the **moving** one. Both may move in absolute terms; only their **relative in-plane movement** matters.

Because the phone is hand-held, every frame has a slightly different camera position, tilt, roll and height. The camera motion is usually larger than the quantity being measured, so it has to be removed first.

Scene assumptions:
1. The tracked points on both fragments lie (approximately) in **one horizontal plane**.
2. The movement of interest is **in that plane** (horizontal). Vertical movement is not measured.
3. The reference points belong to a single rigid body; so do the moving points.
4. The camera is a pinhole-like camera without strong lens distortion (the main lens, not the ultrawide).
5. The tape or other length reference lies in the same plane.

## 2. Conventions

- Image positions are complex numbers `z = x + i·y` in pixels with **y pointing down**.
- The **reference frame** (`base`) is the first frame on which all points are tracked. All frames are mapped into its pixel grid; the pixel-to-millimetre scale is measured there.
- **Gap angle** θ: the direction of the gap on screen, counter-clockwise from horizontal. The unit vector along the gap is `e_along = exp(−iθ)` (the minus sign comes from y pointing down). `e_across = i·e_along`, with its sign chosen to point from the reference points' centroid towards the moving points' centroid.
- A displacement `d` (complex, mm) has components `along = Re(conj(e_along)·d)` and `across = Re(conj(e_across)·d)`.
  - `across > 0`: the moving fragment moves away from the reference one (**gap opens**).
  - `along`: **sliding** parallel to the gap.
- **Rotation** is the angle of the unit complex number of the rigid fit; with y down, a positive value is clockwise on screen.
- All reported movements are **relative to the average position over the used frames**, because the waves are continuous and there is no true rest state.

## 3. Pipeline overview

1. Map every frame into the reference-frame plane using the reference points (camera correction).
2. Apply the same mapping to the moving points and fit a rigid movement (shift and rotation) of the moving fragment.
3. Leave out points that clearly disagree with the rest; weight the others by tracking quality.
4. Estimate the measurement uncertainty from reference points that were held out.
5. Split the movement into opening and sliding; compute total movement, rotation, spectrum, drift.

## 4. Step 1: camera correction

### 4.1 Why a homography

Two views of the same **plane** taken by a pinhole camera from any two poses are related by a **planar homography**: a 3×3 matrix `H` acting on homogeneous coordinates. In pixel coordinates,

```
(u, v) = ( (h11 x + h12 y + h13) / (h31 x + h32 y + h33),
           (h21 x + h22 y + h23) / (h31 x + h32 y + h33) )
```

It has 8 degrees of freedom (scale is arbitrary) and models shift, rotation, zoom (camera height) **and perspective** (tilt of the phone) exactly. Hand tilt matters: a tilt of θ radians shifts a point at image offset `x` (from the image centre) by roughly `θ·x²/f` beyond a plain shift, where `f` is the focal length in pixels. For `θ = 1°`, `x = 500 px` and `f ≈ 1500 px` this is of the order of 3 px, or several tenths of a millimetre, which is the same size as the signal.

### 4.2 Estimating it

For each frame, the active reference points' positions on that frame (`src`) are matched to their positions on the reference frame (`dst`). The script uses the **normalised direct linear transform (DLT)**: normalise both point sets (centroid to the origin, mean distance √2), stack two linear equations per point

```
[x y 1  0 0 0  −u·x −u·y −u]
[0 0 0  x y 1  −v·x −v·y −v]
```

and take the right singular vector of the smallest singular value as the solution (least squares, algebraic error), then undo the normalisation. With 8 reference points the system has 16 equations for 8 unknowns, leaving redundancy that is used for validation.

The same `H` is then applied to **all** points of that frame, including the moving fragment's points. Reference points land (nearly) on their base positions; moving points land where they would be if the camera had not moved.

### 4.3 The alternative (`--method similarity`)

A similarity transform (shift, rotation, uniform zoom; 4 degrees of freedom) is fitted in closed form. It cannot model perspective, so hand tilt leaks into the result. It is kept for comparison.

### 4.4 What the correction cannot remove

- **Lens distortion** (strong with ultrawide lenses, especially at the frame edges).
- **Points not on the plane** (chipped edges, holes): they move differently from plane points when the camera moves.
- **Rolling shutter** (phone sensors read out row by row; fast hand motion skews the image).
- **Extrapolation error**: the fit is constrained only where the reference points are. The moving points are across the gap, outside their outline, so errors grow with distance from the reference points. This is why reference points should be placed along the gap edge and the uncertainty is tested there (§7).

## 5. Step 2: moving fragment as a rigid body

After correction, the moving points `S_k(t)` should move together as a rigid body. Their template positions `T_k` are those on the reference frame. For each frame the script finds the rotation `a` (complex, `|a| = 1`) and offset `b` that minimise the weighted squared distance

```
Σ_k w_k · | S_k − (a·T_k + b) |²
```

The solution (2-D weighted Procrustes) is:

```
S̄ = Σ w S / Σ w,   T̄ = Σ w T / Σ w
a = Σ w conj(T − T̄)(S − S̄)  /  | Σ w conj(T − T̄)(S − S̄) |
b = S̄ − a·T̄
```

The reported **movement of the fragment** is the displacement of its weighted template centroid `c`: `shift = a·c + b − c`. Using the centroid (rather than a single point) averages tracker noise over all points, and the translation of the centroid is almost insensitive to the points' spread; **rotation** is the angle of `a` and is much more sensitive to noise (error ∝ noise / spread), which is why it is reported but treated as secondary.

Frames with fewer than 6 usable moving points are skipped.

### 5.1 Weights

Tracker noise is not the same for all points. For each moving point the script estimates its noise from the **second difference** of its corrected position over three consecutive frames, `d2 = z(t+1) − 2 z(t) + z(t−1)`. Smooth motion cancels; white noise of standard deviation σ gives a standard deviation of `σ·√6`. Movement shared by all points (the real vibration, and common correction noise) is removed by subtracting the median `d2` across points. σ is then taken as `1.4826 · MAD / √6` (a robust estimate) pooled over both coordinates, floored at 0.02 px. Weights are `1/σ²`, **capped so that the best point counts at most 10× the worst**, then normalised.

Caveats: the estimate also contains noise from the camera correction that depends on the point's position (points far from the reference points get noisier); that is deliberate. It does **not** see slow, systematic errors such as a track sliding along an edge; exclusion (§6) is meant for those.

## 6. Step 3: automatic exclusion of points

A tracker can lose its target or slide along a crack, producing a point that disagrees with the rest. A bad point also drags the fit towards itself, so **every other point then looks worse as well**. Judging points by their own residual therefore masks the culprit. Instead, each point is tested by **leaving it out and seeing whether the rest fit better**.

Misfit of a group (reference points after the homography; moving points after the rigid fit):

```
σ̂ = sqrt( Σ_frames Σ_points |residual|²  /  Σ_frames (2N − dof) )
```

with `dof = 8` for the homography, `4` for the similarity, `3` for the rigid fit, and `N` the number of points. Dividing by the remaining degrees of freedom makes groups of different sizes comparable (an in-sample fit always looks better with fewer points). A point is excluded if:

- `σ̂(all) ≥ 0.5 px` (a group that already fits at sub-pixel level is left alone), and
- `σ̂(all) / σ̂(without that point) ≥ 1.3`,

at most twice per fragment, and never below 6 points. The decision is repeated after each removal. Every exclusion is listed with its reason in the report; `--keep-all` disables it and `--exclude` removes chosen points by hand.

Limits: the thresholds are heuristics tuned on simulated data. If two points are bad to a similar degree, removing either one improves the fit less than the ratio and neither may be excluded. Conversely, in a noisy group (misfit above 0.5 px) random variation could exceed the ratio and exclude a good point.

## 7. Step 4: measurement uncertainty from held-out points

The ideal check of the method is a point that is **not used** in the fit and **should not move**. With 8 reference points, the script holds out the 1–2 reference points that lie furthest towards the gap, fits the homography on the remaining reference points, and predicts the held-out ones. The deviation of the prediction from the base position, after removing its mean (consistent with everything being relative to the average), is the error of the method at the gap edge. It is reported as RMS error in the opening and sliding directions and a 95th percentile.

Interpretation and caveats:
- It is the error for a **single point**; the fragment's centre averages ≥ 6 moving points, so it is cautious if errors are independent, but errors from the camera model are correlated between points.
- It uses fewer points than the real correction (cautious again).
- It contains the tracking noise of the held-out points themselves.
- It tests the reference side of the gap only; it says nothing about slipping tracks on the moving fragment (see per-point residuals).
- If a movement's RMS is below twice its uncertainty the report warns that it is unreliable.

## 8. Step 5: derived quantities

- **Opening / sliding**: projections of the centre displacement on the gap axes (§2), minus their mean.
- **Total distance from average position**: `sqrt(sliding² + opening²)`; always positive, no direction.
- **Largest distance between any two positions**: maximum over all pairs of the (sliding, opening) points: the full extent of movement independent of the choice of zero (may include slow drift).
- **Peak-to-peak and RMS** per component (RMS is the standard deviation, since means are removed).
- **Slow drift**: slope of a straight-line fit times the duration, per component. Slow drift is the least certain component: it is what a slowly changing camera tilt or the extrapolation error produces, and it also inflates peak-to-peak.
- **Rotation**: degrees, relative to the average.

## 9. Step 6: spectrum

For opening and sliding:
1. Remove NaN frames; interpolate linearly onto a regular time grid at the median frame interval.
2. Subtract a straight-line trend.
3. Multiply by a Hann window (reduces leakage) and zero-pad to 8× the length (a smoother plotted curve; it does **not** improve the true resolution).
4. FFT; amplitude `A(f) = 2·|X(f)| / Σ w`, so a sinusoid of amplitude `a` shows a peak of height ≈ `a`.

Frequency resolution is `1/T` (T = clip duration; 0.04 Hz for 26 s). The **dominant period** is the highest peak among frequencies `≥ 2/T` (at least two cycles must fit in the clip; the grey band in the plot). Slower components are not interpretable from the clip. For wave periods of 5 s, a 26 s clip holds only about five cycles; longer clips (60 s or more) give a more reliable spectrum. Gaps filled by interpolation slightly distort the spectrum if they are long.

## 10. Error budget (what limits accuracy)

| source | typical size | handled by |
|---|---|---|
| Tracker jitter | 0.1–0.3 px (about 0.02–0.07 mm at 0.23 mm/px) | averaging over points, weighting |
| Pixel size | about 0.23 mm at the author's setup | sub-pixel tracking; large field of view hurts |
| Camera tilt/perspective | up to millimetres if ignored | homography |
| Extrapolation across the gap | grows with distance from reference points | placement near the gap, uncertainty test |
| Lens distortion | unknown | main lens, central part of the frame |
| Rolling shutter | unknown | not handled |
| Points off the plane | depends on the scene | choose points on the flat surface |
| Scale (px/cm) | tape reading error, tilt of the reference frame (≈ cos θ: 0.4% at 5°) | careful measurement on a level frame |
| Frame rate / timing | mostly negligible if constant | assumed constant, from the CSV |

## 11. What has and has not been validated

Validated only on **simulated** footage: a planar scene with known vibration, tracked through a pinhole camera with realistic hand tilt, height change, roll, dropouts and tracker noise (0.12 px). In those tests the homography recovered the movement to about 0.05 mm (sliding) and 0.09 mm (opening) RMS, the shift-rotation-zoom alternative was off by about 3 mm under the simulated tilt (which was deliberately strong), automatic exclusion recovered the accuracy lost to two bad points, and the weighting reduced the error by roughly 5–15%.

Not validated: real footage, real Blender output, lens distortion, rolling shutter, any non-planar scene, thresholds on real data. A good real-world test is to film two points on one rigid fragment by hand and verify that the method reports (almost) no relative movement.

## 12. Questions a reviewer should ask

- Is the homography direction correct (frame → reference frame), and is it applied to the right set of points?
- Are the degrees-of-freedom corrections in the misfit formulas right (8, 4, 3)?
- Is the weighted Procrustes solution right and numerically stable when the weights are very unequal?
- Are the sign conventions consistent between the text, the code and the plots?
- Is the claim "second difference / √6" valid after common-mode subtraction (which slightly reduces variance)?
- Does exclusion based on pooled misfit behave sensibly when only a few frames are usable?
- Are there statistical pitfalls in reporting peak-to-peak (sensitive to outliers and drift)?
