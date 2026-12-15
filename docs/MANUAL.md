# Rodent Drive: manual

Rodent Drive is a RAT-style op-amp distortion effect for Akai MPC standalone hardware, by GreasyCratez.
This manual is for version 1.1.0.

Not affiliated with or endorsed by the makers of the original hardware.

- [1. Requirements and installation](#1-requirements-and-installation)
- [2. Signal flow](#2-signal-flow)
- [3. PEDAL page](#3-pedal-page)
- [4. GUTS page](#4-guts-page)
- [5. Clip: the clipping diodes](#5-clip-the-clipping-diodes)
- [6. Op-Amp: the op-amp type](#6-op-amp-the-op-amp-type)
- [7. Clip and Op-Amp combinations](#7-clip-and-op-amp-combinations)
- [8. Q-Links](#8-q-links)
- [9. MPC Sample (Knob FX)](#9-mpc-sample-knob-fx)
- [10. Programs](#10-programs)
- [11. Procedures](#11-procedures)
- [12. Limits and CPU](#12-limits-and-cpu)

## 1. Requirements and installation

### 1.1 Requirements

- MPC OS 3.10.1 or later.
- External plugins must be on. Open **Preferences > Enhancements (Beta)**. Turn on **Enable Enhancements** and
  **External Plugin Support**. Restart the MPC.

### 1.2 Install on an MPC

1. Copy the folder `GreasyCratez - VST - Rodent Drive` into a folder named `VST2 Plugins`.
   This folder must be at the root of an MPC drive (internal drive, SD card or USB drive).
2. Restart the MPC.
3. On an audio, drum or plugin track, add an insert effect: **External VST Plugins > GreasyCratez > Rodent Drive**.

The same folder works on 32-bit and 64-bit MPCs.

### 1.3 Install on an MPC Sample

Rodent Drive runs on the MPC Sample as Knob FX. You need firmware 1.4.0 or later.

1. On the MPC Sample, open **MIDI Config > Dev Enhancements (Beta)**.
2. Turn on **Dev Enhancements (Beta)**, then **Custom Plug-In Support**. You do this one time only.
3. From the **Project** screen, start **SD Card Access** mode. The microSD card shows as a drive on the computer.
4. Copy the plugin folder into a folder named `VST2 Plugins` at the top of the card. Make the folder if necessary.
5. Eject the card on the computer.
6. Stop SD Card Access mode on the MPC Sample.

## 2. Signal flow

```
in -> Tight -> [ gain stage -> op-amp limits -> diodes ] -> Filter -> Gate -> Sub Blend -> Mix -> Volume -> Stomp -> out
                 Distortion    Op-Amp, Battery   Clip
```

1. **Tight** removes low frequencies before the distortion.
2. The **op-amp gain stage** amplifies the signal. **Distortion** sets the gain (0 to about 67 dB).
3. The **op-amp limits** shape the signal. The supply voltage (**Battery**) limits the peak level.
   The op-amp speed (**Op-Amp**) limits the high frequencies and the slope of the edges.
4. The **clipping diodes** (**Clip**) flatten the peaks a second time.
5. **Filter** is a low-pass filter. It removes high frequencies.
6. **Gate** mutes the distorted signal when the input level is below the threshold.
7. **Sub Blend** replaces the distorted low frequencies with clean low frequencies.
8. **Mix** sets the balance between the clean signal and the distorted signal.
9. **Volume** sets the output level.
10. **Stomp** turns the effect on and off (bypass).

The distortion stages (2 to 4) run at two times the sample rate.

## 3. PEDAL page

![PEDAL page](skin-preview/Rodent%20Drive%20-%20PEDAL.png)

Rodent Drive has one screen with two halves. The left half is the pedal, shown as a 3D box: the Distortion, Filter and
Volume knobs across the top (their white pointers turn as you play with them), the RODENT logo, the red LED and the
chrome footswitch (tap it to switch the effect on or off). The right half is a control deck (this page) or the circuit
board inside the pedal (section 4). The **PEDAL** function key puts the Q-Links on the deck; the **GUTS** function key
puts them on the board.

The deck repeats the three classic knobs and adds the GreasyCratez mods, which are not on the pedal: Tight, Mix and Sub
Blend. The ENGAGE switch is the footswitch (Stomp). The LED on the pedal is red when the effect is on.

| Control | Range | Default | Function |
|---|---|---|---|
| Distortion | 0 to 100 % | 50 % | Sets the gain of the op-amp stage. The taper is logarithmic: 25 % = about 34 dB, 50 % = about 47 dB, 75 % = about 57 dB, 100 % = about 67 dB. At high settings the sound also becomes darker, because the op-amp bandwidth decreases as the gain increases. |
| Filter | 0 to 100 % | 35 % | Sets the low-pass cutoff frequency. Clockwise makes the sound darker. 0 % = about 32 kHz, 20 % = about 8.8 kHz, 35 % = about 3.5 kHz, 50 % = about 1.8 kHz, 100 % = about 475 Hz. |
| Volume | -36 to +12 dB | 0 dB | Sets the output level. |
| Stomp | On / Off | On | Turns the effect on and off. Off is bypass. A short crossfade prevents clicks. |
| Tight | 20 to 800 Hz | 20 Hz | Sets the cutoff of a high-pass filter before the distortion. 20 Hz is almost off. Increase Tight to keep kicks and bass clean of low-frequency distortion. |
| Sub Blend | 0 to 100 % | 0 % | Replaces the distorted signal below about 120 Hz with the clean signal. At 100 %, the low end below 120 Hz is clean and the signal above it is distorted. |
| Mix | 0 to 100 % | 100 % | Sets the dry/wet balance. 100 % is the distorted signal only. Lower values add the clean signal (parallel distortion). The clean signal is delayed to align with the distorted signal, so the mix has no comb filtering. |

## 4. GUTS page

![GUTS page](skin-preview/Rodent%20Drive%20-%20GUTS.png)

The GUTS half of the screen is the circuit board inside the pedal, with the parts you can swap.

- **D1 D2 CLIP** (left): the diode socket. Touch a card to fit that diode pair: Si, LED, Ge or LIFT (no diodes).
- **U1 OP-AMP** (middle): the chip socket. Touch a card to fit that chip: LM308, OP07 or TL071.
- **GATE** and **BATTERY** (right): two trimmers, with the 9 V battery under them.

Each card shows the part and its sound. The fitted part is red.

| Control | Range | Default | Function |
|---|---|---|---|
| Gate | Off, -79 to -20 dB | Off | Sets the threshold of a noise gate. When the input level falls below the threshold, the gate mutes the distorted signal. The gate has 6 dB of hysteresis. |
| Battery | 0 to 100 % | 100 % | Sets the battery charge. 100 % is a new 9 V battery. Lower values decrease the headroom, make the supply voltage drop on loud signals (sag) and add a small dead zone. The dead zone makes quiet decays break up. |
| Op-Amp | gritty / smooth / glassy | gritty | Selects the op-amp type: LM308, OP07 or TL071. See section 6. |
| Clip | crisp / open / warm / raw | crisp | Selects the clipping diodes: Si, LED, Ge or none (Lift). See section 5. |

## 5. Clip: the clipping diodes

Two diodes connect the op-amp output to ground. A diode conducts when the voltage across it is more than its forward
voltage. Thus the diodes limit the peak level. A lower forward voltage starts the clipping at a lower level.
A soft knee gives a rounder sound. A hard knee gives a harder sound.

Rodent Drive matches the output level of the four diode types when they clip. Thus, when you change the type, you hear
a change of character, not a change of level. (On the original pedal, LED and Lift are much louder than Si.)

| Button | Part | Clips at | Sound |
|---|---|---|---|
| crisp | Si: two 1N914 silicon diodes (standard part) | about 0.6 V, firm knee | Firm and compressed, with a strong midrange. This is the standard sound. |
| open | LED: two red LEDs | about 1.7 V, firm knee | Clips at a level about three times higher than Si. More of the op-amp distortion comes through. Less compression; the sound follows the input dynamics. At low Distortion it is cleaner and quieter than Si. |
| warm | Ge: two germanium diodes | about 0.3 V positive, 0.27 V negative, soft knee | The lowest and softest clipping. It compresses the most. The two halves of the wave clip at different levels, which adds even harmonics. |
| raw | Lift: no diodes | the op-amp supply limit, about 3.8 V with a full battery | Only the op-amp clips. The sound is the most open and uneven. Battery and Op-Amp have the largest effect here. At low Distortion it is almost clean and quieter than the other types. |

Changes when you switch:

| From | To | Change |
|---|---|---|
| Si | LED | Louder peaks, more brightness, less compression. Drum transients are stronger. |
| Si | Ge | Softer, more saturated, longer sustain. |
| Any | Lift | More uneven and rough. The op-amp and the battery control the clipping. |

## 6. Op-Amp: the op-amp type

Two properties of the op-amp change the sound:

- **Gain-bandwidth.** The op-amp bandwidth decreases when the gain increases. Thus, at high Distortion, the op-amp
  removes high frequencies before the clipping. A faster op-amp keeps more high frequencies.
- **Slew rate.** This is the maximum speed of the output voltage. A slow op-amp makes sloped edges instead of
  vertical edges. This decreases the high-frequency content of the clipping.

| Button | Part | Gain-bandwidth | Slew rate | Sound |
|---|---|---|---|---|
| gritty | LM308 (standard part) | about 0.9 MHz | 0.3 V/us | Rounded edges and a darker top at high gain. Thick, with some rasp. |
| smooth | OP07 | about 0.6 MHz | 0.3 V/us | The same slow edges as the LM308, but less high frequency. Rounder and less sharp. |
| glassy | TL071 | about 3 MHz | 13 V/us | Keeps the high frequencies at high gain and makes sharp edges. Brighter, with more detail. |

The op-amp roll-off frequency before the clipping, for each Distortion setting:

| Distortion | LM308 | OP07 | TL071 |
|---|---|---|---|
| 25 % | 18 kHz | 12 kHz | full range |
| 50 % | 4.5 kHz | 3 kHz | 14 kHz |
| 75 % | 1.3 kHz | 0.9 kHz | 4.2 kHz |
| 100 % | 410 Hz | 280 Hz | 1.3 kHz |

The clipping adds new harmonics above the roll-off frequency. Thus the sound at 100 % is not dull: it has less
high-frequency noise and more body. At low Distortion the three types sound almost the same. The difference increases
with Distortion.

## 7. Clip and Op-Amp combinations

The op-amp sets the high frequencies and the edge shape at the input of the diodes. The diodes set the clipping
level and the knee.

| Clip | Op-Amp | Sound |
|---|---|---|
| Si | LM308 | The standard pedal. Use it as a start point. |
| LED | LM308 | More open; crunch more than fuzz. |
| Si | TL071 | Tighter, with more high frequencies and detail. |
| LED | TL071 | The brightest and most open combination. |
| Ge | OP07 | The softest combination: soft saturation with little high-frequency noise. |
| Lift | LM308 | Op-amp fuzz. With a low Battery setting, the decays break up. |
| Lift | TL071 | Bright, hard-edged fuzz. |

## 8. Q-Links

The Q-Links work in vertical columns (Bank Direction: Column), one column per strip of the panel. Touch a control to
select its column. The four Q-Link knobs then turn that column's controls, top to bottom. A Q-Link on Clip or Op-Amp
steps through the choices. A Q-Link on Stomp turns the effect on and off.

| Tab | Left column | Middle column | Right column |
|---|---|---|---|
| PEDAL | Distortion, Tight | Filter, Mix, Stomp | Volume, Sub Blend |
| GUTS | Clip | Op-Amp | Gate, Battery |

Program mode (the plugin screen is not open), in columns of four, top to bottom:

| Column | Q-Links | Controls |
|---|---|---|
| 1 | 13, 9, 5, 1 | Distortion, Tight, Clip, Gate |
| 2 | 14, 10, 6, 2 | Filter, Mix, Op-Amp, Battery |
| 3 | 15, 11, 7 | Volume, Sub Blend, Stomp |

## 9. MPC Sample (Knob FX)

The MPC Sample shows no plugin screen. These six controls are the full interface:

| | Knob 1 | Knob 2 | Knob 3 |
|---|---|---|---|
| Knobs | Dist (Distortion) | Filter | Volume |
| SHIFT + knobs | Mix | Tight | Clip |

Turn the Clip knob from left to right to select crisp (Si), open (LED), warm (Ge) and raw (Lift).
The other controls keep the values of the first program (Classic Rodent): Op-Amp gritty (LM308), Sub Blend 0 %,
Gate Off, Battery 100 %, Stomp On.

## 10. Programs

| Program | Clip | Op-Amp | Settings |
|---|---|---|---|
| Classic Rodent | Si | LM308 | Distortion 50 %, Filter 35 %. The default settings. |
| Turbo Crunch | LED | LM308 | Distortion 45 %, Filter 25 %, Tight 60 Hz. |
| Dirty Germ | Ge | LM308 | Distortion 70 %, Filter 45 %. |
| Lifted Fuzz | Lift | LM308 | Distortion 85 %, Filter 50 %, Tight 40 Hz, Gate -60 dB, Volume -6 dB. |
| Parallel Drums | Si | LM308 | Distortion 75 %, Filter 30 %, Mix 40 %, Tight 150 Hz. |
| 808 Grit | LED | LM308 | Distortion 60 %, Filter 40 %, Tight 200 Hz, Sub Blend 70 %. |
| Dying Battery | Si | LM308 | Distortion 80 %, Filter 40 %, Gate -55 dB, Battery 15 %. |
| Glass TL071 | Si | TL071 | Distortion 55 %, Filter 20 %. |

## 11. Procedures

### 11.1 Add distortion to a drum bus

1. Set Clip to crisp or open.
2. Set Distortion to 60 to 80 %.
3. Set Tight to 100 to 200 Hz.
4. Set Mix to 30 to 50 %.

The clean drums keep their transients. The distorted signal adds body.

### 11.2 Distort an 808 and keep the low end clean

1. Set Tight to 150 to 250 Hz.
2. Set Sub Blend to 60 to 100 %.
3. Set Distortion as necessary.

The low end stays clean and in tune. The distortion makes the 808 audible on small speakers.

### 11.3 Make a lo-fi sound

1. Set Clip to warm and Op-Amp to smooth.
2. Set Filter to 50 to 60 %.
3. Set Battery to 50 to 70 %.

### 11.4 Decrease high-frequency noise

1. Turn Filter clockwise.
2. If the sound is still too bright, set Op-Amp to smooth.
3. If you use Clip open, set Clip to crisp.

### 11.5 Increase brightness

1. Turn Filter counterclockwise.
2. Set Op-Amp to glassy.
3. Set Clip to open.

### 11.6 Remove noise between hits

1. Set Gate to -60 dB.
2. Increase Gate until the noise between hits stops.
3. If the noise continues, decrease Distortion or increase Tight. Hum is at low frequencies.

### 11.7 Compare at the same level

1. Turn Stomp off and on.
2. Adjust Volume until the two levels are the same.
3. Then compare the settings.

## 12. Limits and CPU

- **Circuit values.** The model uses the published values of the original circuit: 47 ohm and 2.2 uF, 560 ohm and
  4.7 uF, a 100 kohm Distortion pot with 100 pF across it, and 1.5 kohm plus a 100 kohm Filter pot into 3.3 nF.
  The op-amp gain-bandwidth and slew-rate values are approximations. They are not datasheet values.
- **Oversampling and latency.** The distortion runs at two times the sample rate, with a 39-tap half-band filter.
  This adds 19 samples of latency (0.43 ms at 44.1 kHz), too short to hear. Since 1.0.1 the plugin does not report
  it to the MPC (reporting it was linked to a crash when the plugin was removed from a channel); the clean signal
  inside the plugin is still delayed to match, so Mix and Sub Blend stay in phase.
  The clean signal is delayed by the same time.
- **Not modelled.** The input and output buffers, pot noise, and the battery voltage with no signal.
- **CPU.** In the SDK host simulator on a desktop PC, one instance uses about 0.8 % of a 128-sample block.
  The CPU load on an MPC is not measured. Expect a higher load on the MPC, because its ARM processor is slower.
  If you use many instances, resample or bounce tracks to decrease the load.
- **MIDI.** The plugin does not use MIDI. Effects on the MPC receive no MIDI.
