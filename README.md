# Future Tech: Weapons & Tools

The mod uses no scripts, so it needs no `-loadScripts` launch option. It has its own block ids and sound bank, so it replaces none of the game's blocks.

Its folder, project and ids keep the mod's old name, L.A.S.E.R / LASER.

### What you need

You need Python 3, Blender 5.x (the forges were run with 5.3) and the Space Engineers 2 Mod SDK (Steam, Tools).

The tools find the SDK and Blender themselves. You can also point them there with `--sdk <folder>` or the `BLENDER` environment variable.

### What isn't in this repository

The forged models (`*.fbx` and their LODs), the block and ammo icons, the decal masks in `assets/paint` and the FMOD project in `sdkmod/LASER/Assets/Audio` are not here. They are made from Keen's own files (models, icons, textures, the SDK's sound template), which the forges and make scripts read from your Mod SDK.

Run the steps below in order and they are all made again. The definitions in `sdkmod` are here to read without building anything.

### The Future Tech Helper

The mod has no code, but two build steps do. `tools/Compiler/FutureTechHelper.dll` (source `Program.cs` beside it) compiles them with the C# compiler the game already ships, so you don't need the .NET SDK.

It builds `tools/SdkBuild`, which lets the Mod SDK's command-line builder skip the SDK's own leftover `.meta` files (otherwise it refuses any mod that uses the game's content). It also builds `tools/CheckValues`, which loads the built mod with the game's own code and lists numbers the game would quietly change. Neither goes into the mod.

`python tools/Compiler/rebuild.py` rebuilds the helper from its source. `lib/0Harmony.dll` (Harmony, MIT) is used by `tools/SdkBuild` only.

## Build steps

Run these from the repository's folder, in this order.

### Plasma Cannon, Ion Cannon, CIWS and the project

```powershell
blender --background --factory-startup --python tools/plasma/forge_plasma_cannon.py -- sdkmod/LASER/Assets/PlasmaCannon
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PlasmaCannon
blender --background --factory-startup --python tools/make_plasma.py -- assets/effects/LaserPlasma.png
blender --background --factory-startup --python tools/ion/forge_ion_cannon.py -- sdkmod/LASER/Assets/IonCannon
blender --background --factory-startup --python tools/gatling/forge_laser_gatling.py -- sdkmod/LASER/Assets/LaserGatling
python tools/make_project.py
blender --background --factory-startup --python tools/make_paint_maps.py
python tools/plasma/make_plasma_cannon.py
python tools/ion/make_ion_cannon.py
```

### Plasma Railgun and Plasma Artillery

```powershell
blender --background --factory-startup --python tools/railgun/forge_plasma_railgun.py -- sdkmod/LASER/Assets/PlasmaRailgun
python tools/railgun/make_plasma_railgun.py
blender --background --factory-startup --python tools/artillery/forge_plasma_artillery.py -- sdkmod/LASER/Assets/PlasmaArtillery
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PlasmaArtillery --stem PlasmaArtillery_Shell --nucleus 0.105 --ball 0.08
python tools/artillery/make_plasma_artillery.py
```

### Ship turrets

`<Mandelbrot_Set_Video_2.webm>` is the video named under Credits.

```powershell
blender --background --factory-startup --python tools/shipgun/make_mandelbrot_glow.py -- <Mandelbrot_Set_Video_2.webm>
blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/CruiserTurret --cruiser
blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/BattleshipTurret --battleship
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/CruiserTurret --stem CruiserTurret_Shell --nucleus 0.50 --ball 0.25 --glow MandelbrotShell --picture --levels 4,2,1
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/BattleshipTurret --stem BattleshipTurret_Shell --nucleus 0.75 --ball 0.38 --glow MandelbrotShell --picture --levels 4,2,1
blender --background --factory-startup --python tools/shipgun/forge_ship_turret.py -- sdkmod/LASER/Assets/SuperHeavyTurret --superheavy
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/SuperHeavyTurret --stem SuperHeavyTurret_Shell --nucleus 1.00 --ball 0.50 --glow MandelbrotShell --picture --levels 4,2,1
python tools/shipgun/make_ship_turrets.py
```

### Plasma Warhead

```powershell
blender --background --factory-startup --python tools/warhead/forge_plasma_warhead.py -- sdkmod/LASER/Assets/PlasmaWarhead
python tools/warhead/make_plasma_warhead.py
```

### Fixed guns

```powershell
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- plasma sdkmod/LASER/Assets/FixedPlasmaCannon
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- ion sdkmod/LASER/Assets/FixedIonCannon
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- rail sdkmod/LASER/Assets/FixedPlasmaRailgun
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- gatling sdkmod/LASER/Assets/FixedLaserGatling
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- plasma sdkmod/LASER/Assets/FixedPlasmaCannon5 --large
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- ion sdkmod/LASER/Assets/FixedIonCannon5 --large
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- rail sdkmod/LASER/Assets/FixedPlasmaRailgun5 --large
blender --background --factory-startup --python tools/fixed/forge_fixed_gun.py -- gatling sdkmod/LASER/Assets/FixedLaserGatling5 --large
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PhotonCell --stem PhotonCell_Round --glow PhotonGlow --nucleus 0.012 --ball 0.04 --stretch 4
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/LargeAmmo --stem LargePlasmaCell_Round --nucleus 0.084
python tools/gatling/make_laser_gatling.py
```

### Photon autocannons and cameras

```powershell
blender --background --factory-startup --python tools/autocannon/forge_photon_autocannon.py -- sdkmod/LASER/Assets/PhotonAutocannon
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/PhotonAutocannon --stem PhotonAutocannon_Orb --glow PhotonOrbGlow --nucleus 0.032 --ball 0.064
python tools/autocannon/make_photon_autocannon.py
blender --background --factory-startup --python tools/heavyautocannon/forge_heavy_autocannon.py -- sdkmod/LASER/Assets/HeavyAutocannon
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/HeavyAutocannon --stem HeavyAutocannon_Orb --glow PhotonOrbGlow --nucleus 0.08 --ball 0.16
python tools/heavyautocannon/make_heavy_autocannon.py
blender --background --factory-startup --python tools/cameraturret/forge_camera_turret.py -- sdkmod/LASER/Assets/CameraTurret
python tools/cameraturret/make_camera_turret.py
```

### Fixed heavy guns, artillery and their turrets

```powershell
blender --background --factory-startup --python tools/fixed/forge_fixed_heavy.py -- sdkmod/LASER/Assets/FixedHeavyAutocannon
blender --background --factory-startup --python tools/fixed/forge_fixed_heavy.py -- sdkmod/LASER/Assets/FixedPhotonAutocannon --photon
blender --background --factory-startup --python tools/fixed/forge_fixed_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/ArtilleryShell --stem ArtilleryShell_Round --glow ArtilleryShellGlow --nucleus 0.10 --ball 0.10 --stretch 2.5
blender --background --factory-startup --python tools/fixed/forge_small_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon5 --size 5
blender --background --factory-startup --python tools/fixed/forge_small_artillery.py -- sdkmod/LASER/Assets/FixedArtilleryCannon2 --size 2
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/ArtilleryShell105 --stem ArtilleryShell105_Round --glow ArtilleryShell105Glow --nucleus 0.07 --ball 0.07 --stretch 2.5
blender --background --factory-startup --python tools/plasma/forge_plasma_orb.py -- sdkmod/LASER/Assets/ArtilleryShell40 --stem ArtilleryShell40_Round --glow ArtilleryShell40Glow --nucleus 0.035 --ball 0.04 --stretch 2.5
blender --background --factory-startup --python tools/fixed/forge_hinge_artillery.py -- sdkmod/LASER/Assets/Artillery15 sdkmod/LASER/Assets/Artillery15Gun
python tools/fixed/make_fixed_guns.py
blender --background --factory-startup --python tools/fixed/forge_fixed_turret.py -- sdkmod/LASER/Assets/DualHeavyAutocannon
blender --background --factory-startup --python tools/fixed/forge_fixed_turret.py -- sdkmod/LASER/Assets/IFVPhotonAutocannon --photon
python tools/fixed/make_fixed_turrets.py
```

### Hand Plasma Cannon, RFHV Rifle, Tesla Coil Turret and Laser Cannon

```powershell
blender --background --factory-startup --python tools/handcannon/forge_hand_cannon.py -- sdkmod/LASER/Assets/HandPlasmaCannon
blender --background --factory-startup --python tools/handcannon/make_hand_clips.py -- sdkmod/LASER/Assets/HandPlasmaCannon/Animations
python tools/handcannon/make_hand_cannon.py
blender --background --factory-startup --python tools/tesla/forge_tesla_gun.py -- sdkmod/LASER/Assets/TeslaGun
python tools/tesla/tint_icons.py
blender --background --factory-startup --python tools/tesla/audio/make_zap.py -- assets/sounds
blender --background --factory-startup --python tools/tesla/audio/make_lorentz.py -- assets/sounds
blender --background --factory-startup --python tools/tesla/make_paint_maps.py
blender --background --factory-startup --python tools/tesla/coil/forge_tesla_coil.py -- sdkmod/LASER/Assets/TeslaCoil
python tools/tesla/coil/make_tesla_coil.py
blender --background --factory-startup --python tools/tesla/lorentz/forge_lorentz_cannon.py -- sdkmod/LASER/Assets/LorentzCannon
python tools/tesla/lorentz/make_lorentz_cannon.py
blender --background --factory-startup --python tools/tesla/lorentz/forge_small_laser_cannon.py -- sdkmod/LASER/Assets/LorentzCannonSmall
python tools/tesla/lorentz/make_small_laser_cannon.py
python tools/tesla/make_tesla_gun.py
```

### Laser drill and grinder

```powershell
blender --background --factory-startup --python tools/drill/forge_laser_drill.py -- sdkmod/LASER/Assets/LaserDrill
blender --background --factory-startup --python tools/grinder/forge_laser_grinder.py -- sdkmod/LASER/Assets/LaserGrinder
blender --background --factory-startup --python tools/handhold/make_hold_clips.py
python tools/drill/make_laser_drill.py
python tools/grinder/make_laser_grinder.py
python tools/handhold/make_holds.py
```

### Ship tools and Material Synthesizer

```powershell
blender --background --factory-startup --python tools/shipgrinder/forge_laser_ship_grinder.py -- sdkmod/LASER/Assets/LaserShipGrinder
python tools/shipgrinder/make_laser_ship_grinder.py
blender --background --factory-startup --python tools/shipwelder/forge_laser_ship_welder.py -- sdkmod/LASER/Assets/LaserShipWelder
python tools/shipwelder/make_laser_ship_welder.py
blender --background --factory-startup --python tools/synthesizer/forge_material_synthesizer.py -- sdkmod/LASER/Assets/MaterialSynthesizer
python tools/synthesizer/make_material_synthesizer.py
```

### Sounds

The sounds in `assets/sounds` are already finished. Run these only to remake them; `make_audio.py` at the end is always needed, since it builds the FMOD project.

```powershell
blender --background --factory-startup --python tools/audio/make_shot.py -- orb assets/sounds/plasma_orb.wav
blender --background --factory-startup --python tools/audio/cut_artillery.py -- assets/sounds/tk130_12to18.wav assets/sounds/artillery_shot.wav
blender --background --factory-startup --python tools/audio/cut_plasma.py -- assets/sounds/archer_33to37.wav assets/sounds/plasma_shot_archer.wav
blender --background --factory-startup --python tools/audio/make_shot.py -- photon assets/sounds/photon_shot.wav
blender --background --factory-startup --python tools/audio/make_shot.py -- photon_deep assets/sounds/photon_deep_shot.wav
blender --background --factory-startup --python tools/audio/cut_autocannon.py -- assets/sounds/strf90_5to10.wav assets/sounds/autocannon_shot.wav
blender --background --factory-startup --python tools/audio/cut_abrams.py -- assets/sounds/abrams_0to2.wav assets/sounds/heavy_autocannon_shot.wav
blender --background --factory-startup --python tools/audio/mix_photon_shot.py -- assets/sounds
blender --background --factory-startup --python tools/audio/mix_plasma_shot.py -- assets/sounds
blender --background --factory-startup --python tools/audio/mix_dual_shot.py -- assets/sounds
blender --background --factory-startup --python tools/audio/cut_howitzer.py -- assets/sounds/fa15_45to54.wav assets/sounds/howitzer_shot.wav
blender --background --factory-startup --python tools/audio/mix_ship_shot.py -- assets/sounds
blender --background --factory-startup --python tools/audio/mix_naval_shot.py -- assets/sounds
blender --background --factory-startup --python tools/audio/mix_laser_shot.py -- assets/sounds
blender --background --factory-startup --python tools/audio/cut_ciws.py -- assets/sounds
blender --background --factory-startup --python tools/audio/make_blast.py -- blast assets/sounds/plasma_blast.wav
blender --background --factory-startup --python tools/audio/make_blast.py -- hit assets/sounds/beam_hit.wav
blender --background --factory-startup --python tools/audio/make_hum.py -- assets/sounds/ion_hum.wav
blender --background --factory-startup --python tools/audio/make_ion_beam.py -- assets/sounds/ion_hum.wav assets/sounds/ion_cannon_beam.wav
blender --background --factory-startup --python tools/audio/make_atomize.py -- assets/sounds/atomize.wav
blender --background --factory-startup --python tools/audio/make_grind.py -- assets/sounds/laser_grind.wav
blender --background --factory-startup --python tools/audio/make_rail.py -- shot assets/sounds/rail_shot.wav
blender --background --factory-startup --python tools/audio/make_rail.py -- charge assets/sounds/rail_charge.wav
blender --background --factory-startup --python tools/audio/make_rail.py -- hit assets/sounds/rail_hit.wav
python tools/audio/make_audio.py
```

### Build the mod

```powershell
python tools/build_content.py sdkmod/LASER --publish release/LASER
```

`release/LASER` is the finished mod.

## Where things are set

Speeds, colours and fire rates are at the top of each make script.

The shots' look is in `tools/laserfx.py`, and the paintable glow is in `tools/paint.py`.

The drill's and grinder's holds are at the top of `tools/handhold/make_hold_clips.py`.

`tools/ftglobeflower.py` is the grinder's all-round oculus.

## Credits

### Sounds

The mod's sounds are its own, made by its tools from nothing, except a few real recordings (listed in `assets/sounds/CREDITS.txt`).

- The Photon Autocannon's shot: rounds cut from "Strf 90" by Jorchr (Wikimedia Commons, CC BY-SA 3.0), with the ARCHER shot mixed in under them, so those cuts are CC BY-SA 3.0 too.

- The plasma guns' shot: an ARCHER howitzer firing, from a U.S. Air Force video (Wikimedia Commons, public domain).

- The Plasma Artillery's shot: a 130 mm 53 TK coastal gun firing, from a U.S. Marine Corps video (Wikimedia Commons, public domain).

- The Cruiser Turret's shot (and half the Battleship Turret's, and a little of the Fixed Artillery Cannon's, which is mostly the Super-Heavy Turret's): a field artillery piece firing, from DVIDS video 984477 (Wikimedia Commons; its author and licence to confirm).

- The Heavy Photon Autocannon's shot: an M1A2 Abrams main gun firing, from a U.S. Army video (Wikimedia Commons, public domain). It is also blended into the plasma guns', the Dual Heavy's and the Laser Cannon's shots.

- The CIWS's firing: two C-RAM firings from U.S. Air Force and U.S. Army videos (Wikimedia Commons, public domain).

### Shapes and pictures

The Fixed Artillery Cannon follows photos of M198 and M777 howitzers (U.S. military photos on Wikimedia Commons, public domain), used only as a reference; its model is made by its own forge.

The Super-Heavy Turret's oculi and the ship turrets' shells show a frame of "Mandelbrot Set Video 2" by Aokoroko (Wikimedia Commons, CC0), turned into glow pictures (`assets/textures/mandelbrot_oculus.png`, `mandelbrot_shell.png`, `tools/shipgun/make_mandelbrot_glow.py`).

## Licence

MIT (`LICENSE`) for the mod's own code and content.

Space Engineers 2 and its Mod SDK belong to Keen Software House, and none of their files are here.

The recordings in `assets/sounds` keep their own licences (`assets/sounds/CREDITS.txt`), and `lib/0Harmony.dll` keeps Harmony's (MIT, `lib/0Harmony-LICENSE.txt`).
