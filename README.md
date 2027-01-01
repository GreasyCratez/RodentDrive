# Rodent Drive

Rodent Drive is an op-amp distortion effect for Akai MPC standalone hardware, by GreasyCratez.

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

One screen, in the GreasyCratez pedal format: the pedal on the left, upright as it sits on the floor, and the board
inside it on the right. The **PEDAL** and **GUTS** function keys show the same screen; each puts the Q-Links on one side.

The Q-Links work in vertical columns (Bank Direction: Column), one column per strip of the panel. Touch a control to
select its column. The four Q-Link knobs then turn that column's controls, top to bottom.

| Tab | Left column | Middle column | Right column |
|---|---|---|---|
| PEDAL | Distortion, Tight | Filter, Mix, Stomp | Volume, Sub Blend |
| GUTS | Clip | Op-Amp | Gate, Battery |

**Program mode** (the plugin screen is not open), by column, top to bottom: Distortion, Tight, Clip, Gate (Q-Links 13, 9,
5, 1) / Filter, Mix, Op-Amp, Battery (14, 10, 6, 2) / Volume, Sub Blend, Stomp (15, 11, 7).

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
| 1.1.1 | MPC Key 61 | 3.10.1.12 | 2026-12-06 |

No test on a 64-bit MPC or on the MPC Sample is recorded.

## Build from source

Put this repo in `plugins/Rodent Drive` of the [MPC Plugin SDK](https://github.com/inmusic-software/mpc-plugin-builder-sdk).
Then run `python tools/build_all.py` (add `art` to draw the artwork again first).

The release steps are in [docs/RELEASING.md](docs/RELEASING.md).

## Contact

Found a bug? Open an issue here with the plugin version, your MPC model and MPC OS version.
Anything else: [support@greasy.wtf](mailto:support@greasy.wtf). New releases and announcements:
[Discord](https://greasy.wtf/discord). Made something with it? We love being tagged:
[X @GreasyCratez](https://x.com/GreasyCratez) · [Instagram @greasy.wtf](https://instagram.com/greasy.wtf),
or post it in #show-and-tell on [Discord](https://greasy.wtf/discord).
All GreasyCratez plugins: [greasy.wtf/cratez](https://greasy.wtf/cratez) and [mpcplug.com](https://mpcplug.com).
The plugins are free. [Leave a tip](https://ko-fi.com/greazy).

## Licence

MIT ([LICENSE](LICENSE)). The code is original and uses no third-party DSP code.

The logo and deck headings are Archivo Black, by the Archivo Project Authors ([tools/fonts/OFL-ArchivoBlack.txt](tools/fonts/OFL-ArchivoBlack.txt)). The small lettering is Barlow Semi Condensed, by the Barlow Project Authors ([tools/fonts/OFL-Barlow.txt](tools/fonts/OFL-Barlow.txt)),
and the marker lettering Sedgwick Ave, by the Sedgwick Ave Project Authors ([tools/fonts/OFL.txt](tools/fonts/OFL.txt)),
all under the SIL Open Font License 1.1. The skin is drawn from code by `tools/make_skin.py`.

## Changes

- **1.2.1** (2027-01-01): the pedal, the control deck and the GUTS board now lie on a butcher-block desk. Skin only: sound, parameters and Q-Links unchanged.
- **1.2.0** (2026-12-14): new 3D skin. The PEDAL page is a rendered black stompbox (three knurled knobs whose white pointers turn, a red LED that lights while engaged, a chrome footswitch you can tap) beside a control deck that holds the Q-Link columns; the GUTS page is unchanged. New heavy logo and label font (Archivo Black). Sound, parameters and Q-Links unchanged.
- **1.1.2** (2026-12-12): picking a preset in the MPC's PRESET menu now moves the knobs on the screen to the preset's values. Before, the sound changed but the knobs kept showing the old settings. Sound and parameters unchanged.
- **1.1.1** (2026-12-06): Level-matched: switching it on no longer jumps in volume against the dry signal (the clipper output is a fixed height, so default Volume is now -7.5 dB and the programs carry their own Volume).
- **1.1.0** New skin in the GreasyCratez pedal format: the pedal drawn upright (DISTORTION, FILTER, VOLUME across the
  top, the TIGHT / MIX / SUB BLEND mods under them, the footswitch at the bottom) beside the board inside it (diode
  socket, chip socket, GATE and BATTERY trimmers). Q-Links in vertical columns. Parameters, programs and saved
  projects are unchanged. Includes the 1.0.1 fix.
- **1.0.1** Possible fix for an MPC crash when Rodent Drive was removed from a channel: the plugin no longer reports
  its 19-sample (0.43 ms) oversampling latency to the MPC. The sound is unchanged. Not yet confirmed on the MPC.
- **1.0.0** First release.
