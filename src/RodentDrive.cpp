// Rodent Drive - a RAT-style distortion pedal for the MPC, by GreasyCratez
//
// A circuit-inspired model of the classic op-amp distortion pedal (non-inverting
// op-amp gain stage -> clipping diodes to ground -> passive RC "Filter" ->
// volume), plus a few GreasyCratez extras for beat-making: dry/wet Mix for
// parallel drum crunch, Tight (low cut before the drive), Sub Blend (clean low
// end back in under the dirt, for 808s and bass), a noise Gate, a Battery
// sag control, swappable clipping diodes and swappable op-amps.
//
// SIGNAL FLOW (per channel, stereo in -> stereo out)
//
//   in --+--> [Tight HPF] -> x2 upsample -------------------------------------+
//        |                                                                    |
//        |   +----------------- at 2x the sample rate ----------------------+ |
//        |   | battery "spit" dead zone                                     | |
//        |   | op-amp gain stage:  v + (Rd/47)*HP1539Hz(v) + (Rd/560)*HP60Hz(v)| |
//        |   |    band-limited by the op-amp's gain-bandwidth and 100 pF cap | |
//        |   | op-amp rail clipping (9 V battery, with sag)                 | |
//        |   | op-amp slew-rate limit                                       | |
//        |   | clipping diodes: Si (1N914) / LED / Ge / Lift (none)         | |
//        |   +--------------------------------------------------------------+ |
//        |                                                                    |
//        |   x2 downsample -> [Filter RC lowpass 32 kHz..475 Hz] -> DC block  |
//        |        -> level match per diode type -> noise gate -> + Sub Blend   |
//        |                                                                    |
//        +--> [19-sample delay to line up with the oversampler] -> dry -------+
//                                                                             |
//   out <- Stomp (true-bypass crossfade) <- Volume <- Mix (dry <-> wet) <-----+
//
// The component values (47 ohm + 2.2 uF, 560 ohm + 4.7 uF, 100k Distortion pot,
// 100 pF, 1.5k + 100k Filter pot into 3.3 nF) are the well-known published
// values of the original circuit; the op-amp figures are approximations. This
// is an original implementation written for the MPC Plugin SDK (MIT).
//
// CPU: 2x oversampling with a 39-tap half-band FIR (20 multiplies per stage),
// rational tanh approximations, all filter coefficients updated per block.
// No transcendental functions run per sample.

#include "mpc_plugin.h"
#include "gc_preset_report.h"   // the MPC's knobs follow a preset pick
#include "dsp/math.h"

#include <cmath>
#include <cstring>

namespace {

// ---------------------------------------------------------------------------
// Parameters. ORDER AND ids ARE PERMANENT once people have saved projects.
// plugin.json "knobs"/"shiftKnobs" (MPC Sample Knob FX) refer to these indices.
// ---------------------------------------------------------------------------
enum ParamIndex
{
    kVolume = 0,  // dB   output level (param 0: nudged by the host on load, harmless)
    kDistortion,  // %    the Distortion knob (100k audio-taper pot in the feedback loop)
    kFilter,      // %    the Filter knob: clockwise = darker, like the pedal
    kMix,         // %    dry/wet: below 100 % blends the clean signal back in (parallel drive)
    kClip,        // Si / LED / Ge / Lift - which clipping diodes sit after the op-amp
    kOpAmp,       // LM308 / OP07 / TL071 - the chip in the socket
    kTight,       // Hz   low cut before the drive, tightens boomy drums and bass
    kSubBlend,    // %    adds the clean signal below ~120 Hz back under the distortion
    kGate,        // dB   noise gate threshold (minimum = off)
    kBattery,     // %    100 % = fresh 9 V; lower = less headroom, sag and sputter
    kStomp,       // On/Off footswitch (Off = true bypass)
    kNumParams
};

enum ClipType  { kClipSi = 0, kClipLed, kClipGe, kClipLift };
enum OpAmpType { kLm308 = 0, kOp07, kTl071 };

constexpr int   kMaxChannels = 2;
constexpr float kPi          = 3.14159265358979f;
constexpr float kGateOffDb   = -80.0f;

// Volts at the pedal input for a full-scale (1.0) sample. Hot, like a high-output pickup.
constexpr float kInputVolts  = 0.5f;
// Nominal op-amp output swing with a fresh 9 V battery (LM308 is not rail to rail).
constexpr float kRailVolts   = 3.8f;

// Op-amp models: gain-bandwidth product (Hz) and slew rate (V/us).
struct OpAmpModel { float gbw; float slew; };
constexpr OpAmpModel kOpAmps[3] = {
    { 0.9e6f, 0.3f  },   // LM308 with 30 pF compensation: slow, gritty, the classic
    { 0.6e6f, 0.3f  },   // OP07: a little darker and smoother
    { 3.0e6f, 13.0f },   // TL071: fast FET op-amp, brighter and glassier
};

// Clipping voltage per diode type, used for the clipper and for level matching.
constexpr float kClipVolts[4] = { 0.6f, 1.7f, 0.3f, kRailVolts };

// ---------------------------------------------------------------------------
// Small building blocks
// ---------------------------------------------------------------------------

// One-pole filters with the coefficient computed once per block.
struct OnePole
{
    float a = 1.0f, z = 0.0f;
    static float coeff(float hz, float sampleRate)
    {
        hz = mpc::clamp(hz, 1.0f, 0.49f * sampleRate);
        return 1.0f - std::exp(-2.0f * kPi * hz / sampleRate);
    }
    float lp(float x) { z += a * (x - z); return z; }
    float hp(float x) { z += a * (x - z); return x - z; }
    void  reset() { z = 0.0f; }
};

// 39-tap half-band FIR (Kaiser window), the shared design for both directions.
// Only the even taps (20 of them) and the centre tap (0.5) are non-zero.
struct HalfBand
{
    static constexpr int kTaps = 20;   // even taps h[0], h[2] ... h[38]
    float even[kTaps];

    HalfBand()
    {
        const int   n    = 39;
        const int   c    = 19;
        const float beta = 5.65f;      // ~60 dB stop band
        auto bessel0 = [](float x) {
            float sum = 1.0f, term = 1.0f;
            for (int k = 1; k < 25; ++k) { term *= (x / (2.0f * k)) * (x / (2.0f * k)); sum += term; }
            return sum;
        };
        float sum = 0.0f;
        for (int i = 0; i < kTaps; ++i)
        {
            const int   k   = 2 * i;
            const float t   = (float)(k - c) * 0.5f;            // sinc argument for cutoff fs/4
            const float snc = std::sin(kPi * t) / (kPi * t);    // k - c is odd, never zero
            const float r   = (float)(k - c) / (float)c;
            const float w   = bessel0(beta * std::sqrt(std::fmax(0.0f, 1.0f - r * r))) / bessel0(beta);
            even[i] = 0.5f * snc * w;
            sum += even[i];
        }
        for (float& h : even) h *= 0.5f / sum;                  // even taps sum to 0.5 -> unity DC gain
        (void)n;
    }

    // Sum of even[i] * x[i] for i = 0..19, using the taps' symmetry (10 multiplies)
    // and two accumulators so the adds do not wait on each other.
    float apply(const float* x) const
    {
        float a = 0.0f, b = 0.0f;
        for (int i = 0; i < kTaps / 2; i += 2)
        {
            a += even[i]     * (x[i]     + x[kTaps - 1 - i]);
            b += even[i + 1] * (x[i + 1] + x[kTaps - 2 - i]);
        }
        return a + b;
    }
};

// 2x upsampler: one input sample in, two output samples out (gain 2 folded in).
struct Upsampler2x
{
    float hist[HalfBand::kTaps * 2] = {};
    int   pos = 0;
    void reset() { std::memset(hist, 0, sizeof(hist)); pos = 0; }
    void process(const HalfBand& hb, float x, float& y0, float& y1)
    {
        pos = (pos == 0) ? HalfBand::kTaps - 1 : pos - 1;
        hist[pos] = hist[pos + HalfBand::kTaps] = x;         // mirrored ring: hist[pos + i] = x[m - i]
        const float* h = hist + pos;
        y0 = 2.0f * hb.apply(h);
        y1 = h[9];                                            // 2 * 0.5 * x[m - 9]
    }
};

// 2x downsampler: two input samples in (w[2m], w[2m+1]), one output out.
struct Downsampler2x
{
    float even[HalfBand::kTaps * 2] = {};
    float odd[11 * 2] = {};
    int   pe = 0, po = 0;
    void reset() { std::memset(even, 0, sizeof(even)); std::memset(odd, 0, sizeof(odd)); pe = po = 0; }
    float process(const HalfBand& hb, float w0, float w1)
    {
        pe = (pe == 0) ? HalfBand::kTaps - 1 : pe - 1;
        even[pe] = even[pe + HalfBand::kTaps] = w0;
        po = (po == 0) ? 10 : po - 1;
        odd[po] = odd[po + 11] = w1;
        return hb.apply(even + pe) + 0.5f * odd[po + 10];                     // w[2m - 19] = odd sample of frame m - 10
    }
};

// Fixed short delay for the dry path (matches the oversampler's 19-sample latency).
struct DryDelay
{
    static constexpr int kLen = 32;
    float buf[kLen] = {};
    int   pos = 0;
    void  reset() { std::memset(buf, 0, sizeof(buf)); pos = 0; }
    float process(float x, int delay)
    {
        buf[pos] = x;
        const float y = buf[(pos - delay + kLen) & (kLen - 1)];
        pos = (pos + 1) & (kLen - 1);
        return y;
    }
};

// Clipping diodes to ground after the op-amp (static, voltages in, volts out).
inline float diodeClip(int type, float v)
{
    switch (type)
    {
        case kClipSi:   // 1N914 pair: firm knee at ~0.6 V, keeps creeping up a little
            return 0.6f * mpc::dsp::fastTanh(v * (1.0f / 0.6f)) + 0.02f * v;
        case kClipLed:  // red LED pair: ~1.7 V, more headroom, more open and louder
            return 1.7f * mpc::dsp::fastTanh(v * (1.0f / 1.7f)) + 0.01f * v;
        case kClipGe:   // germanium pair: low, soft and slightly lopsided
        {
            const float vf = v >= 0.0f ? 0.33f : 0.27f;
            const float u  = v / vf;
            return vf * u / (1.0f + std::fabs(u)) + 0.04f * v;
        }
        case kClipLift: // diodes lifted: only the op-amp rails clip
        default:
            return v;
    }
}

struct Channel
{
    OnePole       tight;        // base rate
    Upsampler2x   up;
    OnePole       hp1, hp2;     // 2x rate: the two feedback-network legs
    OnePole       bw;           // 2x rate: gain-bandwidth / 100 pF lowpass
    float         slewOut = 0.0f;
    Downsampler2x down;
    OnePole       filter;       // base rate: the Filter knob
    float         dcX = 0.0f, dcY = 0.0f;
    OnePole       sub1, sub2;   // base rate: Sub Blend crossover (clean path)
    OnePole       wetLp1, wetLp2; // base rate: Sub Blend crossover (distorted path)
    DryDelay      dry;

    void reset()
    {
        tight.reset(); up.reset(); hp1.reset(); hp2.reset(); bw.reset(); slewOut = 0.0f;
        down.reset(); filter.reset(); dcX = dcY = 0.0f; sub1.reset(); sub2.reset(); wetLp1.reset(); wetLp2.reset(); dry.reset();
    }
};

// Per-sample linear smoother toward a block target (no transcendental per sample).
struct Ramp
{
    float value = 0.0f, step = 0.0f;
    void  snap(float v) { value = v; step = 0.0f; }
    void  setTarget(float target, int frames) { step = frames > 0 ? (target - value) / (float)frames : 0.0f; }
    float next() { value += step; return value; }
};

} // namespace

class RodentDrive : public mpc::Plugin
{
public:
    RodentDrive() : mpc::Plugin(makeInfo())
    {
        // level-matched, 2026-12-06: the clipper is level-matched to a fixed height, so a quiet input comes out far hotter than bypass; default Volume -7.5 dB.
        // id, screen name, range, default, unit
        addParam(mpc::floatParam ("volume",     "Volume",     -36.0f, 12.0f, -7.5f,  "dB", 1));
        addParam(mpc::floatParam ("distortion", "Distortion",   0.0f, 100.0f, 50.0f, "%",  0));
        addParam(mpc::floatParam ("filter",     "Filter",       0.0f, 100.0f, 35.0f, "%",  0));
        addParam(mpc::floatParam ("mix",        "Mix",          0.0f, 100.0f, 100.0f,"%",  0));
        // Choice labels are the sound, not the part (the GUTS board names the parts next to the
        // buttons). Only the index is saved, so these strings can change without breaking projects.
        addParam(mpc::choiceParam("clip",       "Clip",   {"crisp", "open", "warm", "raw"}, kClipSi));    // Si / LED / Ge / Lift
        addParam(mpc::choiceParam("opamp",      "Op-Amp", {"gritty", "smooth", "glassy"}, kLm308));     // LM308 / OP07 / TL071
        addParam(mpc::logParam   ("tight",      "Tight",       20.0f, 800.0f, 20.0f, "Hz", 0));
        addParam(mpc::floatParam ("subblend",   "Sub Blend",    0.0f, 100.0f, 0.0f,  "%",  0));
        addParam(mpc::floatParam ("gate",       "Gate",   kGateOffDb, -20.0f, kGateOffDb, "dB", 0));
        addParam(mpc::floatParam ("battery",    "Battery",      0.0f, 100.0f, 100.0f,"%",  0));
        addParam(mpc::boolParam  ("stomp",      "Stomp",  true));

        //           Vol   Dist Filt  Mix   Clip      OpAmp   Tight  Sub  Gate   Batt  Stomp
        addProgram("Classic Rodent", {-7.5f, 50, 35, 100, kClipSi,   kLm308,  20,  0, kGateOffDb, 100, 1});
        addProgram("Turbo Crunch",   {-3.5f, 45, 25, 100, kClipLed,  kLm308,  60,  0, kGateOffDb, 100, 1});
        addProgram("Dirty Germ",     {-9.5f, 70, 45, 100, kClipGe,   kLm308,  20,  0, kGateOffDb, 100, 1});
        addProgram("Lifted Fuzz",    {-6.0f, 85, 50, 100, kClipLift, kLm308,  40,  0, -60.0f,     100, 1});
        addProgram("Parallel Drums", { 0.0f, 75, 30,  40, kClipSi,   kLm308, 150,  0, kGateOffDb, 100, 1});
        addProgram("808 Grit",       {-2.5f, 60, 40, 100, kClipLed,  kLm308, 200, 70, kGateOffDb, 100, 1});
        addProgram("Dying Battery",  {-7.5f, 80, 40, 100, kClipSi,   kLm308,  20,  0, -55.0f,      15, 1});
        addProgram("Glass TL071",    {-8.0f, 55, 20, 100, kClipSi,   kTl071,  20,  0, kGateOffDb, 100, 1});
    }

    void prepare(double sampleRate, int maxBlockSize) override
    {
        (void)maxBlockSize;
        sampleRate_ = (float)sampleRate;
        reset();
    }

    void reset() override
    {
        for (Channel& c : ch_) c.reset();
        gateEnv_ = 0.0f; gateGain_ = 1.0f; gateOpen_ = false;
        sagEnv_ = 0.0f;
        const Targets t = targets();
        rdA1_.snap(t.a1); rdA2_.snap(t.a2);
        volume_.snap(t.volume); mix_.snap(t.mix); sub_.snap(t.sub); stomp_.snap(t.stomp);
        outNorm_.snap(t.outNorm);
    }

    void process(mpc::ProcessContext& ctx) override
    {
        const int   n     = ctx.numFrames;
        const int   nch   = mpc::clamp(ctx.numOutputs, 0, kMaxChannels);
        const float fs    = sampleRate_;
        const float fsOs  = 2.0f * fs;
        if (n <= 0) return;

        // ---- per-block setup -------------------------------------------------
        const Targets t     = targets();
        const int     clip  = mpc::clamp(getInt(kClip), 0, 3);
        const OpAmpModel& op = kOpAmps[mpc::clamp(getInt(kOpAmp), 0, 2)];

        rdA1_.setTarget(t.a1, n); rdA2_.setTarget(t.a2, n);
        volume_.setTarget(t.volume, n); mix_.setTarget(t.mix, n);
        sub_.setTarget(t.sub, n); stomp_.setTarget(t.stomp, n); outNorm_.setTarget(t.outNorm, n);

        // Op-amp bandwidth: closed-loop corner = GBW / noise gain, combined with the
        // 100 pF cap across the Distortion pot (1 / (2 pi Rd 100p)).
        const float fGbw = op.gbw / (1.0f + t.a1);
        const float fRc  = t.rd > 1.0f ? 1.0f / (2.0f * kPi * t.rd * 100e-12f) : 1.0e9f;
        const float fBw  = 1.0f / (1.0f / fGbw + 1.0f / fRc);
        const float aBw  = OnePole::coeff(fBw, fsOs);
        const float aHp1 = OnePole::coeff(1.0f / (2.0f * kPi * 47.0f  * 2.2e-6f), fsOs);   // ~1539 Hz
        const float aHp2 = OnePole::coeff(1.0f / (2.0f * kPi * 560.0f * 4.7e-6f), fsOs);   // ~60 Hz
        const float aTight = OnePole::coeff(get(kTight), fs);
        const float aFilt  = OnePole::coeff(t.filterHz, fs);
        const float aSub   = OnePole::coeff(120.0f, fs);
        const float slewStep = op.slew * 1.0e6f / fsOs;                 // volts per oversampled sample

        // Battery: rail drops with charge, sags with signal, small dead zone ("spit").
        const float charge  = get(kBattery) * 0.01f;
        const float railNom = kRailVolts * (0.45f + 0.55f * charge);
        const float sagAmt  = 0.35f * (1.0f - charge);
        const float spit    = 0.03f * (1.0f - charge) * (1.0f - charge);
        const float invRailNom = 1.0f / railNom;
        const float sagAtk  = 1.0f - std::exp(-1.0f / (0.005f * fsOs));
        const float sagRel  = 1.0f - std::exp(-1.0f / (0.150f * fsOs));

        // Noise gate on the input level.
        const float gateDb   = get(kGate);
        const bool  gateOn   = gateDb > kGateOffDb + 0.5f;
        const float gateThr  = mpc::dsp::dbToGain(gateDb);
        const float envAtk   = 1.0f - std::exp(-1.0f / (0.001f * fs));
        const float envRel   = 1.0f - std::exp(-1.0f / (0.050f * fs));
        const float gainAtk  = 1.0f - std::exp(-1.0f / (0.002f * fs));
        const float gainRel  = 1.0f - std::exp(-1.0f / (0.080f * fs));
        const float dcR      = 1.0f - (2.0f * kPi * 8.0f / fs);

        for (int c = 0; c < nch; ++c)
        {
            Channel& s = ch_[c];
            s.tight.a = aTight; s.hp1.a = aHp1; s.hp2.a = aHp2; s.bw.a = aBw;
            s.filter.a = aFilt; s.sub1.a = aSub; s.sub2.a = aSub; s.wetLp1.a = aSub; s.wetLp2.a = aSub;
        }

        // ---- per-sample ------------------------------------------------------
        for (int i = 0; i < n; ++i)
        {
            const float a1      = rdA1_.next();
            const float a2      = rdA2_.next();
            const float volume  = volume_.next();
            const float mix     = mix_.next();
            const float sub     = sub_.next();
            const float stomp   = stomp_.next();
            const float outNorm = outNorm_.next();

            // Read every input of this frame before writing any output (in-place buffers).
            float in[kMaxChannels] = {0.0f, 0.0f};
            float peak = 0.0f;
            for (int c = 0; c < nch; ++c)
            {
                in[c] = (ctx.inputs != nullptr && c < ctx.numInputs && ctx.inputs[c] != nullptr) ? ctx.inputs[c][i] : 0.0f;
                peak = std::fmax(peak, std::fabs(in[c]));
            }

            // Gate (linked across channels).
            float gate = 1.0f;
            if (gateOn)
            {
                gateEnv_ += (peak > gateEnv_ ? envAtk : envRel) * (peak - gateEnv_);
                if (gateEnv_ > gateThr) gateOpen_ = true;
                else if (gateEnv_ < gateThr * 0.5f) gateOpen_ = false;   // 6 dB hysteresis
                const float target = gateOpen_ ? 1.0f : 0.0f;
                gateGain_ += (target > gateGain_ ? gainAtk : gainRel) * (target - gateGain_);
                gate = gateGain_;
            }
            else
            {
                gateGain_ = 1.0f; gateOpen_ = true;
            }

            // Battery rail for this frame (sag follows the op-amp output level).
            const float rail    = railNom * (1.0f - sagAmt * sagEnv_);
            const float invRail = 1.0f / rail;

            for (int c = 0; c < nch; ++c)
            {
                Channel& s = ch_[c];
                const float x = in[c];

                // Tight, then into volts.
                const float v = s.tight.hp(x) * kInputVolts;

                float os[2];
                s.up.process(halfBand_, v, os[0], os[1]);

                for (float& u : os)
                {
                    // Dying battery: tiny dead zone around zero makes decays sputter.
                    float vin = u - mpc::clamp(u, -spit, spit);

                    // Non-inverting gain stage: 1 + Rd * (Y1 + Y2).
                    float g = vin + a1 * s.hp1.hp(vin) + a2 * s.hp2.hp(vin);
                    g = s.bw.lp(g);

                    // Rail clipping with battery sag.
                    float y = rail * mpc::dsp::fastTanh(g * invRail);
                    const float lvl = std::fabs(y) * invRailNom;
                    sagEnv_ += (lvl > sagEnv_ ? sagAtk : sagRel) * (lvl - sagEnv_) * (1.0f / kMaxChannels);

                    // Slew-rate limit of the op-amp output.
                    const float d = mpc::clamp(y - s.slewOut, -slewStep, slewStep);
                    s.slewOut += d;

                    // Diodes to ground.
                    u = diodeClip(clip, s.slewOut);
                }

                float w = s.down.process(halfBand_, os[0], os[1]);

                // Filter knob (passive RC lowpass), then the output coupling cap.
                w = s.filter.lp(w);
                const float dc = w - s.dcX + dcR * s.dcY;
                s.dcX = w; s.dcY = mpc::dsp::flushDenormal(dc);
                float wet = dc * outNorm * gate;

                // Dry path aligned with the oversampler latency.
                const float dry = s.dry.process(x, kLatency);

                // Sub Blend: swap the distorted lows below ~120 Hz for clean ones
                // (complementary split, so the low band never cancels itself).
                const float dirtyLow = s.wetLp2.lp(s.wetLp1.lp(wet));
                const float cleanLow = s.sub2.lp(s.sub1.lp(dry));
                wet += sub * (cleanLow - dirtyLow);

                float out = (dry + (wet - dry) * mix) * volume;
                out = dry + (out - dry) * stomp;                   // Stomp off = true bypass
                ctx.outputs[c][i] = mpc::dsp::sanitize(out);
            }
        }
    }

    bool formatValue(int index, float plainValue, std::string& out) override
    {
        if (index == kGate && plainValue <= kGateOffDb + 0.5f) { out = "Off"; return true; }
        return false;
    }

private:
    struct Targets
    {
        float rd, a1, a2, filterHz, volume, mix, sub, stomp, outNorm;
    };

    // Map the knob positions to circuit values.
    Targets targets() const
    {
        Targets t;
        // Distortion: 100k audio-taper pot (50 % rotation ~ 9 % resistance).
        const float d = mpc::clamp(get(kDistortion) * 0.01f, 0.0f, 1.0f);
        t.rd = 100000.0f * (std::pow(10.0f, 2.0f * d) - 1.0f) / 99.0f;
        t.a1 = t.rd / 47.0f;
        t.a2 = t.rd / 560.0f;
        // Filter: 1.5k + 100k pot into 3.3 nF; clockwise adds resistance (darker).
        const float f = mpc::clamp(get(kFilter) * 0.01f, 0.0f, 1.0f);
        const float rf = 1500.0f + 100000.0f * f * f;
        t.filterHz = 1.0f / (2.0f * kPi * rf * 3.3e-9f);
        t.volume = mpc::dsp::dbToGain(get(kVolume));
        t.mix    = mpc::clamp(get(kMix) * 0.01f, 0.0f, 1.0f);
        t.sub    = mpc::clamp(get(kSubBlend) * 0.01f, 0.0f, 1.0f);
        t.stomp  = getBool(kStomp) ? 1.0f : 0.0f;
        // Level match: every diode type lands around half scale when clipping.
        const int clip = mpc::clamp(getInt(kClip), 0, 3);
        const float clipV = clip == kClipLift ? kRailVolts * (0.45f + 0.55f * get(kBattery) * 0.01f) : kClipVolts[clip];
        t.outNorm = 0.5f / clipV;
        return t;
    }

    static mpc::PluginInfo makeInfo()
    {
        mpc::PluginInfo info;
        info.name           = "Rodent Drive";
        info.vendor         = "GreasyCratez";   // must match plugin.json "manufacturer"
        info.uniqueId       = MPC_FOURCC(kUid[0], kUid[1], kUid[2], kUid[3]);   // must match plugin.json "uid"
        info.version        = 11020;
        info.isInstrument   = false;
        info.numInputs      = 2;
        info.numOutputs     = 2;
        // 1.0.1: report NO latency. 1.0.0 reported the oversampler's 19 samples and the MPC
        // crashed when the plugin was removed from a channel (2026-12-05, Key 61). It was the only
        // difference from the family's effects, which all report 0 and unload cleanly. 19 samples
        // is 0.43 ms, and the dry path is still delayed internally, so Mix stays phase-aligned.
        info.latencySamples = 0;
        info.tailSamples    = 1;
        return info;
    }

    static constexpr char kUid[5] = "GasR";
    static constexpr int  kLatency = 19;   // 2x half-band up + down

    HalfBand halfBand_;
    Channel  ch_[kMaxChannels];
    Ramp     rdA1_, rdA2_, volume_, mix_, sub_, stomp_, outNorm_;
    float    gateEnv_ = 0.0f, gateGain_ = 1.0f;
    bool     gateOpen_ = true;
    float    sagEnv_ = 0.0f;
    float    sampleRate_ = 44100.0f;
};

GC_PLUGIN_ENTRY(RodentDrive)
