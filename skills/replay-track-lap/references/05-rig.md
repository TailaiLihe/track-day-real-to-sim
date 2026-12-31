# 05 · Four wheels, suspension proxies, vibration and Blender

[Chinese edition](05-rig.zh-CN.md)

## Prepare the models

Build or obtain models and save sources and terms. Verify length, wheelbase, track widths, tire width and diameter, hubs and steering pivots. Use 1 Blender unit = 1 meter. Correct axes and scale on the mesh and add unconstrained controller empties. Use these exact names. Initialize controller rotation at 0, scale at 1 and Parent Inverse at identity. Bake in a copy and preserve acquired assets.

```text
LapRoot                          World pose, origin on ground midway between axles
├─ Sprung                        Local body heave and roll
│  ├─ Body, fenders, wing and fixed front camera
│  └─ Handwheel                  Optional, wheel center, local X rotation
├─ Hub_FL                        Left front hub, local Z steering, attach caliper here
│  └─ Spin_FL                    Concentric, local Y spin, rim and rotor
├─ Hub_FR → Spin_FR
├─ Hub_RL → Spin_RL
└─ Hub_RR → Spin_RR
```

The example writes Euler XYZ keyframes on the controllers. For a tire with a baked flat patch, parent the outer form to Hub and rotate tread pattern and rim separately. Keep the flat spot on the ground. Set camber, toe and mirroring on child layers. For a tilted steering column adapt axes below Handwheel or use a transform driver. LapRoot custom channels light, brake, rpm, gear, gas, ax, ay, steer, counter and tire can drive instruments or emission. For scene lamps use a single-property driver targeting LapRoot `["light"]` to drive brake Emission Strength above the running light baseline. Check stepped state throughout motion blur. Only the demo creates its own lamp material.

## Connect two existing models

![Front wheel at the red-white boundary. The knuckle steers, the wheel spins and the body-mounted fender gives a fixed reference.](../assets/stills/f1612.jpg)

1. Keep the circuit copy as the main scene and preserve its world origin. Use File → Append and select Collection in the vehicle project to create a writable local copy. Hide unrelated lights, old cameras and old animation. Save a new project. Verify textures and links. If the car is one mesh, separate body, tires, rims, discs and calipers by part.
2. Align a parked car at the origin. Place axle centers at X=±L/2, left and right centers at Y=±W/2 and hub height R. Adjust contact offsets for actual geometry. Name the empties as shown. Clear rotation, scaling, constraints, drivers and prior actions from root, sprung and wheel rotation controls. Adapt imported axes and static rake on child meshes or a dedicated intermediate layer.
3. Build the hierarchy before entering local positions. In Python set `child.parent = parent` and `child.matrix_parent_inverse = Matrix.Identity(4)`. Set Hub to its center relative to LapRoot and Spin to (0,0,0). For correctly positioned geometry first save `M = mesh.matrix_world.copy()`, parent it, use identity inverse, update the dependency graph and set `mesh.matrix_world = M`. Avoid an extra Parent Inverse on controllers.
4. Put neutral steering geometry below Handwheel. Positive steering means left. With local +X forward and +Z up, the rim top must move from +Z toward +Y. Write **negative steering wheel angle** about X. Write **positive road wheel angle** around +Z. For a 70° left input at ratio 14, set the handwheel to −70° and both fronts to +5°. Test at rest to catch mirroring.
5. Turn Spin once. Tire and rotor rotate. The caliper stays on Hub and the body stays still. Press Sprung down slightly and verify wheels remain grounded. Rotate only LapRoot by 90°. Car, steering, hubs and front camera should turn together. Reset and save separately. If the front view is blocked, inspect opaque glass and cabin occlusion before moving the camera.

### Keep brake lights visible in both clay modes

Give brake lamps a dedicated local material. Bake as in chapter 01 and save a lighting test copy from `replay.blend`. Select LapRoot and find custom property `light`. Scrub through braking and verify a jump from 0 to 1 and back to 0 after release. If absent, inspect status, pressure units, thresholds and baking. Treat brightness as a switch and inspect viewport color and render material separately to avoid gradual ramps.

1. For Cycles use Principled BSDF emission strength in the lens material. Right-click the input, add a driver and set a single-property variable `brake_lamp` with object LapRoot and path `["light"]`. Try `5 * brake_lamp`. Add existing running light intensity where needed. Set emission color to red and tune for exposure.
2. For Workbench choose material color. Drive the red viewport channel with `0.12 + 0.78 * brake_lamp` and set green and blue to 0.003 and 0.002. Mark this material `keep` in the clay map. Make a separate copy if shared.
3. Render a released and a hard-braking frame from the same view in each renderer. For static lamps trace light, driver variable, slot and clay override in sequence. Both lamps should match light. Squeal may arrive later. The public fixture writes direct keyframes. Compare F0081/F0082 for on and F0118/F0119 for off in the [neighboring frames](../index.html#lampLab).

`lighting.lamp_plan` samples the most recent switch state at or before each output time. If F is the first new frame, put the CONSTANT key at F−0.5. With a centered shutter shorter than a frame each exposure then sees a single state. Keep continuous channel timestamps intact. Recompute boundaries after changing shutter offset, duration or frame rate. Inspect each lamp's emission at shutter subframes. See [chapter 10](10-reuse.md).

## Road proxies

Copy driveable surfaces into lightweight static meshes by use. Exclude signs, stands, trees, cars, bridge roofs and alpha masks. surfaces.json keys are evaluable Mesh object names in this scene. Values are [class, effective pitch between adjacent teeth in meters]. Split faces for different classes in one plane to avoid exact overlaps.

```json
{
  "RoadProxy": ["road", 0],
  "PaintedApron": ["flat", 0],
  "InsideCrown": ["crest", 0],
  "ExitStrip": ["teeth", 0.24],
  "LoudStrip": ["reference", 0.22]
}
```

Verify classes by site and footage per segment. reference denotes an evidenced loud sawtooth kerb. Measure tooth spacing independently of paint block length. Keep unstructured painted surfaces flat. Realize geometry node instances before checking the mesh. The Blender script builds a world BVH and searches vertically within search_m above and below the previous height for the highest eligible surface. Default 2 m. Initial start_z_m defaults to 0. On multilevel roads constrain segment and height continuity to avoid the upper deck. Cast only against physical surfaces and use them to ground the car independently of GPS altitude.

## Four contacts and body pose

1. At each t derive forward f and left l from ψ. Offset center p by ±L/2 and ±W/2 to obtain four projected points. Substitute measured offsets per wheel for differing track widths or axle positions. Read each height z_i and surface class.
2. Compute forward F by normalizing the sum of front points minus the sum of rear points. Set initial left to the sum of left points minus the sum of right points. U=normalize(F×L₀), L=U×F and R=[F,L,U]. Average the four heights for body datum. Approximate world hubs by contact plus U·R_static. Multiply displacements by Rᵀ for body space. On steep grades, update projections after pose changes and use individual contact normals.
3. The demo uses the four-point plane directly. For production at least separate bare road height from local kerb lift. The road sets slowly changing grade and bank. Individual rises drive hubs, suspension response and events. Driving a rigid body directly from four points can exaggerate impacts. Full vehicle dynamics requires independent spring, damping, anti-roll, tire stiffness and unsprung mass data.
4. Near edges, sample inner, middle and outer tread lines, then front, middle and rear along the patch. Record kerb coverage fraction and height range to distinguish a brush from full width. Sweep across times and intersect kerb triangles to recover thin tooth events. At 50 Hz and 50 m/s each step spans 1 m and can miss small teeth entirely. The example tests one point under each hub and cannot establish full tread coverage.
5. contacts.csv has four rows per time with t,wheel,kind,pitch_m,x,y,z,distance_m. These are modeled contacts. If the front and rear already have separate times, avoid delaying sound twice. A rough check for crossing the same transverse edge is an axle delay of L/v.

## Three sources of vibration

- Road height and slope. Each wheel has its own location and timing.
- Slow sprung response to turning, acceleration and braking. A left turn lifts the left side and braking lowers the nose. Approximate roll=Kφ·LP(ay) and pitch=Kθ·LP(ax). For second-order filtering specify natural frequency, damping and phase. Verify against the front-view horizon. Avoid adding dive twice from acceleration and brake pressure.
- High-frequency residuals. Subtract modeled road and slow body rates from calibrated angular rates, integrate over short windows and remove low-frequency drift. Remove gravity and slow trend from vertical acceleration. Convert to m/s², integrate to velocity, detrend, integrate again and detrend displacement. Inspect clipping frequency. The example cannot recover absolute suspension compression. Its rr/pr branch removes only slow G response. Subtract road rotation too on pronounced terrain.

### An extended production solve

Divide the rotation vector of consecutive base poses R_iᵀR_{i+1} by Δt for local angular rate. Transform IMU data to the camera basis and form residuals. Let q denote unknown small angles, D the first difference and M the difference operator from control grid to front-camera exposures. Minimize per axis

```text
‖Wg (Dq − ωres)‖² + ‖Wo (Mq − optical_res)‖²
                 + λ‖q‖² + μ‖D²q‖²
```

Wg reflects mounting and sensor noise. Vary Wo by inlier count, residuals and agreement between upper and lower regions. Optical flow constrains observable bands only. If upper and lower flow agree but one sensor axis jumps, check mount flex. If only the lower road moves suddenly, investigate parallax. λ suppresses drift and excessive μ erases impacts. Inspect a second on either side of each large peak and a quiet control. Avoid adding arbitrary continuous shake. Attach the onboard camera rigidly to Sprung. Exterior chase cameras may filter high frequencies to prevent counting camera and body shake twice.

## Ride height and splitter

Model static lowering separately from dynamic G response. Front and rear drops dF and dR lower the center by (dF+dR)/2 and add nose-down angle near atan((dF−dR)/L). Keep hub and tire world positions fixed. Move only sprung parts. Check the splitter edge, winglets and lowest underbody against pavement, kerbs and seams. Record minimum distance and time. For visual collision correction smooth only locally, retaining the raw curve and adjustment size. Label gaps below uncertainty as inconclusive. Avoid inventing scrape sounds or sparks.

## Subframes and readback

Key at f=1+t·fps and preserve fractional samples. Interpolate continuous scalars linearly. Step gears and states, with the half-frame lamp boundary above. Use continuous Euler rotations or same-hemisphere quaternions. Preserve unwrapped fast wheel spin. If using quaternions add substeps to prevent shortest-arc reversal. Review blur over the entire shutter. Reopen the project and inspect world transforms at start, middle, end, extrema and neighbors of cuts. A small readback error confirms agreement with the table. Compare the camera and real footage separately.
