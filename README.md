# Rodent Drive

Rodent Drive is a RAT-style op-amp distortion effect for Akai MPC standalone hardware, by GreasyCratez.

![PEDAL page](docs/screenshots/rodent-drive.png)

It models the op-amp gain stage, the clipping diodes, the passive Filter and the output level of the original pedal.
You can change the clipping diodes (Si, LED, Ge, none) and the op-amp (three types). Five more controls are for
beat-making: Mix, Tight, Sub Blend, Gate and Battery. The full manual is [docs/MANUAL.md](docs/MANUAL.md).

Not affiliated with or endorsed by the makers of the original hardware.

## Requirements

- An MPC with MPC OS 3.10.1 or later: MPC Key 61, Key 37, Live, Live II, Live III, One, One+, X, XL or Force.
- On the MPC, open **Preferences > Enhancements (Beta)**. Turn on **Enable Enhancements** and
  **External Plugin Support**. Restart the MPC.

## Install

**By hand**

1. Download `Rodent-Drive-<version>-mpc-sdk.zip` from the [Releases](../../releases) page.
2. Unzip it.
3. Copy the folder `GreasyCratez - VST - Rodent Drive` into a folder named `VST2 Plugins` at the root of an MPC drive.
4. Restart the MPC.
5. Add an insert effect: **External VST Plugins > GreasyCratez > Rodent Drive**.

One folder works on 32-bit and 64-bit MPCs. To remove the plugin, delete the folder.

**With the OpenMPC Plugin Manager**

1. Install the Plugin Manager. Follow [Install the Plugin Manager](https://open-mpc.github.io/install.html).
2. In the Plugin Manager, find Rodent Drive (catalog id `rodent-drive`).
3. Select **Install**, then **Apply**. The MPC restarts one time.

The catalog shows the plugin only after its catalog entry is merged.

## MPC Sample (Knob FX)

Rodent Drive is an effect, so it also runs on the MPC Sample as Knob FX. You need firmware 1.4.0 or later.

1. On the MPC Sample, open **MIDI Config > Dev Enhancements (Beta)**.
2. Turn on **Dev Enhancements (Beta)**, then **Custom Plug-In Support**.
3. From the **Project** screen, start **SD Card Access** mode.
4. On the computer, copy the plugin folder into a folder named `VST2 Plugins` at the top of the microSD card.
5. Eject the card on the computer. Then stop SD Card Access mode on the MPC Sample.

On the MPC Sample, these six controls are the full interface:

| | Knob 1 | Knob 2 | Knob 3 |
|---|---|---|---|
| Knobs | Dist (Distortion) | Filter | Volume |
| SHIFT + knobs | Mix | Tight | Clip |

## Pages and Q-Links

The Q-Links work in horizontal rows of four (Bank Direction: RowTopDown). Touch a control to select its row.
The four Q-Link knobs then turn the controls of that row, left to right.

**PEDAL** (the face of the pedal)

| Row | Q-Links | Left | 2 | 3 | Right |
|---|---|---|---|---|---|
| Top | 13 to 16 | Distortion | Filter | Volume | Mix |
| Bottom | 1 to 4 | - | - | - | Stomp |

**GUTS** (the circuit board inside the pedal)

| Row | Q-Links | Left | 2 | 3 | Right |
|---|---|---|---|---|---|
| Top | 13 to 16 | Tight | Sub Blend | Gate | Battery |
| Bottom | 1 to 4 | Clip | Op-Amp | - | - |

**Program mode** (the plugin screen is not open): Q-Links 1 to 11 are Volume, Distortion, Filter, Mix, Clip,
Op-Amp, Tight, Sub Blend, Gate, Battery and Stomp.

| PEDAL | GUTS |
|---|---|
| ![PEDAL](docs/skin-preview/Rodent%20Drive%20-%20PEDAL.png) | ![GUTS](docs/skin-preview/Rodent%20Drive%20-%20GUTS.png) |

## Programs

Classic Rodent, Turbo Crunch, Dirty Germ, Lifted Fuzz, Parallel Drums, 808 Grit, Dying Battery, Glass TL071.

## Tested on

From [tested.json](tested.json):

| Version | Device | MPC OS | Date |
|---|---|---|---|
| 1.0.0 | MPC Key 61 | 3.10.1.12 | 2026-12-05 |

No test on a 64-bit MPC or on the MPC Sample is recorded.

## Build from source

Put this repo in `plugins/Rodent Drive` of the [MPC Plugin SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk).
Then run `python tools/build_all.py` (add `art` to draw the artwork again first).

The release steps are in [docs/RELEASING.md](docs/RELEASING.md).

## Licence

MIT ([LICENSE](LICENSE)). The code is original and uses no third-party DSP code.

The marker lettering on the GUTS page is Sedgwick Ave and Sedgwick Ave Display, by the Sedgwick Ave Project Authors,
under the SIL Open Font License 1.1 ([tools/fonts/OFL.txt](tools/fonts/OFL.txt)).

"RAT" is a trademark of its owner.

## Changes

- **1.0.0** First release.
