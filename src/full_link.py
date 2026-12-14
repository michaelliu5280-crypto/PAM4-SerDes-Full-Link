import math
from collections import deque

import numpy as np
import matplotlib.pyplot as plt




# ============================================================
# 1. GLOBAL CONFIGURATION
# ============================================================

SEED = 20261111

rng = np.random.default_rng(SEED)


# ------------------------------------------------------------
# Link
# ------------------------------------------------------------

RS = 56e9

SPS = 8

FSAMP = RS * SPS

UI = 1.0 / RS


# ------------------------------------------------------------
# PAM4 / RLM
# ------------------------------------------------------------

INNER_LEVEL = 0.85

PAM4_LEVELS = np.array([
    -3.0,
    -INNER_LEVEL,
    +INNER_LEVEL,
    +3.0
])


# ------------------------------------------------------------
# TX
# ------------------------------------------------------------

TX_FIR_MAIN = 0.82

TX_FIR_POST = -0.18

TX_BW_HZ = 35e9


# ------------------------------------------------------------
# Channel
# ------------------------------------------------------------

CHANNEL_DELAY_S = 1e-9

CHANNEL_FIR_TAPS = 256


# ------------------------------------------------------------
# RX AFE
# ------------------------------------------------------------

RX_BW_HZ = 32e9

CTLE_BOOST_DB = 4.0

# Behavioral implementation choice:
#
# Hctle(s) = (1 + s/wz) / (1 + s/wp)
#
# fp is chosen so the asymptotic HF boost = 4 dB.
#
CTLE_ZERO_HZ = 10e9

RX_OFFSET = +0.35


# ------------------------------------------------------------
# ADC
# ------------------------------------------------------------

ADC_BITS = 6

ADC_ENOB = 5

ADC_FS_RATIO = 0.85


# ------------------------------------------------------------
# FINAL SIMULATION CASE
#
# Change ONLY this line to select a verification case:
#
#   "nominal"
#   "reflection"
#   "deep_notch"
#   "crosstalk"
#   "combined"
# ------------------------------------------------------------

SIM_CASE = "nominal"

CASE_CONFIGS = {
    "nominal": {
        "label": "NOMINAL",
        "freq_offset_ppm": 50.0,
        "reflection_amplitude": 0.0,
        "reflection_delay_ui": 3,
        "notch_center_hz": 18e9,
        "notch_depth_db": 0.0,
        "notch_fwhm_hz": 4e9,
        "crosstalk_db": None,
    },
    "reflection": {
        "label": "REFLECTION +12% @ +3 UI",
        "freq_offset_ppm": 50.0,
        "reflection_amplitude": 0.12,
        "reflection_delay_ui": 3,
        "notch_center_hz": 18e9,
        "notch_depth_db": 0.0,
        "notch_fwhm_hz": 4e9,
        "crosstalk_db": None,
    },
    "deep_notch": {
        "label": "DEEP NOTCH 18 GHz / 12 dB / 4 GHz FWHM",
        "freq_offset_ppm": 50.0,
        "reflection_amplitude": 0.0,
        "reflection_delay_ui": 3,
        "notch_center_hz": 18e9,
        "notch_depth_db": 12.0,
        "notch_fwhm_hz": 4e9,
        "crosstalk_db": None,
    },
    "crosstalk": {
        "label": "CROSSTALK -20 dB RMS",
        "freq_offset_ppm": 50.0,
        "reflection_amplitude": 0.0,
        "reflection_delay_ui": 3,
        "notch_center_hz": 18e9,
        "notch_depth_db": 0.0,
        "notch_fwhm_hz": 4e9,
        "crosstalk_db": -20.0,
    },
    "combined": {
        "label": "FINAL COMBINED CORNER",
        "freq_offset_ppm": 500.0,
        "reflection_amplitude": 0.08,
        "reflection_delay_ui": 3,
        "notch_center_hz": 18e9,
        "notch_depth_db": 6.0,
        "notch_fwhm_hz": 4e9,
        "crosstalk_db": -24.0,
    },
}

if SIM_CASE not in CASE_CONFIGS:
    raise ValueError(
        f"Unknown SIM_CASE={SIM_CASE!r}. "
        f"Choose one of {list(CASE_CONFIGS)}"
    )

ACTIVE_CASE = CASE_CONFIGS[SIM_CASE]

# ------------------------------------------------------------
# CDR
# ------------------------------------------------------------

FREQ_OFFSET_PPM = ACTIVE_CASE["freq_offset_ppm"]

# Nominal timing jitter.
#
# These are part of the FINAL nominal baseline rather than
# separate stress-only cases.
#
# RJ:
#   0.01 UI RMS
#
# SJ:
#   0.05 UI peak-to-peak @ 40 MHz
#
# A dedicated RNG seed is used so jitter generation does not
# disturb the existing data / ADC random sequences.
RJ_RMS_UI = 0.01

SJ_PP_UI = 0.05

SJ_FREQUENCY_HZ = 40e6

JITTER_SEED = 20261112

CDR_KP = 0.02

CDR_KI = 2.5e-5

TED_DELTA_SAMPLES = 1.0

TED_AVG_UI = 32

CDR_LATENCY_UI = 8

PHASE_STEP_SAMPLE = 0.25

INITIAL_PHASE_SAMPLE = 0.8


# ------------------------------------------------------------
# FFE / DFE
# ------------------------------------------------------------

FFE_NOISE_BUDGET_DB = 0.3

MU_FFE_TRAIN = 5e-4

MU_FFE_DD = 5e-5

MU_DFE_FAST = 1e-3

MU_DFE_SLOW = 2e-4

MU_DFE_DD = 5e-5


# ------------------------------------------------------------
# Behavioral FEC
# ------------------------------------------------------------

FEC_N = 544

FEC_T = 15


# ------------------------------------------------------------
# Simulation lengths
#
# 544 bits / codeword
# PAM4 = 2 bits / symbol
#
# -> 272 symbols / codeword
# ------------------------------------------------------------

SYMBOLS_PER_CODEWORD = FEC_N // 2


N_ACQ_CW = 20

N_TRAIN_CW = 100

N_DD_CW = 50

N_VALID_CW = 600

N_GUARD_CW = 2


N_TOTAL_CW = (
    N_ACQ_CW
    +
    N_TRAIN_CW
    +
    N_DD_CW
    +
    N_VALID_CW
    +
    N_GUARD_CW
)


# ============================================================
# 2. UTILITY FUNCTIONS
# ============================================================


def first_order_lpf(
    x,
    fc_hz,
    fs_hz
):

    """
    Behavioral first-order low-pass filter.

    Continuous-time proxy:

        H(s) = 1 / (1 + s / wc)

    Implemented as an exponential discrete-time RC response.
    """

    a = math.exp(
        -2.0
        *
        math.pi
        *
        fc_hz
        /
        fs_hz
    )

    b = 1.0 - a


    y = np.empty(
        len(x),
        dtype=float
    )


    y[0] = (
        b
        *
        x[0]
    )


    for n in range(
        1,
        len(x)
    ):

        y[n] = (
            b
            *
            x[n]
            +
            a
            *
            y[n - 1]
        )


    return y


# ============================================================


def ctle_filter(
    x,
    boost_db,
    fz_hz,
    fs_hz
):

    """
    First-order CTLE lead/lag filter.

        H(s)
        =
        (1 + s/wz)
        /
        (1 + s/wp)

    DC gain = 1.

    High-frequency gain:

        fp / fz

    Therefore choose:

        fp/fz = 10^(boost_dB/20)
    """

    gain_ratio = (
        10.0
        **
        (
            boost_db
            /
            20.0
        )
    )


    fp_hz = (
        fz_hz
        *
        gain_ratio
    )


    K = (
        2.0
        *
        fs_hz
    )


    wz = (
        2.0
        *
        math.pi
        *
        fz_hz
    )


    wp = (
        2.0
        *
        math.pi
        *
        fp_hz
    )


    A = (
        K
        /
        wz
    )


    B = (
        K
        /
        wp
    )


    # Bilinear-transform coefficients

    b0 = (
        (1.0 + A)
        /
        (1.0 + B)
    )


    b1 = (
        (1.0 - A)
        /
        (1.0 + B)
    )


    a1 = (
        (1.0 - B)
        /
        (1.0 + B)
    )


    y = np.empty(
        len(x),
        dtype=float
    )


    y[0] = (
        b0
        *
        x[0]
    )


    for n in range(
        1,
        len(x)
    ):

        y[n] = (
            b0
            *
            x[n]
            +
            b1
            *
            x[n - 1]
            -
            a1
            *
            y[n - 1]
        )


    return (
        y,
        fp_hz
    )


# ============================================================


def build_minimum_phase_channel(
    fs_hz,
    nfft=4096,
    taps=256
):

    """
    Synthetic channel:

        IL_dB(f)
        =
        1.1 * sqrt(f_GHz)
        +
        0.22 * f_GHz

    Magnitude is converted to a minimum-phase response
    through real-cepstrum reconstruction.

    This is NOT a measured S-parameter model.
    """

    f = np.fft.rfftfreq(
        nfft,
        d=1.0 / fs_hz
    )


    f_ghz = (
        f
        /
        1e9
    )


    il_db = (
        1.1
        *
        np.sqrt(
            f_ghz
        )
        +
        0.22
        *
        f_ghz
    )


    magnitude = (
        10.0
        **
        (
            -il_db
            /
            20.0
        )
    )


    # Build full even-symmetric magnitude spectrum.

    full_mag = np.concatenate([

        magnitude,

        magnitude[
            -2:0:-1
        ]

    ])


    log_mag = np.log(

        np.maximum(
            full_mag,
            1e-15
        )

    )


    cepstrum = np.fft.ifft(
        log_mag
    ).real


    c_min = np.zeros_like(
        cepstrum
    )


    c_min[0] = (
        cepstrum[0]
    )


    c_min[
        1:nfft // 2
    ] = (
        2.0
        *
        cepstrum[
            1:nfft // 2
        ]
    )


    c_min[
        nfft // 2
    ] = (
        cepstrum[
            nfft // 2
        ]
    )


    H_min = np.exp(

        np.fft.fft(
            c_min
        )

    )


    h = np.fft.ifft(
        H_min
    ).real


    h = h[
        :taps
    ]


    # Normalize DC gain.

    h = (
        h
        /
        np.sum(h)
    )


    return (
        h,
        f,
        il_db
    )


# ============================================================


def fft_convolve_truncate(
    x,
    h
):

    """
    FFT convolution.

    Output is truncated back to the original waveform length.
    """

    n_full = (
        len(x)
        +
        len(h)
        -
        1
    )


    nfft = (
        1
        <<
        (
            n_full
            -
            1
        ).bit_length()
    )


    X = np.fft.rfft(
        x,
        nfft
    )


    H = np.fft.rfft(
        h,
        nfft
    )


    y = np.fft.irfft(
        X * H,
        nfft
    )


    y = y[
        :n_full
    ]


    return y[
        :len(x)
    ]


# ============================================================
# 3. BEHAVIORAL FEC
# ============================================================


def behavioral_fec_encode(
    payload_bits,
    n=544
):

    """
    IMPORTANT:

    This is NOT a real FEC encoder.

    It only packs bits into n-bit behavioral codewords.

    There is no parity-generation or coding overhead here.

    The purpose is only to preserve codeword boundaries
    for system-level Pre-FEC -> Post-FEC analysis.
    """

    remainder = (
        len(payload_bits)
        %
        n
    )


    if remainder == 0:

        return (
            payload_bits.copy(),
            0
        )


    pad = (
        n
        -
        remainder
    )


    encoded = np.concatenate([

        payload_bits,

        np.zeros(
            pad,
            dtype=np.int8
        )

    ])


    return (
        encoded,
        pad
    )


# ============================================================


def behavioral_fec_decode(
    tx_bits,
    rx_bits,
    n=544,
    t=15
):

    """
    Behavioral bounded-distance FEC abstraction.

    If errors in a codeword:

        K <= t

    all errors are considered corrected.

    If:

        K > t

    the received erroneous codeword is left unchanged.

    NOT a real decoder.
    """

    n_codewords = (
        min(
            len(tx_bits),
            len(rx_bits)
        )
        //
        n
    )


    tx = (
        tx_bits[
            :n_codewords * n
        ]
        .reshape(
            n_codewords,
            n
        )
    )


    rx = (
        rx_bits[
            :n_codewords * n
        ]
        .reshape(
            n_codewords,
            n
        )
    )


    errors_per_cw = np.sum(
        tx != rx,
        axis=1
    )


    output = rx.copy()


    correctable = (
        errors_per_cw
        <=
        t
    )


    output[
        correctable
    ] = (
        tx[
            correctable
        ]
    )


    post_errors = int(

        np.sum(
            output
            !=
            tx
        )

    )


    cw_failure_rate = float(

        np.mean(
            ~correctable
        )

    )


    return (
        output.reshape(-1),
        errors_per_cw,
        post_errors,
        cw_failure_rate
    )


# ============================================================
# 4. PAM4 MAP / SLICE / UNMAP
# ============================================================


def pam4_map(
    bits,
    inner_level=0.85
):

    """
    Gray-coded PAM4:

        00 -> -3
        01 -> -inner
        11 -> +inner
        10 -> +3
    """

    pairs = bits.reshape(
        -1,
        2
    )


    result = np.empty(
        len(pairs),
        dtype=float
    )


    b0 = pairs[:, 0]

    b1 = pairs[:, 1]


    result[
        (b0 == 0)
        &
        (b1 == 0)
    ] = -3.0


    result[
        (b0 == 0)
        &
        (b1 == 1)
    ] = -inner_level


    result[
        (b0 == 1)
        &
        (b1 == 1)
    ] = +inner_level


    result[
        (b0 == 1)
        &
        (b1 == 0)
    ] = +3.0


    return result


# ============================================================


def pam4_slice(
    y,
    thresholds,
    inner_level=0.85
):

    y_array = np.asarray(
        y
    )


    result = np.empty_like(
        y_array,
        dtype=float
    )


    result[
        y_array
        <
        thresholds[0]
    ] = -3.0


    result[
        (y_array >= thresholds[0])
        &
        (y_array < thresholds[1])
    ] = -inner_level


    result[
        (y_array >= thresholds[1])
        &
        (y_array < thresholds[2])
    ] = +inner_level


    result[
        y_array
        >=
        thresholds[2]
    ] = +3.0


    if np.ndim(y) == 0:

        return result.item()


    return result


# ============================================================


def pam4_unmap(
    symbols,
    inner_level=0.85
):

    bits = np.empty(
        (
            len(symbols),
            2
        ),
        dtype=np.int8
    )


    bits[
        symbols == -3.0
    ] = [
        0,
        0
    ]


    bits[
        symbols == -inner_level
    ] = [
        0,
        1
    ]


    bits[
        symbols == +inner_level
    ] = [
        1,
        1
    ]


    bits[
        symbols == +3.0
    ] = [
        1,
        0
    ]


    return bits.reshape(-1)


# ============================================================
# 5. ADC
# ============================================================


def adc_model(
    x,
    bits=6,
    enob=5,
    fs_ratio=0.85,
    rng=None
):

    """
    ADC model:

      1. Determine full-scale
      2. Add internal ADC noise to emulate ENOB
      3. Clip
      4. Uniform quantization

    For 6-bit nominal / ENOB 5:

    Equivalent 5-bit quantization RMS noise is larger than
    ideal 6-bit quantization RMS noise.

    Extra ADC noise is selected so:

        total RMS ~ ENOB target.
    """

    if rng is None:

        rng = np.random.default_rng()


    input_peak = float(

        np.max(
            np.abs(x)
        )

    )


    full_scale = (
        fs_ratio
        *
        input_peak
    )


    delta = (

        2.0
        *
        full_scale
        /
        (
            2
            **
            bits
        )

    )


    ideal_quant_sigma = (

        delta
        /
        math.sqrt(12.0)

    )


    enob_delta = (

        2.0
        *
        full_scale
        /
        (
            2
            **
            enob
        )

    )


    target_quant_sigma = (

        enob_delta
        /
        math.sqrt(12.0)

    )


    adc_internal_sigma = math.sqrt(

        max(

            target_quant_sigma
            **
            2

            -

            ideal_quant_sigma
            **
            2,

            0.0

        )

    )


    noisy = (

        x
        +
        rng.normal(

            0.0,

            adc_internal_sigma,

            len(x)

        )

    )


    clip_mask = (

        np.abs(noisy)
        >
        full_scale

    )


    clipped = np.clip(

        noisy,

        -full_scale,

        +full_scale

    )


    quantized = (

        np.round(
            clipped
            /
            delta
        )

        *
        delta

    )


    quantized = np.clip(

        quantized,

        -full_scale,

        +full_scale

    )


    info = {

        "input_peak":
            input_peak,

        "full_scale":
            full_scale,

        "delta":
            delta,

        "adc_internal_sigma":
            adc_internal_sigma,

        "clip_rate":
            float(
                np.mean(
                    clip_mask
                )
            )

    }


    return (
        quantized,
        info
    )


# ============================================================
# 6. COARSE TIMING ALIGNMENT
# ============================================================


def coarse_align(
    rx,
    symbol_reference,
    sps,
    k0=200,
    ntrain=3000,
    search_samples=600
):

    """
    Coarse acquisition using training correlation.

    This is the coarse timing acquisition stage.

    The locked Early-Late CDR then handles:

        residual phase
        frequency offset
        tracking
    """

    ks = np.arange(

        k0,

        min(

            k0
            +
            ntrain,

            len(
                symbol_reference
            )
            -
            2

        )

    )


    best_corr = -1.0

    best_offset = 0


    for offset in range(
        search_samples
    ):

        indices = (

            offset
            +
            ks
            *
            sps

        )


        valid = (

            indices
            <
            len(rx)

        )


        if (
            np.sum(valid)
            <
            100
        ):

            continue


        a = rx[
            indices[
                valid
            ]
        ]


        b = symbol_reference[
            ks[
                valid
            ]
        ]


        a0 = (
            a
            -
            np.mean(a)
        )


        b0 = (
            b
            -
            np.mean(b)
        )


        correlation = float(

            np.dot(
                a0,
                b0
            )

            /

            (
                np.linalg.norm(a0)
                *
                np.linalg.norm(b0)
                +
                1e-30
            )

        )


        if (
            correlation
            >
            best_corr
        ):

            best_corr = (
                correlation
            )

            best_offset = (
                offset
            )


    return (
        best_corr,
        best_offset
    )


# ============================================================
# 7. INTERPOLATION
# ============================================================


def linear_interpolate(
    x,
    position
):

    i = int(
        math.floor(
            position
        )
    )


    if (
        i < 0
        or
        i + 1 >= len(x)
    ):

        return np.nan


    frac = (
        position
        -
        i
    )


    return (

        (1.0 - frac)
        *
        x[i]

        +

        frac
        *
        x[i + 1]

    )


# ============================================================
# 8. SECOND-ORDER EARLY-LATE CDR
# ============================================================


def run_cdr(
    rx,
    n_symbols,
    sps,
    coarse_offset,
    ppm=50.0,
    kp=0.02,
    ki=2.5e-5,
    delta=1.0,
    average_length=32,
    latency=8,
    phase_step=0.25,
    initial_phase=0.8,
    rj_rms_ui=0.0,
    sj_pp_ui=0.0,
    sj_frequency_hz=0.0,
    symbol_rate_hz=56e9,
    jitter_seed=12345
):

    """
    Behavioral second-order Early-Late CDR.

    Free-running RX period:

        SPS * (1 + ppm)

    States:

        phase path      -> Kp
        frequency state -> Ki

    TED:

        error ~ (late - early) * center

    TED is normalized by average signal power.

    This normalization is only numerical scaling of the
    detector output. Kp/Ki themselves remain frozen.
    """

    free_running_step = (

        sps
        *
        (
            1.0
            +
            ppm
            *
            1e-6
        )

    )


    # --------------------------------------------------------
    # Timing-jitter sequence
    #
    # Positive data_jitter_samples means the transmitted eye
    # is delayed in time. The receiver therefore observes the
    # nominal waveform at:
    #
    #     sample_position - data_jitter_samples
    #
    # Early / center / late all share the same timing shift
    # within one UI. This is timing jitter, not amplitude noise.
    # --------------------------------------------------------

    jitter_rng = np.random.default_rng(
        jitter_seed
    )


    jitter_symbol_index = np.arange(
        n_symbols,
        dtype=float
    )


    rj_ui = jitter_rng.normal(
        loc=0.0,
        scale=rj_rms_ui,
        size=n_symbols
    )


    sj_ui = (
        0.5
        *
        sj_pp_ui
        *
        np.sin(
            2.0
            *
            np.pi
            *
            sj_frequency_hz
            *
            jitter_symbol_index
            /
            symbol_rate_hz
        )
    )


    data_jitter_ui = (
        rj_ui
        +
        sj_ui
    )


    data_jitter_samples = (
        data_jitter_ui
        *
        sps
    )


    position_state = (

        coarse_offset
        +
        initial_phase

    )


    frequency_state = 0.0


    # TED normalization

    ted_power = float(

        np.mean(
            rx ** 2
        )

        +
        1e-12

    )


    error_history = deque(
        maxlen=average_length
    )


    error_sum = 0.0


    delay_line = deque(

        [0.0]
        *
        latency

    )


    samples = []

    positions = []

    average_errors = []

    frequency_states = []


    for symbol_index in range(
        n_symbols
    ):

        # Finite phase interpolator resolution

        sample_position = (

            round(

                position_state
                /
                phase_step

            )

            *
            phase_step

        )


        waveform_position = (

            sample_position
            -
            data_jitter_samples[
                symbol_index
            ]

        )


        center = linear_interpolate(

            rx,

            waveform_position

        )


        early = linear_interpolate(

            rx,

            waveform_position
            -
            delta

        )


        late = linear_interpolate(

            rx,

            waveform_position
            +
            delta

        )


        if not np.isfinite(

            center
            +
            early
            +
            late

        ):

            break


        raw_error = (

            (late - early)
            *
            center
            /
            ted_power

        )


        # Feedback latency

        if latency > 0:

            delay_line.append(
                raw_error
            )

            delayed_error = (

                delay_line.popleft()

            )

        else:

            delayed_error = (
                raw_error
            )


        # Moving-average TED

        if (
            len(
                error_history
            )
            ==
            average_length
        ):

            error_sum -= (
                error_history[0]
            )


        error_history.append(
            delayed_error
        )


        error_sum += (
            delayed_error
        )


        average_error = (

            error_sum
            /
            len(
                error_history
            )

        )


        # Integral / frequency path

        frequency_state += (

            ki
            *
            average_error

        )


        # Advance sampling phase

        position_state += (

            free_running_step

            +

            frequency_state

            +

            kp
            *
            average_error

        )


        samples.append(
            center
        )


        positions.append(
            sample_position
        )


        average_errors.append(
            average_error
        )


        frequency_states.append(
            frequency_state
        )


    samples = np.asarray(
        samples
    )


    positions = np.asarray(
        positions
    )


    average_errors = np.asarray(
        average_errors
    )


    frequency_states = np.asarray(
        frequency_states
    )


    symbol_indices = np.arange(
        len(samples)
    )


    ideal_positions = (

        coarse_offset

        +

        symbol_indices
        *
        sps

    )


    # Residual timing is measured relative to the actual
    # jittered data-eye center.

    residual_timing_ui = (

        positions
        -
        ideal_positions
        -
        data_jitter_samples[
            :len(positions)
        ]

    ) / sps


    return (

        samples,

        residual_timing_ui,

        average_errors,

        frequency_states

    )


# ============================================================
# 9. FFE RESOURCE CONSTRAINT
# ============================================================


def constrain_ffe(
    w_pre,
    w_post,
    radius_max
):

    radius = math.hypot(

        w_pre,

        w_post

    )


    if (
        radius
        <=
        radius_max
    ):

        return (
            w_pre,
            w_post,
            False
        )


    scale = (

        radius_max
        /
        radius

    )


    return (

        w_pre
        *
        scale,

        w_post
        *
        scale,

        True

    )


# ============================================================
# 10. THRESHOLD CALIBRATION
# ============================================================


def calibrate_thresholds(
    y,
    truth,
    inner_level=0.85
):

    levels = np.array([

        -3.0,

        -inner_level,

        +inner_level,

        +3.0

    ])


    means = []

    stds = []


    for level in levels:

        values = y[
            truth
            ==
            level
        ]


        means.append(

            float(
                np.mean(values)
            )

        )


        stds.append(

            float(
                np.std(
                    values,
                    ddof=1
                )
            )

        )


    means = np.asarray(
        means
    )


    stds = np.asarray(
        stds
    )


    thresholds = (

        0.5
        *
        (
            means[:-1]
            +
            means[1:]
        )

    )


    return (

        thresholds,
        means,
        stds

    )


# ============================================================
# 11. FFE / DFE TRAINING
# ============================================================


def train_equalizer(
    x,
    truth,
    train_start,
    train_end,
    dd_end,
    inner_level=0.85
):

    """
    Architecture:

        3-tap FFE:
            [w_pre, 1, w_post]

        3-tap DFE:
            [b1, b2, b3]

    Flow:

        Training
        -> DD adaptation
        -> Final threshold calibration
        -> Freeze
    """

    ffe_radius_max = math.sqrt(

        10.0
        **
        (
            FFE_NOISE_BUDGET_DB
            /
            10.0
        )

        -
        1.0

    )


    w_pre = 0.0

    w_post = 0.0


    dfe = np.zeros(
        3
    )


    ffe_limit_hits = 0


    train_mid = (

        train_start
        +
        train_end

    ) // 2


    training_outputs = []

    training_truth = []


    # --------------------------------------------------------
    # Known-symbol training
    # --------------------------------------------------------

    for i in range(

        max(
            train_start,
            3
        ),

        min(
            train_end,
            len(x) - 1
        )

    ):

        previous_symbols = np.array([

            truth[i - 1],

            truth[i - 2],

            truth[i - 3]

        ])


        ffe_output = (

            w_pre
            *
            x[i + 1]

            +

            x[i]

            +

            w_post
            *
            x[i - 1]

        )


        y = (

            ffe_output

            +

            np.dot(

                dfe,

                previous_symbols

            )

        )


        error = (

            truth[i]
            -
            y

        )


        # FFE LMS

        w_pre += (

            MU_FFE_TRAIN

            *
            error

            *
            x[i + 1]

        )


        w_post += (

            MU_FFE_TRAIN

            *
            error

            *
            x[i - 1]

        )


        (
            w_pre,
            w_post,
            hit_limit

        ) = constrain_ffe(

            w_pre,
            w_post,
            ffe_radius_max

        )


        ffe_limit_hits += int(
            hit_limit
        )


        # DFE training:
        #
        # Fast first half,
        # slower second half.

        if (
            i
            <
            train_mid
        ):

            mu_dfe = (
                MU_DFE_FAST
            )

        else:

            mu_dfe = (
                MU_DFE_SLOW
            )


        dfe += (

            mu_dfe

            *
            error

            *
            previous_symbols

        )


        # Use latter half for initial threshold estimate.

        if (
            i
            >
            train_mid
        ):

            training_outputs.append(
                y
            )

            training_truth.append(
                truth[i]
            )


    training_outputs = np.asarray(
        training_outputs
    )


    training_truth = np.asarray(
        training_truth
    )


    (
        thresholds,
        _,
        _

    ) = calibrate_thresholds(

        training_outputs,

        training_truth,

        inner_level

    )


    # --------------------------------------------------------
    # Decision-directed adaptation
    # --------------------------------------------------------

    previous_decisions = [

        truth[
            train_end - 1
        ],

        truth[
            train_end - 2
        ],

        truth[
            train_end - 3
        ]

    ]


    dd_outputs = []

    dd_truth = []


    for i in range(

        train_end,

        min(
            dd_end,
            len(x) - 1
        )

    ):

        previous = np.asarray(

            previous_decisions[
                :3
            ],

            dtype=float

        )


        ffe_output = (

            w_pre
            *
            x[i + 1]

            +

            x[i]

            +

            w_post
            *
            x[i - 1]

        )


        y = (

            ffe_output

            +

            np.dot(

                dfe,

                previous

            )

        )


        decision = pam4_slice(

            y,

            thresholds,

            inner_level

        )


        error = (

            decision
            -
            y

        )


        # FFE DD adaptation

        w_pre += (

            MU_FFE_DD

            *
            error

            *
            x[i + 1]

        )


        w_post += (

            MU_FFE_DD

            *
            error

            *
            x[i - 1]

        )


        (
            w_pre,
            w_post,
            hit_limit

        ) = constrain_ffe(

            w_pre,
            w_post,
            ffe_radius_max

        )


        ffe_limit_hits += int(
            hit_limit
        )


        # DFE DD adaptation

        dfe += (

            MU_DFE_DD

            *
            error

            *
            previous

        )


        previous_decisions = [

            decision,

            previous_decisions[0],

            previous_decisions[1]

        ]


        dd_outputs.append(
            y
        )


        dd_truth.append(
            truth[i]
        )


    dd_outputs = np.asarray(
        dd_outputs
    )


    dd_truth = np.asarray(
        dd_truth
    )


    # --------------------------------------------------------
    # Final threshold calibration
    #
    # Behavioral training-assisted calibration:
    # true labels are used here because this is system-level
    # simulation.
    #
    # Real hardware could use:
    # training patterns / histograms / background loops.
    # --------------------------------------------------------

    calibration_length = max(

        1000,

        len(dd_outputs)
        //
        2

    )


    (
        thresholds,
        calibration_means,
        calibration_stds

    ) = calibrate_thresholds(

        dd_outputs[
            -calibration_length:
        ],

        dd_truth[
            -calibration_length:
        ],

        inner_level

    )


    return {

        "w_pre":
            float(
                w_pre
            ),

        "w_post":
            float(
                w_post
            ),

        "dfe":
            dfe.copy(),

        "thresholds":
            thresholds.copy(),

        "means":
            calibration_means.copy(),

        "stds":
            calibration_stds.copy(),

        "ffe_limit_hits":
            int(
                ffe_limit_hits
            ),

        "ffe_radius_max":
            float(
                ffe_radius_max
            )

    }


# ============================================================
# 12. FROZEN EQ VALIDATION
# ============================================================


def validate_equalizer(
    x,
    truth,
    start,
    end,
    eq_state,
    inner_level=0.85
):

    """
    FFE / DFE / thresholds are frozen.

    DFE feedback during validation is fully
    decision-directed.

    Only the initial three-symbol DFE state is seeded
    from known preceding symbols.
    """

    w_pre = (
        eq_state[
            "w_pre"
        ]
    )


    w_post = (
        eq_state[
            "w_post"
        ]
    )


    dfe = (
        eq_state[
            "dfe"
        ]
    )


    thresholds = (
        eq_state[
            "thresholds"
        ]
    )


    previous_decisions = [

        truth[
            start - 1
        ],

        truth[
            start - 2
        ],

        truth[
            start - 3
        ]

    ]


    outputs = []

    decisions = []


    for i in range(

        start,

        min(
            end,
            len(x) - 1
        )

    ):

        previous = np.asarray(

            previous_decisions[
                :3
            ],

            dtype=float

        )


        ffe_output = (

            w_pre
            *
            x[i + 1]

            +

            x[i]

            +

            w_post
            *
            x[i - 1]

        )


        y = (

            ffe_output

            +

            np.dot(

                dfe,

                previous

            )

        )


        decision = pam4_slice(

            y,

            thresholds,

            inner_level

        )


        outputs.append(
            y
        )


        decisions.append(
            decision
        )


        previous_decisions = [

            decision,

            previous_decisions[0],

            previous_decisions[1]

        ]


    return (

        np.asarray(
            outputs
        ),

        np.asarray(
            decisions
        )

    )


# ============================================================
# 13. STATISTICS
# ============================================================


def wilson_interval(
    k,
    n,
    z=1.959963984540054
):

    if n == 0:

        return (
            np.nan,
            np.nan
        )


    p = (
        k
        /
        n
    )


    denominator = (

        1.0
        +
        z
        *
        z
        /
        n

    )


    center = (

        p
        +
        z
        *
        z
        /
        (
            2.0
            *
            n
        )

    ) / denominator


    half = (

        z
        *
        math.sqrt(

            p
            *
            (
                1.0
                -
                p
            )
            /
            n

            +

            z
            *
            z
            /
            (
                4.0
                *
                n
                *
                n
            )

        )
        /
        denominator

    )


    return (

        max(
            0.0,
            center - half
        ),

        min(
            1.0,
            center + half
        )

    )


# ============================================================


def zero_error_upper_95(
    n
):

    return (

        1.0

        -

        0.05
        **
        (
            1.0
            /
            n
        )

    )


# ============================================================


def error_rate_report(
    errors,
    total
):

    if errors == 0:

        upper = zero_error_upper_95(
            total
        )


        return (

            f"0 observed errors / {total:,}; "
            f"95% upper = {upper:.3e}"

        )


    lower, upper = wilson_interval(

        errors,
        total

    )


    return (

        f"{errors:,}/{total:,} "
        f"= {errors / total:.6e}; "
        f"95% Wilson CI "
        f"[{lower:.3e}, {upper:.3e}]"

    )


# ============================================================


def statistical_upper_95(
    errors,
    total
):

    if errors == 0:

        return zero_error_upper_95(
            total
        )


    _, upper = wilson_interval(

        errors,
        total

    )


    return upper


# ============================================================


def maximum_error_burst(
    error_flags
):

    current = 0

    maximum = 0


    for is_error in error_flags:

        if is_error:

            current += 1

            maximum = max(

                maximum,
                current

            )

        else:

            current = 0


    return maximum


# ============================================================
# ============================================================
#
# START SIMULATION
#
# ============================================================
# ============================================================


print()

print(
    "=" * 112
)

print(
    "PROJECT 10 - FINAL INTEGRATED SERDES SIMULATOR"
)

print(
    f"CASE: {ACTIVE_CASE['label']} + NOMINAL RJ/SJ"
)

print(
    "=" * 112
)

print()


# ============================================================
# 14. GENERATE BEHAVIORAL FEC-CODED BITSTREAM
# ============================================================

payload_bits = rng.integers(

    0,

    2,

    N_TOTAL_CW
    *
    FEC_N,

    dtype=np.int8

)


(
    tx_bits,
    fec_padding

) = behavioral_fec_encode(

    payload_bits,

    FEC_N

)


print(
    f"Total behavioral FEC codewords = {N_TOTAL_CW}"
)

print(
    f"Total transmitted bits         = {len(tx_bits):,}"
)

print(
    f"FEC padding                     = {fec_padding} bits"
)

print()


# ============================================================
# 15. PAM4 + RLM
# ============================================================

tx_symbols = pam4_map(

    tx_bits,

    INNER_LEVEL

)


print(
    f"PAM4 symbols                    = {len(tx_symbols):,}"
)

print(
    f"Symbol rate                     = {RS / 1e9:.1f} GBd"
)

print(
    f"Raw coded bit rate              = {2 * RS / 1e9:.1f} Gb/s"
)

print(
    f"UI                              = {UI * 1e12:.4f} ps"
)

print()


# ============================================================
# 16. TX FIR
# ============================================================

previous_symbol = np.concatenate([

    [0.0],

    tx_symbols[:-1]

])


tx_fir_symbols = (

    TX_FIR_MAIN
    *
    tx_symbols

    +

    TX_FIR_POST
    *
    previous_symbol

)


# ============================================================
# 17. OVERSAMPLING
# ============================================================

tx_waveform = np.repeat(

    tx_fir_symbols,

    SPS

)


# ============================================================
# 18. TX BANDWIDTH
# ============================================================

tx_waveform = first_order_lpf(

    tx_waveform,

    TX_BW_HZ,

    FSAMP

)


# ============================================================
# 19. CHANNEL
# ============================================================

(
    channel_h,
    channel_frequency,
    channel_il_db

) = build_minimum_phase_channel(

    FSAMP,

    taps=CHANNEL_FIR_TAPS

)


channel_delay_samples = int(

    round(

        CHANNEL_DELAY_S
        *
        FSAMP

    )

)


channel_with_delay = np.concatenate([

    np.zeros(
        channel_delay_samples
    ),

    channel_h

])


rx_waveform = fft_convolve_truncate(

    tx_waveform,

    channel_with_delay

)


# ============================================================
# 20. SELECTABLE CHANNEL / SI STRESS
#
# Nominal RJ/SJ are always enabled inside the CDR.
# Channel/SI stress is selected by SIM_CASE at the top.
#
# Important modeling limits:
#   - Synthetic minimum-phase channel, not measured S-parameter.
#   - Crosstalk is a behavioral FEXT-like delayed-copy proxy.
#   - The notch is a Gaussian magnitude notch.
# ============================================================

reflection_amplitude = ACTIVE_CASE["reflection_amplitude"]
reflection_delay_ui = ACTIVE_CASE["reflection_delay_ui"]
notch_center_hz = ACTIVE_CASE["notch_center_hz"]
notch_depth_db = ACTIVE_CASE["notch_depth_db"]
notch_fwhm_hz = ACTIVE_CASE["notch_fwhm_hz"]
crosstalk_db = ACTIVE_CASE["crosstalk_db"]

rx_stress = rx_waveform.copy()


# ------------------------------------------------------------
# Reflection
# ------------------------------------------------------------

if reflection_amplitude > 0.0:

    reflection_delay_samples = (
        reflection_delay_ui
        *
        SPS
    )

    base_waveform = rx_stress.copy()

    rx_stress[
        reflection_delay_samples:
    ] += (
        reflection_amplitude
        *
        base_waveform[
            :-reflection_delay_samples
        ]
    )


# ------------------------------------------------------------
# Gaussian magnitude notch
# ------------------------------------------------------------

if notch_depth_db > 0.0:

    freq_notch = np.fft.rfftfreq(
        len(rx_stress),
        d=1.0 / FSAMP
    )

    notch_sigma_hz = (
        notch_fwhm_hz
        /
        (
            2.0
            *
            np.sqrt(
                2.0
                *
                np.log(2.0)
            )
        )
    )

    notch_min_gain = (
        10.0
        **
        (
            -notch_depth_db
            /
            20.0
        )
    )

    gaussian_shape = np.exp(
        -0.5
        *
        (
            (
                freq_notch
                -
                notch_center_hz
            )
            /
            notch_sigma_hz
        )
        **
        2
    )

    notch_response = (
        1.0
        -
        (
            1.0
            -
            notch_min_gain
        )
        *
        gaussian_shape
    )

    RX_F = np.fft.rfft(
        rx_stress
    )

    rx_stress = np.fft.irfft(
        RX_F
        *
        notch_response,
        n=len(rx_stress)
    )


# ------------------------------------------------------------
# Behavioral FEXT-like crosstalk
# ------------------------------------------------------------

if crosstalk_db is not None:

    crosstalk_ratio = (
        10.0
        **
        (
            crosstalk_db
            /
            20.0
        )
    )

    aggressor_shift_ui = 137

    aggressor_shift_samples = (
        aggressor_shift_ui
        *
        SPS
    )

    aggressor = np.zeros_like(
        rx_stress
    )

    aggressor[
        aggressor_shift_samples:
    ] = rx_stress[
        :-aggressor_shift_samples
    ]

    victim_rms = np.sqrt(
        np.mean(
            rx_stress ** 2
        )
    )

    aggressor_rms = np.sqrt(
        np.mean(
            aggressor ** 2
        )
    )

    if aggressor_rms > 0.0:
        aggressor *= (
            crosstalk_ratio
            *
            victim_rms
            /
            aggressor_rms
        )

    rx_stress = (
        rx_stress
        +
        aggressor
    )


rx_waveform = rx_stress


print()
print("=" * 112)
print("ACTIVE VERIFICATION CASE")
print("=" * 112)
print()
print(f"Case                            = {ACTIVE_CASE['label']}")
print(f"Frequency offset                = {FREQ_OFFSET_PPM:+.1f} ppm")
print(f"Nominal RJ                      = {RJ_RMS_UI:.4f} UI RMS")
print(f"Nominal SJ                      = {SJ_PP_UI:.4f} UIpp @ {SJ_FREQUENCY_HZ / 1e6:.1f} MHz")
print(f"Reflection                      = {reflection_amplitude * 100:.1f}% @ +{reflection_delay_ui} UI")
print(f"Notch                           = {notch_center_hz / 1e9:.1f} GHz / {notch_depth_db:.1f} dB / {notch_fwhm_hz / 1e9:.1f} GHz FWHM")
print(f"Crosstalk                       = {crosstalk_db if crosstalk_db is not None else 'OFF'} dB RMS")
print()

nyquist_hz = (
    RS
    /
    2.0
)


nyquist_il_db = (

    1.1
    *
    math.sqrt(
        nyquist_hz
        /
        1e9
    )

    +

    0.22
    *
    (
        nyquist_hz
        /
        1e9
    )

)


print(
    "=" * 112
)

print(
    "CHANNEL"
)

print(
    "=" * 112
)

print()

print(
    f"Nyquist frequency               = {nyquist_hz / 1e9:.2f} GHz"
)

print(
    f"Channel loss @ Nyquist          = {nyquist_il_db:.3f} dB"
)

print(
    f"Propagation delay               = {CHANNEL_DELAY_S * 1e9:.3f} ns"
)

print(
    f"Propagation delay               = {channel_delay_samples} samples"
)

print()


# ============================================================
# 20. RX BANDWIDTH
# ============================================================

rx_waveform = first_order_lpf(

    rx_waveform,

    RX_BW_HZ,

    FSAMP

)


# ============================================================
# 21. CTLE
# ============================================================

(
    rx_waveform,
    ctle_pole_hz

) = ctle_filter(

    rx_waveform,

    CTLE_BOOST_DB,

    CTLE_ZERO_HZ,

    FSAMP

)


print(
    f"CTLE zero                       = {CTLE_ZERO_HZ / 1e9:.3f} GHz"
)

print(
    f"CTLE pole                       = {ctle_pole_hz / 1e9:.3f} GHz"
)

print(
    f"CTLE HF boost                   = {CTLE_BOOST_DB:.2f} dB"
)

print()


# ============================================================
# 22. RX OFFSET
# ============================================================

rx_with_offset = (

    rx_waveform

    +

    RX_OFFSET

)


# ============================================================
# 23. OFFSET CALIBRATION
# ============================================================

calibration_start_sample = (

    channel_delay_samples

    +

    200
    *
    SPS

)


offset_estimate = float(

    np.mean(

        rx_with_offset[
            calibration_start_sample:
        ]

    )

)


rx_offset_calibrated = (

    rx_with_offset

    -

    offset_estimate

)


print(
    "=" * 112
)

print(
    "RX ANALOG FRONT-END"
)

print(
    "=" * 112
)

print()

print(
    f"Injected RX offset              = {RX_OFFSET:+.6f}"
)

print(
    f"Estimated RX offset             = {offset_estimate:+.6f}"
)

print(
    f"Residual offset                 = {RX_OFFSET - offset_estimate:+.6f}"
)

print()


# ============================================================
# 24. AGC
# ============================================================

ideal_rlm_rms = math.sqrt(

    (
        3.0 ** 2

        +

        INNER_LEVEL ** 2

        +

        INNER_LEVEL ** 2

        +

        3.0 ** 2
    )

    /
    4.0

)


agc_gain = (

    ideal_rlm_rms

    /

    (
        np.std(

            rx_offset_calibrated[
                calibration_start_sample:
            ]

        )

        +

        1e-12

    )

)


rx_agc = (

    rx_offset_calibrated

    *
    agc_gain

)


print(
    f"AGC target RMS                  = {ideal_rlm_rms:.6f}"
)

print(
    f"AGC gain                        = {agc_gain:.6f}"
)

print()


# ============================================================
# 25. ADC
# ============================================================

(
    rx_adc,
    adc_info

) = adc_model(

    rx_agc,

    bits=ADC_BITS,

    enob=ADC_ENOB,

    fs_ratio=ADC_FS_RATIO,

    rng=rng

)


print(
    "=" * 112
)

print(
    "ADC"
)

print(
    "=" * 112
)

print()

print(
    f"Nominal ADC bits                = {ADC_BITS}"
)

print(
    f"Target ENOB                     = {ADC_ENOB}"
)

print(
    f"ADC input peak                  = {adc_info['input_peak']:.6f}"
)

print(
    f"ADC full-scale                  = +/- {adc_info['full_scale']:.6f}"
)

print(
    f"ADC quantization step           = {adc_info['delta']:.6f}"
)

print(
    f"ADC internal noise sigma        = {adc_info['adc_internal_sigma']:.6f}"
)

print(
    f"ADC clipping rate               = {adc_info['clip_rate']:.6f}"
)

print()


# ============================================================
# 26. COARSE TIMING ACQUISITION
# ============================================================

(
    coarse_correlation,
    coarse_offset

) = coarse_align(

    rx_adc,

    tx_symbols,

    SPS,

    search_samples=(
        channel_delay_samples
        +
        128
    )

)


print(
    "=" * 112
)

print(
    "TIMING ACQUISITION / CDR"
)

print(
    "=" * 112
)

print()

print(
    f"Coarse timing offset            = {coarse_offset} samples"
)

print(
    f"Coarse training correlation     = {coarse_correlation:.6f}"
)

print()


# ============================================================
# 27. SECOND-ORDER CDR
# ============================================================

(
    cdr_samples,
    residual_timing_ui,
    ted_error,
    cdr_frequency_state

) = run_cdr(

    rx_adc,

    len(
        tx_symbols
    ),

    SPS,

    coarse_offset,

    ppm=FREQ_OFFSET_PPM,

    kp=CDR_KP,

    ki=CDR_KI,

    delta=TED_DELTA_SAMPLES,

    average_length=TED_AVG_UI,

    latency=CDR_LATENCY_UI,

    phase_step=PHASE_STEP_SAMPLE,

    initial_phase=INITIAL_PHASE_SAMPLE,

    rj_rms_ui=RJ_RMS_UI,

    sj_pp_ui=SJ_PP_UI,

    sj_frequency_hz=SJ_FREQUENCY_HZ,

    symbol_rate_hz=RS,

    jitter_seed=JITTER_SEED

)


# ============================================================
# 28. DEFINE TRAINING / DD / VALIDATION REGIONS
# ============================================================

acquisition_end = (

    N_ACQ_CW

    *
    SYMBOLS_PER_CODEWORD

)


training_end = (

    acquisition_end

    +

    N_TRAIN_CW

    *
    SYMBOLS_PER_CODEWORD

)


dd_end = (

    training_end

    +

    N_DD_CW

    *
    SYMBOLS_PER_CODEWORD

)


validation_end = (

    dd_end

    +

    N_VALID_CW

    *
    SYMBOLS_PER_CODEWORD

)


cdr_measure_start = (
    acquisition_end
)


cdr_measure_end = (
    dd_end
)


cdr_frequency_ppm = (

    np.mean(

        cdr_frequency_state[
            cdr_measure_start:
            cdr_measure_end
        ]

    )

    /
    SPS

    *
    1e6

)


cdr_timing_bias = float(

    np.mean(

        residual_timing_ui[
            cdr_measure_start:
            cdr_measure_end
        ]

    )

)


cdr_timing_rms = float(

    np.std(

        residual_timing_ui[
            cdr_measure_start:
            cdr_measure_end
        ]

    )

)


cdr_max_timing_error = float(

    np.max(

        np.abs(

            residual_timing_ui[
                cdr_measure_start:
                cdr_measure_end
            ]

        )

    )

)


cdr_slip_proxy = bool(

    np.any(

        np.abs(

            residual_timing_ui[
                cdr_measure_start:
                cdr_measure_end
            ]

        )

        >=
        0.5

    )

)


print(
    f"Injected frequency offset       = {FREQ_OFFSET_PPM:+.3f} ppm"
)

print(
    f"Nominal RJ                      = {RJ_RMS_UI:.4f} UI RMS"
)

print(
    f"Nominal SJ                      = {SJ_PP_UI:.4f} UIpp @ "
    f"{SJ_FREQUENCY_HZ / 1e6:.1f} MHz"
)

print(
    f"Mean CDR frequency correction   = {cdr_frequency_ppm:+.3f} ppm"
)

print(
    f"Timing bias                     = {cdr_timing_bias:+.6f} UI"
)

print(
    f"Timing RMS                      = {cdr_timing_rms:.6f} UI"
)

print(
    f"Max |timing error|              = {cdr_max_timing_error:.6f} UI"
)

print(
    f"0.5-UI slip proxy               = {cdr_slip_proxy}"
)

print()


# ============================================================
# 29. FFE + DFE TRAINING / DD
# ============================================================

eq_state = train_equalizer(

    cdr_samples,

    tx_symbols,

    acquisition_end,

    training_end,

    dd_end,

    INNER_LEVEL

)


w_pre = (
    eq_state[
        "w_pre"
    ]
)


w_post = (
    eq_state[
        "w_post"
    ]
)


dfe_taps = (
    eq_state[
        "dfe"
    ]
)


thresholds = (
    eq_state[
        "thresholds"
    ]
)


ffe_side_radius = math.hypot(

    w_pre,

    w_post

)


ffe_noise_penalty_db = (

    10.0

    *
    math.log10(

        1.0

        +

        w_pre ** 2

        +

        w_post ** 2

    )

)


print(
    "=" * 112
)

print(
    "RX EQUALIZATION"
)

print(
    "=" * 112
)

print()

print(
    "FFE:"
)

print(
    f"  w_pre                         = {w_pre:+.8f}"
)

print(
    f"  main                          = {1.0:+.8f}"
)

print(
    f"  w_post                        = {w_post:+.8f}"
)

print(
    f"  side-tap magnitude            = {ffe_side_radius:.8f}"
)

print(
    f"  allowed side magnitude        = {eq_state['ffe_radius_max']:.8f}"
)

print(
    f"  noise penalty                 = {ffe_noise_penalty_db:.6f} dB"
)

print(
    f"  budget-hit count              = {eq_state['ffe_limit_hits']}"
)

print()

print(
    "DFE:"
)

print(
    f"  b1                            = {dfe_taps[0]:+.8f}"
)

print(
    f"  b2                            = {dfe_taps[1]:+.8f}"
)

print(
    f"  b3                            = {dfe_taps[2]:+.8f}"
)

print(
    f"  sum |b|                       = {np.sum(np.abs(dfe_taps)):.8f}"
)

print()

print(
    "Final thresholds:"
)

print(
    f"  T0                            = {thresholds[0]:+.8f}"
)

print(
    f"  T1                            = {thresholds[1]:+.8f}"
)

print(
    f"  T2                            = {thresholds[2]:+.8f}"
)

print()


# ============================================================
# 30. FREEZE EQ AND RUN VALIDATION
# ============================================================

(
    validation_output,
    validation_decisions

) = validate_equalizer(

    cdr_samples,

    tx_symbols,

    dd_end,

    validation_end,

    eq_state,

    INNER_LEVEL

)


validation_symbol_truth = (

    tx_symbols[
        dd_end:
        dd_end
        +
        len(
            validation_output
        )
    ]

)


rx_validation_bits = pam4_unmap(

    validation_decisions,

    INNER_LEVEL

)


tx_validation_bits = (

    tx_bits[
        2 * dd_end:
        2 * dd_end
        +
        len(
            rx_validation_bits
        )
    ]

)


# ============================================================
# 31. PRE-FEC BER
# ============================================================

pre_fec_error_flags = (

    rx_validation_bits

    !=

    tx_validation_bits

)


pre_fec_errors = int(

    np.sum(
        pre_fec_error_flags
    )

)


pre_fec_total = (
    len(
        tx_validation_bits
    )
)


pre_fec_upper95 = statistical_upper_95(

    pre_fec_errors,

    pre_fec_total

)


pre_fec_max_burst = maximum_error_burst(

    pre_fec_error_flags

)


# ============================================================
# 32. BEHAVIORAL FEC DECODER
# ============================================================

(
    post_fec_bits,
    errors_per_codeword,
    post_fec_errors,
    codeword_failure_rate

) = behavioral_fec_decode(

    tx_validation_bits,

    rx_validation_bits,

    FEC_N,

    FEC_T

)


post_fec_total = (
    len(
        post_fec_bits
    )
)


post_fec_upper95 = statistical_upper_95(

    post_fec_errors,

    post_fec_total

)


# ============================================================
# 33. FINAL VERTICAL MARGIN
# ============================================================

(
    _,
    validation_means,
    validation_stds

) = calibrate_thresholds(

    validation_output,

    validation_symbol_truth,

    INNER_LEVEL

)


eye_names = [

    "Lower",

    "Middle",

    "Upper"

]


eye_results = []


for eye in range(3):

    lower_mean = (
        validation_means[
            eye
        ]
    )


    upper_mean = (
        validation_means[
            eye + 1
        ]
    )


    lower_std = (
        validation_stds[
            eye
        ]
    )


    upper_std = (
        validation_stds[
            eye + 1
        ]
    )


    threshold = (
        thresholds[
            eye
        ]
    )


    lower_margin = (

        threshold

        -

        lower_mean

    )


    upper_margin = (

        upper_mean

        -

        threshold

    )


    lower_q = (

        lower_margin

        /
        lower_std

    )


    upper_q = (

        upper_margin

        /
        upper_std

    )


    worst_q = min(

        lower_q,

        upper_q

    )


    eye_results.append({

        "name":
            eye_names[eye],

        "spacing":
            upper_mean
            -
            lower_mean,

        "lower_margin":
            lower_margin,

        "upper_margin":
            upper_margin,

        "lower_q":
            lower_q,

        "upper_q":
            upper_q,

        "worst_q":
            worst_q

    })


overall_worst_q = min(

    item[
        "worst_q"
    ]

    for item in eye_results

)


# ============================================================
# 34. FINAL REPORT
# ============================================================

print(
    "=" * 112
)

print(
    f"FINAL VALIDATION - {ACTIVE_CASE['label']}"
)

print(
    "=" * 112
)

print()

print(
    f"Validation symbols              = {len(validation_output):,}"
)

print(
    f"Validation bits                 = {pre_fec_total:,}"
)

print()


print(
    "Final PAM4 cluster statistics:"
)

print()


for i, level in enumerate(
    PAM4_LEVELS
):

    print(

        f"  Level {level:+.2f}: "
        f"mean = {validation_means[i]:+.8f}, "
        f"std = {validation_stds[i]:.8f}"

    )


print()

print(
    "Vertical eye margins:"
)

print()


for item in eye_results:

    print(

        f"  {item['name']:<7} "
        f"spacing = {item['spacing']:.6f}, "
        f"Q-left = {item['lower_q']:.4f}, "
        f"Q-right = {item['upper_q']:.4f}, "
        f"worst-Q = {item['worst_q']:.4f}"

    )


print()

print(
    f"Overall worst vertical Q        = {overall_worst_q:.6f}"
)

print()


print(
    "Pre-FEC:"
)

print(
    f"  {error_rate_report(pre_fec_errors, pre_fec_total)}"
)

print(
    f"  Maximum observed bit burst    = {pre_fec_max_burst}"
)

print()


print(
    "Behavioral FEC:"
)

print(
    f"  Codeword length               = {FEC_N}"
)

print(
    f"  Correction capability         = {FEC_T}"
)

print(
    f"  Mean errors / CW              = {np.mean(errors_per_codeword):.6f}"
)

print(
    f"  P99 errors / CW               = {np.percentile(errors_per_codeword, 99):.3f}"
)

print(
    f"  Max errors / CW               = {np.max(errors_per_codeword)}"
)

print(
    f"  Codeword failure rate         = {codeword_failure_rate:.6e}"
)

print()


print(
    "Post-FEC:"
)

print(
    f"  {error_rate_report(post_fec_errors, post_fec_total)}"
)

print()


# ============================================================
# 35. CURRENT CASE STATUS
# ============================================================

vertical_status = (

    "PASS"

    if
    overall_worst_q
    >=
    3.0

    else
    "FAIL"

)


ffe_status = (

    "PASS"

    if
    ffe_noise_penalty_db
    <=
    FFE_NOISE_BUDGET_DB
    +
    1e-12

    else
    "FAIL"

)


cdr_status = (

    "PASS"

    if
    not
    cdr_slip_proxy

    else
    "FAIL"

)


post_fec_status = (

    "PASS"

    if
    post_fec_upper95
    <=
    1e-5

    else
    "NOT PROVEN / FAIL"

)


print(
    "=" * 112
)

print(
    f"PROJECT 10 FINAL CHECK - {ACTIVE_CASE['label']}"
)

print(
    "=" * 112
)

print()

print(
    f"CDR stability / no-slip         : {cdr_status}"
)

print(
    f"Vertical Q >= 3.0               : {vertical_status}"
)

print(
    f"FFE noise penalty <= 0.3 dB     : {ffe_status}"
)

print(
    f"Post-FEC <= 1e-5 @ 95% stat.    : {post_fec_status}"
)

print()

print(
    "Horizontal bathtub             : INHERITED Project 9; not rerun in this script"
)

print(
    "BER-qualified JTOL             : INHERITED Project 9; not rerun in this script"
)

print(
    "Behavioral FEC                 : system abstraction, not real codec"
)

case_status = (
    "PASS"
    if (
        cdr_status == "PASS"
        and vertical_status == "PASS"
        and ffe_status == "PASS"
        and post_fec_status == "PASS"
    )
    else
    "FAIL / OPEN"
)

print(
    f"Current case result             : {case_status}"
)

print()


# ============================================================
# 36. CHANNEL PLOT
# ============================================================

channel_plot_mask = (

    channel_frequency
    <=
    60e9

)


plt.figure(
    figsize=(9, 5)
)


plt.plot(

    channel_frequency[
        channel_plot_mask
    ]
    /
    1e9,

    channel_il_db[
        channel_plot_mask
    ]

)


plt.axvline(

    nyquist_hz
    /
    1e9,

    linestyle="--",

    label="28 GHz Nyquist"

)


plt.xlabel(
    "Frequency [GHz]"
)

plt.ylabel(
    "Insertion Loss Magnitude [dB]"
)

plt.title(
    "Project 10 Nominal Synthetic Channel"
)

plt.grid(
    True
)

plt.legend()

plt.tight_layout()

plt.show()


# ============================================================
# 37. CDR TIMING PLOT
# ============================================================

plot_start = acquisition_end

plot_end = min(

    plot_start
    +
    30000,

    len(
        residual_timing_ui
    )

)


plt.figure(
    figsize=(10, 5)
)


plt.plot(

    np.arange(
        plot_start,
        plot_end
    ),

    residual_timing_ui[
        plot_start:
        plot_end
    ]

)


plt.xlabel(
    "Symbol Index"
)

plt.ylabel(
    "Residual Timing Error [UI]"
)

plt.title(
    "Project 10 Nominal CDR Residual Timing"
)

plt.grid(
    True
)

plt.tight_layout()

plt.show()


# ============================================================
# 38. CDR FREQUENCY-CORRECTION PLOT
# ============================================================

plt.figure(
    figsize=(10, 5)
)


plt.plot(

    np.arange(
        plot_start,
        plot_end
    ),

    cdr_frequency_state[
        plot_start:
        plot_end
    ]

    /
    SPS

    *
    1e6

)


plt.axhline(

    -FREQ_OFFSET_PPM,

    linestyle="--",

    label="Ideal correction"

)


plt.xlabel(
    "Symbol Index"
)

plt.ylabel(
    "CDR Frequency Correction [ppm]"
)

plt.title(
    "Project 10 Nominal CDR Frequency Tracking"
)

plt.grid(
    True
)

plt.legend()

plt.tight_layout()

plt.show()


# ============================================================
# 39. FINAL PAM4 CLUSTER HISTOGRAM
# ============================================================

plt.figure(
    figsize=(10, 6)
)


for level in PAM4_LEVELS:

    values = validation_output[
        validation_symbol_truth
        ==
        level
    ]


    plt.hist(

        values,

        bins=100,

        density=True,

        alpha=0.45,

        label=f"TX level {level:+.2f}"

    )


for threshold in thresholds:

    plt.axvline(

        threshold,

        linestyle="--"

    )


plt.xlabel(
    "Equalized Slicer Input"
)

plt.ylabel(
    "Probability Density"
)

plt.title(
    "Project 10 Nominal PAM4 Clusters + Frozen Thresholds"
)

plt.grid(
    True
)

plt.legend()

plt.tight_layout()

plt.show()


# ============================================================
# 40. END
# ============================================================

print(
    "=" * 112
)

print(
    "PHASE 10.5E COMPLETE"
)

print(
    "=" * 112
)

print()

print(
    "Architecture was NOT retuned during validation."
)

print()

print(
    "Next phase:"
)

print(
    "PHASE 10.4 - LINK / MARGIN BUDGET"
)

print()
