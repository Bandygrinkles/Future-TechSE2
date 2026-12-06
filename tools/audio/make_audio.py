#!/usr/bin/env python3
"""Writes the L.A.S.E.R mod's own sounds: an FMOD Studio project in the mod (sdkmod/LASER/Assets/Audio), the Mod SDK's
way, which the SDK's content builder compiles into the mod's sound bank when it builds the mod. In a bank of the mod's
own: the Plasma Cannon's and the Laser Gatling's shots (tools/audio/make_shot.py) and the Ion Cannon's hum
(tools/audio/make_hum.py).

How the Mod SDK does it (read from its own files): its editor makes a mod's FMOD project from a template
(GameData/Engine/Assets/Core/Audio/ProjectTemplate.fstemplate: a zipped FMOD Studio project whose one bank, "Mod", is a
master bank, and whose mixer is the game's own: its SFX, Music and UI buses have the game's ids, so a mod's sounds follow
the game's volume settings); an .fshash asset beside the project's folder names the project and its banks (as the game's
own Audio/FMODHash.fshash does); the content builder's FMOD processor (P_FMODHASH, VRage.ContentPipeline.Audio) builds the
banks with the SDK's own FMOD Studio command line (Editor/fmodcli/fmodstudiocl.exe) and lists their events, which the game
finds by their paths (event:/...) as it finds its own. Here, without FMOD Studio's own program: the template unpacked, its
bank given the mod's name and an id of its own (so it can't clash with another mod's made from the same template), each
sound an event made by a script the SDK's FMOD command line runs (3D, on the game's SFX bus, in the mod's bank).

    python tools/audio/make_audio.py [--sdk "<Space Engineers 2 - Mod SDK folder>"]

Then build the mod (tools/build_content.py): its builder compiles the bank. The events: event:/LASER/<name>.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import wave
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fttools import ROOT, Fail, find_sdk, meta, put, run_main, stable_id, tool_cache  # noqa: E402

BANK = "LASER"                        # the mod's bank (its .bank file's name)
PROJECT = "FMODProject"                # the FMOD Studio project's folder: this name exactly, as the game's own project's
#   (Vanilla/Assets/Audio/FMODProject): the SDK's project loader leaves a folder so named be (VRage.ContentPipeline: FMOD's
# own files in it have no metas, and publishing refused them in a folder of any other name)
FSPRO = "project.fspro"                # its project file (the template's own)
FOLDER = "LASER"                       # its events' folder: event:/LASER/<name>
TEMPLATE_BANK = "a0564dcf-f494-40b2-a991-049a147d1866"   # the template's bank (FmodTemplateConfiguration's SfxBankPath)
OUT = ROOT / "sdkmod" / "LASER" / "Assets" / "Audio"
# each sound: its event's name, its file (assets/sounds), how far it carries (m), how many may play at once (ALL: no limit;
# past it the newest silences the oldest, or, quiet=True, the farthest go silent until there's room: a loop stopped so would be
# started again by its turret's next shot and stop another's), its volume
# (dB); and, as needed: loop (it plays on, looping, until its event is stopped: a loop region over it), attack_ms
# and release_ms (an AHDSR on its event's volume: faded in as it starts, out as its event is stopped with fade-out allowed),
# silence (seconds: a silent file made here instead of one from assets/sounds), spatial (False: not placed in 3D),
# cooldown_ms (the least time between two of them starting: the shots between play none), priority (FMOD's, 0 lowest
# to 4 highest; 2 if not given: the game's own weapon shots and explosions are 3, its gatling shot, narration, music and
# turret idle hums 4. When more sounds play than FMOD has voices, the lower priorities go silent first: on a ship of
# 9,287 blocks the turrets' idle hums took them all, and the mod's sounds at 2 weren't heard, the user: "no
# sound was playing when i shot the turrets after placing fresh ones on a new grid I spawned")
ALL = 65
# (the user: "I can't hear any of the other games sound effects over any of our turrets after placing a lot of them
# down": every turret's sound heard at once, at the top priority, swamped the game's own. Now each is held to a few at once,
# the quietest going silent (as the game's gatling's: 4 or 5), at the game's weapons' priority (3). (the user: the
# turrets "overpower everything else"): each turret sound about 4 dB down, fewer at once, the orb's blast heard to 250 m (600)
FEW = 6
# How far each carries (the user: the ion turrets "sound louder than everything else in the game... still able
# to be heard clearly with the master volume slider down below 5"): the game's own fall off over their own reach (its
# turrets' fire 90 m, the rocket turret's shot 60, a rifle's 40, hits 20-30; explosions 2000), ours over 150 to 250 m: at
# 60 m the Ion's hum was 19 dB over a firing gatling (measured through the game's FMOD and mixer, the master volume does
# reach them). Turret fire now 90 m, as the game's
REACH = 90
# How loud (the user: ours "quieter than most other things in the game", "hard to hear while thrusters are firing"):
# as the game's own turrets, by loudness (BS.1770) of the loudest 400 ms at 10 m through the game's mixer (its Gatling -13.5,
# Interior -12.5, Rocket turret -10.7 LUFS; a ship's thrust at 5 m -14 to -18): fast fire -13.5, big single shots -12.5; the
# hand cannon at the ear 2 dB under the game's hand rocket launcher (-6); blasts at 30 m 3 dB under a rocket's explosion (-12).
# Measured with tools/audio/turret_loudness.py (each fired as the game fires it); over +10 dB partly on the event's master
PLASMA_SHOT = ["plasma_mix_shot.wav", "plasma_mix_shot2.wav", "plasma_mix_shot3.wav"] # the plasma guns' shot
#   (the user: "remix ... with the 3.5m photon auto cannon sound ... a mix between the two"): the ARCHER's and the Abrams' blended,
#   1.5 s (tools/audio/mix_plasma_shot.py)
ARCHER_SHOT = ["plasma_shot_archer.wav", "plasma_shot_archer2.wav", "plasma_shot_archer3.wav"] # their shot:
#   a real ARCHER howitzer's (tools/audio/cut_plasma.py, public domain); kept in the bank for later (PlasmaFireArcher, unused);
#   make_cannon.py's plasma_cannon_shot*.wav before
ARTILLERY_SHOT = ["artillery_shot.wav"] + [f"artillery_shot{k}.wav" for k in (2, 3, 4)]   # the Plasma Artillery's
SOUNDS = [
    # the Plasma Cannon's shot: the Laser Gatling's kind of discharge, much heavier, made by
    # tools/audio/make_shot.py, one each orb, one a second (its weapon's fire sound not looped: the game plays it once a shot
    # and never stops it, so each is heard to its end)
    # (the user: "flat and like its from a 90's pixel shooter", "crunchy and distorted"): fuller, in four takes, one
    # at random (in step, several through the game's SFX bus were squashed by its compressor: the crunch)
    # a cut of a downloaded cannon blast. (the user, with a tank firing in a video: "build
    # a new plasma cannon shot for them based on the sound of the real tank firing, which should sound more full", and no
    # downloaded sound to credit): a tank gun's report made by tools/audio/make_cannon.py, four takes, 2.6 s, banging at 0 s
    # (the cut banged 0.53 s in); unpitched (the user: like "a low floor-tom drum"): a blast, no sine
    # boom. The fixed plasma cannons play it too, the Hand Plasma Cannon its takes (HandPlasmaFire). the
    # artillery's blast with a shorter report, 2 dB quieter (the user: "a slightly quieter version with the shorter report"):
    # the full one is the Plasma Artillery's own (ArtilleryFire)
    dict(name="PlasmaFire", file=PLASMA_SHOT, max_distance=REACH,
         voices=FEW, quiet=True, volume=7.0, priority=3), # (since the mix: its takes' loudest 400 ms are 5.0 dB over
    #   the ARCHER's in the file (5.2), and its Abrams bass left it 1.8 dB(A) under them through the mixer at 10 m: +1.8, as
    #   loud (A) as before)
    # the ARCHER takes the plasma guns fired, kept for later (the user: "keep the old plasma cannon shot sound
    # in the mod assets for use later still"); nothing plays it
    dict(name="PlasmaFireArcher", file=ARCHER_SHOT, max_distance=REACH,
         voices=FEW, quiet=True, volume=10.2, priority=3), # (+13.5: the game's turrets' loudness; the made one's: -7, then -9, -6, -2 with its deep boost; 0 for the
    #   cut. The tank shot's loudest 400 ms is about 1.5 dB(A) over the cut's in the file: fuller, a little louder; +1 for the
    # unpitched one: as loud as the one before it through the game's mixer at 10 m; then -2 for the short one;
    # -2.3 more for the Leopard-measured roar: as loud (A) through the mixer at 10 m)
    # a real 130 mm coastal gun (tools/audio/cut_artillery.py, public domain; the user's pick)
    dict(name="ArtilleryFire", file=ARTILLERY_SHOT, max_distance=REACH, voices=FEW, quiet=True, volume=9.9, priority=3),
    # the ship guns' (the user): the Cruiser Turret's a real field artillery piece (tools/audio/cut_howitzer.py, levelled as
    # the artillery's cut); the Battleship Turret's that and the artillery's blended, 1 dB louder (tools/audio/mix_ship_shot.py), "so
    # the 10m and 15m turrets sound different from each other"; heard further than the 5 m guns'
    # (the user: "not enough kick/bass... remix using the current shot sound for it, along with the 5m dual-heavy
    # photon autocannon shot sound as well as the 3.5m autocannon sound"): those blended with the Dual Heavy's and the Abrams shot,
    # the low end lifted and a boom under it, as loud (A) as before (tools/audio/mix_naval_shot.py); the Super-Heavy its own, deeper
    dict(name="CruiserFire", file=["cruiser_shot.wav"] + [f"cruiser_shot{k}.wav" for k in (2, 3, 4)], max_distance=120, voices=FEW,
         quiet=True, volume=9.9, priority=3),
    dict(name="BattleshipFire", file=["battleship_heavy_shot.wav"] + [f"battleship_heavy_shot{k}.wav" for k in (2, 3, 4)], max_distance=150,
         voices=FEW, quiet=True, volume=9.9, priority=3),
    dict(name="SuperHeavyFire", file=["superheavy_shot.wav"] + [f"superheavy_shot{k}.wav" for k in (2, 3, 4)], max_distance=180,
         voices=FEW, quiet=True, volume=9.9, priority=3),   # (+8
    #: the game's turrets' loudness; +1 till
    #   the Leopard-measured roar; -0.3 for it; +1.9 for the real 130 mm: as loud (A) through the mixer at 10 m)
    # the Fixed Artillery Cannon's: the field artillery piece's report with the ARCHER howitzer's and a little of the
    # 130 mm, a little lower (tools/audio/mix_naval_shot.py artillery); heard as far as the Battleship's
    dict(name="ArtilleryCannonFire", file=["artillery_cannon_shot.wav"] + [f"artillery_cannon_shot{k}.wav" for k in (2, 3, 4)], max_distance=150,
         voices=FEW, quiet=True, volume=9.9, priority=3),
    # its 5 m and 2 m sizes' (night): its takes higher-pitched and a little quieter (mix_naval_shot.py artillery5,
    # artillery2), heard less far
    dict(name="ArtilleryCannon5Fire", file=["artillery_cannon5_shot.wav"] + [f"artillery_cannon5_shot{k}.wav" for k in (2, 3, 4)], max_distance=130,
         voices=FEW, quiet=True, volume=9.9, priority=3),
    dict(name="ArtilleryCannon2Fire", file=["artillery_cannon2_shot.wav"] + [f"artillery_cannon2_shot{k}.wav" for k in (2, 3, 4)], max_distance=110,
         voices=FEW, quiet=True, volume=9.9, priority=3),
    # its orb's explosion: the mod's own (tools/audio/make_blast.py). The game's own explosion sound it played
    # before is one the game keeps 31 of and never frees when an explosion plays it: after 31 orbs every explosion in the
    # game was silent
    # (smoother, four takes, as its shot's)
    dict(name="PlasmaBlast", file=["plasma_blast.wav"] + [f"plasma_blast{k}.wav" for k in (2, 3, 4)], max_distance=250, voices=4,
         quiet=True, volume=1.3, priority=3), # (-9 before: its bass as before; -8.5 till the +9.8)
    # where an ion pulse or a photon strikes: a short soft sizzle (tools/audio/make_blast.py), a few at most, not
    # more often than every 60 ms: the game's bullet impacts it played before, fifteen a second a turret, rang over everything
    dict(name="BeamHit", file="beam_hit.wav", max_distance=30, voices=3, quiet=True, volume=-7, cooldown_ms=60, priority=1),
    # the Ion Cannon's beam: a steady deep hum made by tools/audio/make_hum.py at the pitches of the free beam
    # sound before it, 4 s and exactly periodic; its weapon's looped fire sound (from its first shot, on while it fires,
    # faded out as it stops, reloads or runs dry). The 0.41 s cut of that sound before it swelled and dropped each time
    # round, its peaks clipped and its end was cut off (the user: "a bit of a snapping noise when the ion cannon loops near
    # the end"). Rendered through the game's own FMOD it peaks at 0.77. 6 dB down and five at most (the game's gatling loop's)
    #: as loud as a firing gatling near it (its RMS), quieter by ear (it's mostly bass)
    dict(name="IonBeam", file="ion_hum.wav", max_distance=REACH, voices=4, quiet=True, volume=-11, loop=True, attack_ms=120, release_ms=450,
         priority=3),   # (the hum alone: now the laser tools' while they run, as before)
    # the Ion Cannon's own: the hum with its overtones over it (tools/audio/make_ion_beam.py), heard over thrust
    # (the hum alone is all under 300 Hz, where thrust is loudest); a bit under the game's turrets (it's mostly bass). 1 dB down
    # and its rumble under 120 Hz cut 10 dB (the user: three firing "vibrates my headset and is louder
    # than everything else in the game")
    dict(name="IonCannonBeam", file="ion_cannon_beam.wav", max_distance=REACH, voices=3, quiet=True, volume=-6.5, loop=True, attack_ms=120,
         release_ms=450, priority=3),
    # the Hand Plasma Cannon's shot: the Plasma Cannon's takes (the user: "the same as the plasma cannon
    # turret", without its "high-pitches whirring noise": the charge's whine laid over it, hand_plasma_shot.wav by
    # make_hand_shot.py); its reload's sound is the game's rocket launcher's (the user: no "electric
    # charge sound when it reloads just when it fires"). Its own event: it plays at the player's ear, the turrets' far off
    # the Plasma Artillery's takes (the user: "the same shot noise that the 5m plasma artillery does"), as
    # loud at 1 m (BS.1770 momentary max, turret_loudness.py "Hand Plasma Cannon (1 m)") as the plasma takes were: -8.4 LUFS
    dict(name="HandPlasmaFire", file=ARTILLERY_SHOT, max_distance=REACH, voices=6, quiet=True, volume=8.2, priority=3),   # (+18.9
    #: near the game's hand rocket launcher; the
    #   shot as loud as in hand_plasma_shot.wav at -5.5, the whine gone: it was 2.5 dB(A) of its loudest 400 ms; -2 with the
    # short report; -2.3 more with the Leopard-measured roar)
    # the Plasma Railgun's (tools/audio/make_rail.py): its shot, once a slug; as it reloads (5 s, heard near it) its
    # capacitor charging up, rising slower (-12 was 13 dB(A) over the game's rocket block reloading, at 10 m;
    # for a while that day an artillery breech loaded with a new shell instead, set aside: RailLoad, rail_load.wav, -18); where
    # its slug strikes
    dict(name="RailFire", file="rail_shot.wav", max_distance=REACH, voices=FEW, quiet=True, volume=5.6, priority=3), # (-6 before)
    dict(name="RailCharge", file="rail_charge.wav", max_distance=40, voices=4, quiet=True, volume=-19.5, priority=2),   # (-21
    #   till its top came down to 800 Hz: as loud by ear, -39.5 dB(A) at 10 m)
    dict(name="RailHit", file="rail_hit.wav", max_distance=120, voices=4, quiet=True, volume=2, priority=3), # (-8 before)
    # the Mk5 L.A.S.E.R Drill's cut: a low atomize, 0.5 s, in step with its effect (tools/audio/make_atomize.py);
    # the drill stops the last one as it plays the next
    dict(name="Atomize", file="atomize.wav", max_distance=40, voices=6, quiet=True, volume=-1.5, priority=2),
    # the Mk5 L.A.S.E.R Grinder's while it grinds (tools/audio/make_grind.py): the Ion Cannon's hum with what it
    # grinds sizzling and crackling over it, looped; between grinds it plays the hum itself
    dict(name="LaserGrind", file="laser_grind.wav", max_distance=60, voices=4, quiet=True, volume=-9, loop=True, attack_ms=60,
         release_ms=250, priority=3),
    # the Laser Gatling's shot: a short low discharge made by tools/audio/make_shot.py, one a photon, fifteen a
    # second (about three at once a turret)
    dict(name="PhotonFire", file="photon_shot.wav", max_distance=REACH, voices=4, quiet=True, volume=0.9, priority=3),   # (-9 till
    #; measured at its real 15 a second, 1440 a minute being a shot every 4 ticks: -16.7, so +3.2)
    # the fixed laser gatlings' (the user: "a deeper sounding noise when it fires"): the photon's, lower and longer
    # (make_shot.py photon_deep), in three takes
    dict(name="PhotonFireDeep", file=["photon_deep_shot.wav", "photon_deep_shot2.wav", "photon_deep_shot3.wav"], max_distance=REACH,
         voices=4, quiet=True, volume=-1.4, priority=3), # (-8 before; at 15 a second -15.5: +2)
    # the Photon Autocannon's (the user: "a bit more of a thud to them, like a real life 35mm autocannon, on an
    # infantry fighting vehicle"): make_cannon.py autocannon (earlier a crack, a blast and its bolt's clack, no
    # tone: the user wanted it apart from the Plasma Cannon's and less like a drum), in three takes; four a second, each
    # 0.23-0.45 s now; carries further than the photon guns'
    # (the user: the made one "still... sounds like an electric snare drum"; their pick): three real rounds of
    # a CV90's 40 mm gun (tools/audio/cut_autocannon.py; CC BY-SA 3.0, credited in assets/sounds/CREDITS.txt); since
    # the ARCHER shot mixed in under each (the user: less flat, fuller), 0.65 s
    dict(name="AutocannonFire", file=["autocannon_shot.wav", "autocannon_shot2.wav", "autocannon_shot3.wav"], max_distance=150,
         voices=FEW, quiet=True, volume=4.6, priority=3),   # (-5 till the real rounds: as loud (A) through the mixer at 10 m; -6
    # before)
    # the Heavy Photon Autocannon's (the user: "listen to the first 2 seconds of this video... so we have 1 extra
    # cannon sound", for its new 3.5 m turret): a real M1A2 Abrams main gun shot with its echo, the wind under it taken out,
    # its crack softened and its boom lifted (the camera's mic), three takes (tools/audio/cut_abrams.py; public domain,
    # credited in assets/sounds/CREDITS.txt); two a second
    dict(name="HeavyAutocannonFire", file=["heavy_autocannon_shot.wav", "heavy_autocannon_shot2.wav", "heavy_autocannon_shot3.wav"],
         max_distance=150, voices=FEW, quiet=True, volume=4.6, priority=3),   # (-13.6 LUFS at 10 m at 2 a second, beside the
    #   game's Gatling at -13.5; six at once -8.5)
    # the Fixed Photon Autocannon's (the user: "a combination of the 3.5m photon cannon and the 2.5m plasma turret
    # firing sounds"): the Abrams shot and the ARCHER's blended, 0.8 s (tools/audio/mix_photon_shot.py); it fires 4 a second
    # the 5 m dual-barrel photon guns' (the Dual Heavy Photon Autocannon, the Fixed Heavy Photon Autocannon, the user:
    # their shot mixed with the Plasma Artillery's, "so it has a heavier sounding shot"): the Abrams shot and the 130 mm's
    # blended, 1 s (tools/audio/mix_dual_shot.py); 4 a second
    dict(name="DualHeavyFire", file=["dual_heavy_shot.wav", "dual_heavy_shot2.wav", "dual_heavy_shot3.wav"],
         max_distance=150, voices=FEW, quiet=True, volume=1.6, priority=3),
    dict(name="FixedPhotonFire", file=["photon_fixed_shot.wav", "photon_fixed_shot2.wav", "photon_fixed_shot3.wav"],
         max_distance=150, voices=FEW, quiet=True, volume=1.6, priority=3),   # (-10.6 LUFS at 10 m at 4 a second at 4.6: 3 down to the game's turrets')
    # nothing to hear: the "shooting" sound of each turret (the Ion Cannon's beam loop needs it), as the Gatling's barrel
    # spin is the gatling's. The game stops a weapon's looped fire sound as its trigger is let go only if the weapon has
    # one (ProjectileWeaponAudioComponent.OnShootingChanged returns early without it), and the Rocket Turret, our turrets'
    # base, has none. Shared, so as many may play as there are turrets
    # the Tesla Coil Turret's and the Laser Cannon's:
    # a strike (tools/tesla/audio/make_zap.py), one a shot, played whole, as many as fire (8 at once)
    dict(name="CoilZap", file=[f"coil_zap{i}.wav" for i in range(1, 6)], max_distance=REACH, voices=8, quiet=True, volume=-2.5, priority=3),
    # the Laser Cannon's shot (the user: "a new remix of the tesla coil shot, with the 3.5m photon autocannon shot
    # noise mix"): a coil strike and the Heavy's Abrams shot blended half and half (tools/audio/mix_laser_shot.py), 5 takes;
    # it fired CoilZap before. the IFV's shot blended in too, the strike's crackling tail smoothed (the same
    # loudness)
    dict(name="LaserCannonFire", file=["laser_cannon_shot.wav"] + [f"laser_cannon_shot{i}.wav" for i in range(2, 6)], max_distance=REACH,
         voices=8, quiet=True, volume=0.5, priority=3),   # (-2.5, CoilZap's, left it 3.0 dB(A) under the zap at 10 m: +3, as loud)
    # where a coil's strike lands: a crack (make_zap.py --strike)
    dict(name="CoilStrike", file=[f"coil_strike{i}.wav" for i in range(1, 4)], max_distance=300, voices=6, quiet=True, volume=-6, priority=3),
    # where a Laser Cannon bolt strikes (tools/tesla/audio/make_lorentz.py)
    dict(name="LorentzHit", file=[f"lorentz_hit{i}.wav" for i in range(1, 4)], max_distance=200, voices=6, quiet=True, volume=-9, priority=3),
    # the Laser CIWS's fire (the user: real C-RAM firings): a loop of two C-RAMs' bursts blended (tools/audio/cut_ciws.py),
    # on while it fires, faded as it stops (its shooting sound, the Interior Turret's spin, lets the game stop it)
    dict(name="CiwsFire", file="ciws_fire_loop.wav", max_distance=REACH, voices=3, quiet=True, volume=-3.5, loop=True, attack_ms=30,
         release_ms=220, priority=3), # (-0.5 and FEW before, -13.5 LUFS at 10 m, the game's Gatling's; the user: "a little
    #   bit quieter ... when multiple are firing it drowns out everything else": 3 dB down, the nearest 3 heard, not 6)
    # the Fixed Laser Gatlings' firing loop (the user: their sound "doesn't loop properly... a pulse spaced out by 1
    #   full second": they play their fire sound looped, as their turret does, and a lone 0.32 s shot played so left gaps): the
    #   deep photon shots at their 30 a second, seamless (make_photon_loop.py), as the CIWS's loop is set
    dict(name="PhotonFireDeepLoop", file="photon_deep_loop.wav", max_distance=REACH, voices=3, quiet=True, volume=-3.5, loop=True,
         attack_ms=30, release_ms=220, priority=3),
    dict(name="TriggerPress", file="quiet.wav", max_distance=250, voices=64, volume=0, silence=0.05, spatial=False, priority=0),
]

SCRIPT = r"""
// made by tools/audio/make_audio.py: the mod's events, in its bank, on the game's SFX bus, 3D
var project = studio.project;
function fail(msg) { console.log("MAKE_AUDIO FAILED: " + msg); throw new Error(msg); }
var bank = project.lookup("bank:/%(bank)s");
if (!bank) fail("no bank:/%(bank)s");
var sfx = project.lookup("bus:/SFX");
if (!sfx) fail("no bus:/SFX");
var folder = project.create("EventFolder");
folder.name = "%(folder)s";
folder.folder = project.workspace.masterEventFolder;
var sounds = %(sounds)s;
var imported = {};   // (each file once: events may share one)
for (var i = 0; i < sounds.length; i++) {
    var s = sounds[i];
    var audios = [], length = 0;
    for (var k = 0; k < s.paths.length; k++) {
        var file = imported[s.paths[k]] || project.importAudioFile(s.paths[k]);
        if (!file) fail("couldn't import " + s.paths[k]);
        imported[s.paths[k]] = file;
        audios.push(file);
        length = Math.max(length, file.length);
    }
    var audio = audios[0];
    var ev = project.create("Event");
    ev.name = s.name;
    ev.folder = folder;
    var track = ev.addGroupTrack("Sound");
    var sound;
    if (audios.length > 1) {   // (several takes: one of them at random each time it plays, as the Tesla Gun's)
        sound = track.addSound(ev.timeline, "MultiSound", 0, length);
        for (var k = 0; k < audios.length; k++) {
            var one = project.create("SingleSound");
            one.audioFile = audios[k];
            sound.relationships.sounds.add(one);
        }
        if (sound.sounds.length !== audios.length) fail("the sounds didn't take on " + s.name);
    } else {
        sound = track.addSound(ev.timeline, "SingleSound", 0, audio.length);
        sound.audioFile = audio;
    }
    // (an instrument takes at most +10 dB: the rest on the event's master)
    sound.volume = Math.min(s.volume, 10);
    if (s.volume > 10) ev.masterTrack.mixerGroup.volume = s.volume - 10;
    if (s.loop) {
        // kept going by a loop region over it (without one the timeline ran off its end, the sound faded out and played on
        // silent to its next loop: "cut out for a moment" while firing), on the timeline: as the event stops it
        // plays on while it fades (an async one with a cut-off was cut dead: a snap at its end)
        sound.looping = true;
        var tracks = ev.markerTracks;
        if (!tracks || tracks.length < 1) fail("no marker track on " + s.name);
        var region = project.create("LoopRegion");
        region.position = 0;
        region.length = audio.length;
        region.timeline = ev.timeline;
        region.markerTrack = tracks[0];
        if (!region.timeline || !region.markerTrack) fail("the loop region didn't take on " + s.name);
    }
    if (s.attack_ms > 0 || s.release_ms > 0) {
        // (on the event's master track: it plays on until it has faded; on the instrument itself it was cut off)
        var env = ev.masterTrack.mixerGroup.addModulator("ADSRModulator", "volume");
        if (!env || env.nameOfPropertyBeingModulated !== "volume") fail("no volume envelope on " + s.name);
        env.initialValue = -80;
        env.attackTime = s.attack_ms;
        env.peakValue = 0;
        env.holdTime = 0;
        env.decayTime = 0;
        env.sustainValue = 0;
        env.releaseTime = s.release_ms;
        env.finalValue = -80;
    }
    ev.mixerInput.output = sfx;
    if (s.spatial) {
        ev.masterTrack.mixerGroup.effectChain.addEffect("SpatialiserEffect");
        ev.automatableProperties.maximumDistance = s.max_distance;
    }
    ev.automatableProperties.maxVoices = s.voices;
    ev.automatableProperties.voiceStealing = s.quiet ? 2 : 0;   // (2: FMOD's Virtualize)
    ev.automatableProperties.triggerCooldown = s.cooldown_ms;   // (ms, as the game's own events' cooldowns)
    ev.automatableProperties.priority = s.priority;             // (0 lowest to 4 highest, as the game's own events')
    ev.relationships.banks.add(bank);
    console.log("MAKE_AUDIO event " + ev.getPath() + " (" + length.toFixed(3) + " s" + (audios.length > 1 ? ", one of " + audios.length : "")
                + (s.loop ? ", looping" : "")
                + (s.release_ms > 0 ? ", fades out over " + s.release_ms + " ms" : "") + (s.spatial ? "" : ", not in 3D") + ")");
}
project.save();
console.log("MAKE_AUDIO saved");
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sdk", help="Space Engineers 2 - Mod SDK folder (default: found through Steam)")
    a = ap.parse_args()
    sdk = find_sdk(a.sdk)
    if not sdk:
        raise Fail("Mod SDK not found. Pass --sdk or set SE2_MODSDK.")
    template = sdk / "GameData" / "Engine" / "Assets" / "Core" / "Audio" / "ProjectTemplate.fstemplate"
    cli = sdk / "Editor" / "fmodcli" / "fmodstudiocl.exe"
    if not template.exists() or not cli.exists():
        raise Fail(f"the Mod SDK's FMOD template or command line isn't where it was ({template}, {cli})")
    sources = ROOT / "assets" / "sounds"
    files = lambda s: s["file"] if isinstance(s["file"], list) else [s["file"]]   # noqa: E731
    for s in SOUNDS:
        for name in files(s):
            if "silence" not in s and not (sources / name).exists():
                raise Fail(f"the sound {name} isn't in {sources}")

    # ---- the project: the template, unpacked afresh (its events made again each time: the script's)
    project = OUT / PROJECT
    if project.exists():
        shutil.rmtree(project)
    project.mkdir(parents=True)
    with zipfile.ZipFile(template) as z:
        z.extractall(project)
    if not (project / FSPRO).exists():
        raise Fail(f"the template has no {FSPRO} any more")
    # (no metafile for the folder, nor for FMOD's own files in it: the SDK's project loader leaves a folder named FMODProject
    # be, as the game's own; the FMOD processor reads the project by the .fshash's path)
    # its bank: the mod's name and an id of its own (the template's is every template-made mod's)
    old = project / "Metadata" / "Bank" / ("{" + TEMPLATE_BANK + "}.xml")
    if not old.exists():
        raise Fail(f"the template's bank isn't where it was ({old.name})")
    new_id = stable_id("laser:audio:bank")
    text = old.read_text(encoding="utf-8").replace(TEMPLATE_BANK, new_id).replace("<value>Mod</value>", f"<value>{BANK}</value>")
    old.unlink()
    (old.parent / ("{" + new_id + "}.xml")).write_text(text, encoding="utf-8")
    for f in (project / "Metadata").rglob("*.xml"):   # (anything else naming it)
        t = f.read_text(encoding="utf-8")
        if TEMPLATE_BANK in t:
            f.write_text(t.replace(TEMPLATE_BANK, new_id), encoding="utf-8")
    # uncompressed (PCM): the template's Vorbis at quality 37 puts high-pitched noise into a short low hum and a tick where
    # it repeats, and these sounds are a hundred kilobytes in all
    settings = list((project / "Metadata" / "EncodingSetting").glob("*.xml"))
    for f in settings:
        x = f.read_text(encoding="utf-8")
        y = re.sub(r'(<property name="encodingFormat">\s*<value>)3(</value>)', r"\g<1>0\g<2>", x)
        if y == x:
            raise Fail(f"the template's encoding isn't as it was ({f.name})")
        f.write_text(y, encoding="utf-8")
    if not settings:
        raise Fail("the template has no encoding setting any more")
    # the sounds, in the project's own Assets folder (a silent one made here: 16-bit mono, 24 kHz)
    (project / "Assets").mkdir(exist_ok=True)
    for s in SOUNDS:
        if "silence" in s:
            with wave.open(str(project / "Assets" / s["file"]), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(24000)
                w.writeframes(b"\x00\x00" * int(24000 * s["silence"]))
        else:
            for name in files(s):
                shutil.copy2(sources / name, project / "Assets" / name)

    # ---- its events: a script the SDK's FMOD Studio command line runs on it
    work = tool_cache() / "audio"
    work.mkdir(parents=True, exist_ok=True)
    js = work / "make_events.js"
    sounds = [dict(name=s["name"], paths=[str((project / "Assets" / name).resolve()).replace("\\", "/") for name in files(s)],
                   max_distance=s["max_distance"],
                   voices=s["voices"], volume=s["volume"], loop=s.get("loop", False), attack_ms=s.get("attack_ms", 0),
                   release_ms=s.get("release_ms", 0), spatial=s.get("spatial", True), cooldown_ms=s.get("cooldown_ms", 0),
                   priority=s.get("priority", 2), quiet=s.get("quiet", False)) for s in SOUNDS]
    js.write_text(SCRIPT % dict(bank=BANK, folder=FOLDER, sounds=json.dumps(sounds)), encoding="utf-8")
    r = subprocess.run([str(cli), "-script", str(js), str((project / FSPRO).resolve())], cwd=str(cli.parent),
                       capture_output=True, text=True, timeout=600)
    log = (r.stdout or "") + (r.stderr or "")
    (work / "make_events.log").write_text(log, encoding="utf-8")
    made = [line for line in log.splitlines() if "MAKE_AUDIO" in line]
    for line in made:
        print("  " + line.strip())
    if r.returncode != 0 or not any("MAKE_AUDIO saved" in line for line in made) or any("FAILED" in line for line in made):
        raise Fail(f"the FMOD command line didn't make the events (exit {r.returncode}; its output: {work / 'make_events.log'})")
    events = [f for f in (project / "Metadata" / "Event").glob("*.xml")]
    if len(events) != len(SOUNDS):
        raise Fail(f"the project has {len(events)} events, not {len(SOUNDS)}")

    # ---- the .fshash beside it: the project and its bank (its Hash: the project's files', so a change rebuilds it)
    h = hashlib.sha1()
    for f in sorted(p for p in project.rglob("*") if p.is_file() and ".cache" not in p.parts and not p.name.endswith(".user")):
        h.update(str(f.relative_to(project)).replace("\\", "/").encode())
        h.update(f.read_bytes())
    meta(OUT, stable_id("laser:audio:folder"))   # (its folder's own meta, as every asset folder has: the
    #                                                            builder refuses a file in a folder without one)
    fshash = OUT / f"{BANK}.fshash"
    put(fshash, json.dumps({"Hash": str(int(h.hexdigest()[:8], 16)), "Path": f"{PROJECT}/{FSPRO}", "Banks": [BANK]}))
    meta(fshash, stable_id("laser:audio:fshash"))
    print(f"the mod's sounds written: {project} ({len(SOUNDS)} event(s) in bank {BANK}: "
          + ", ".join(f"event:/{FOLDER}/{s['name']}" for s in SOUNDS) + f"); {fshash.name} beside it")


if __name__ == "__main__":
    run_main(main)
