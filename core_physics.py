# core_physics.py - Z-PETROL v7 | Single Source of Truth
# PROSPER-Style: Darcy + Vogel + Skin Tuning + Vasquez-Beggs + DAK + VLP
# RULES:
# 1. No Factor tuning. Tuning = Skin only.
# 2. No overwrite of Q_test. Q_test is measured.
# 3. No hardcoded well. All inputs passed in.
# 4. Vogel has 3 cases: Pr > Pb, Pr == Pb, Pr < Pb
# 5. No Hard Clip. Validation returns warnings, does not clip.
# 6. VLP lives HERE ONLY. Z2 / ZPro / ZESP call vlp_pwf(), they do NOT have their own VLP.
import numpy as np

# --- Validation - No Hard Clip ---
def validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth):
    """Returns list of (level, message). level = ERROR / WARNING / OK"""
    msgs = []
    if Pr is None or Pr <= 0:
        msgs.append(("ERROR", "Pr must be > 0 psi"))
    if Pb is None or Pb <= 0:
        msgs.append(("ERROR", "Pb must be > 0 psi"))
    if Q_test is not None and Q_test < 0:
        msgs.append(("ERROR", "Q_test cannot be negative"))
    if Pwf_test is not None and Pwf_test is not None and Pr is not None:
        if Pwf_test >= Pr:
            msgs.append(("ERROR", "Pwf_test must be < Pr. Otherwise Q_test should be 0."))
        if Pwf_test <= 0:
            msgs.append(("ERROR", "Pwf_test must be > 0 psi"))
    if Pr is not None and Pb is not None:
        if Pr < Pb:
            msgs.append(("WARNING", f"Pr ({Pr:.0f}) < Pb ({Pb:.0f}): Saturated reservoir - Pure Vogel. No Darcy segment."))
        elif Pr > Pb:
            msgs.append(("OK", f"Pr ({Pr:.0f}) > Pb ({Pb:.0f}): Undersaturated - Darcy above Pb + Vogel below Pb."))
    if GOR is not None and GOR > 10000:
        msgs.append(("WARNING", f"GOR {GOR:.0f} is very high - Gas well behavior. Vogel may be inaccurate."))
    if API is not None and API < 20:
        msgs.append(("WARNING", f"API {API:.0f} - Heavy oil. Viscosity is high, PI will be low."))
    if WC is not None and (WC < 0 or WC > 100):
        msgs.append(("ERROR", "WC must be 0 to 100 %"))
    if Depth is not None and Depth <= 0:
        msgs.append(("ERROR", "Depth must be > 0 ft"))
    if not msgs:
        msgs.append(("OK", "Inputs valid."))
    return msgs

def get_model_recommendation(Pr, Pb):
    if Pr is None or Pb is None:
        return "Unknown - Check Pr and Pb"
    if Pr > Pb:
        return "Darcy + Vogel (Composite) - Use Darcy above Pb, Vogel below Pb"
    elif Pr < Pb:
        return "Pure Vogel (Saturated) - No Darcy segment"
    else:
        return "Pure Vogel - Pr == Pb"

# --- Darcy ---
def darcy_pi(kh, Bo, mu, re_rw, S):
    """PI = kh / [141.2 * Bo * mu * (ln(re/rw) - 0.75 + S)]"""
    if kh <= 0 or Bo <= 0 or mu <= 0 or re_rw <= 1:
        return 0.0
    denom = 141.2 * Bo * mu * (np.log(re_rw) - 0.75 + S)
    if denom <= 0:
        return 0.0
    return float(kh / denom)

def pi_to_skin(kh, Bo, mu, re_rw, PI):
    """Inverse: given PI, find S. Used for tuning."""
    if PI is None or PI <= 0 or kh <= 0 or Bo <= 0 or mu <= 0 or re_rw is None or re_rw <= 1:
        return None
    term = kh / (141.2 * Bo * mu * PI)
    S = term - np.log(re_rw) + 0.75
    return float(S)

# --- Vogel - PROSPER - 3 Cases ---
def vogel_q(Pr, Pb, PI, Pwf):
    if Pr is None or Pr <= 0 or PI is None or PI <= 0:
        return 0.0
    if Pwf is None:
        Pwf = 0.0
    if Pwf >= Pr:
        return 0.0
    if Pwf < 0:
        Pwf = 0.0
    if Pb is not None and Pr > Pb and Pb > 0:
        if Pwf >= Pb:
            return float(PI * (Pr - Pwf))
        Qb = PI * (Pr - Pb)
        Qmax = Qb + PI * Pb / 1.8
        factor = 1 - 0.2 * (Pwf / Pb) - 0.8 * (Pwf / Pb) ** 2
        return float(Qb + (Qmax - Qb) * factor)
    Qmax = PI * Pr / 1.8
    factor = 1 - 0.2 * (Pwf / Pr) - 0.8 * (Pwf / Pr) ** 2
    return float(Qmax * factor)

def vogel_aof(Pr, Pb, PI):
    return float(vogel_q(Pr, Pb, PI, 0.0))

def vogel_pwf(Pr, Pb, PI, Q):
    if Q is None or Q <= 0:
        return float(Pr)
    if PI is None or PI <= 0 or Pr is None or Pr <= 0:
        return 0.0
    if Pb is not None and Pr > Pb and Pb > 0:
        Qb = PI * (Pr - Pb)
        if Q <= Qb:
            return float(Pr - Q / PI)
        Qmax = Qb + PI * Pb / 1.8
        if Qmax <= Qb:
            return 0.0
        R = max(0.0, min(1.0, (Q - Qb) / (Qmax - Qb)))
        disc = 0.04 - 4 * 0.8 * (R - 1)
        x = (-0.2 + np.sqrt(max(0.0, disc))) / (2 * 0.8)
        return float(Pb * max(0.0, min(1.0, x)))
    Qmax = PI * Pr / 1.8
    if Qmax <= 0:
        return 0.0
    R = max(0.0, min(1.0, Q / Qmax))
    disc = 0.04 - 4 * 0.8 * (R - 1)
    x = (-0.2 + np.sqrt(max(0.0, disc))) / (2 * 0.8)
    return float(Pr * max(0.0, min(1.0, x)))

def get_ipr_curve(Pr, Pb, PI, n=50):
    """Returns Q array, Pwf array for plotting. Used by all apps."""
    Qmax = vogel_aof(Pr, Pb, PI)
    if Qmax <= 0:
        return np.array([0.0]), np.array([float(Pr)])
    q_arr = np.linspace(0, Qmax, n)
    pwf_arr = np.array([vogel_pwf(Pr, Pb, PI, q) for q in q_arr])
    return q_arr, pwf_arr

# --- Tuning - Skin, NOT Factor ---
def tune_skin(Pr, Pb, kh, Bo, mu, re_rw, S_orig, Q_test, Pwf_test):
    if Q_test is None or Pwf_test is None or Q_test <= 0 or Pwf_test <= 0:
        PI0 = darcy_pi(kh, Bo, mu, re_rw, S_orig)
        return PI0, S_orig, "NO_TEST"
    F = vogel_q(Pr, Pb, 1.0, Pwf_test)
    if F <= 0:
        PI0 = darcy_pi(kh, Bo, mu, re_rw, S_orig)
        return PI0, S_orig, "NO_TEST"
    PI_tuned = Q_test / F
    S_tuned = pi_to_skin(kh, Bo, mu, re_rw, PI_tuned)
    if S_tuned is None:
        PI0 = darcy_pi(kh, Bo, mu, re_rw, S_orig)
        return PI0, S_orig, "NO_TEST"
    if S_tuned > 20 or S_tuned < -5:
        status = f"WARN_S_TUNED={S_tuned:.1f}_CHECK_TEST"
    else:
        status = "TUNED_BY_SKIN"
    return float(PI_tuned), float(S_tuned), status

# --- PVT - Vasquez-Beggs + DAK - FIXED: Standing corr uses T_F, NOT P ---
def pvt_at(P, T_F, API, gas_gravity, GOR):
    """Returns Rs, Bo, Z, mu_o. Used by ALL apps."""
    if P is None or P <= 0:
        return {"Rs": 0.0, "Bo": 1.0, "Z": 1.0, "mu_o": 1.0, "gamma_gs": float(gas_gravity)}
    # FIX: Standing correction uses T_F (Reservoir Temp), NOT P.
    # Old bug: corr = 1 + 5.912e-5 * API * P * log10(P/114.7) -> gamma_gs collapsed to 0.11, Rs collapsed to 64
    # Correct: corr = 1 + 5.912e-5 * API * T_F * log10(P/114.7)
    try:
        if P > 114.7:
            corr = 1.0 + 5.912e-5 * API * T_F * np.log10(P / 114.7)
        else:
            corr = 1.0
        g_gs = gas_gravity / corr if corr > 0 else gas_gravity
    except Exception:
        g_gs = gas_gravity
    # Rs
    if P < 125 or P > 5000 or GOR > 2070:
        try:
            term = (P / 18.2 + 1.4) * 10 ** (0.0125 * API - 0.00091 * T_F)
            Rs = min(max(g_gs * term ** 1.2048, 0), GOR)
        except Exception:
            Rs = 0.0
    else:
        try:
            T_R = T_F + 460.0
            if API <= 30:
                C1, C2, C3 = 0.0362, 1.0937, 25.7240
            else:
                C1, C2, C3 = 0.0178, 1.1870, 23.9310
            Rs = C1 * g_gs * (P ** C2) * np.exp(C3 * API / T_R)
            Rs = min(max(Rs, 0.0), GOR)
        except Exception:
            Rs = 0.0
    # Bo
    try:
        if API <= 30:
            C1, C2, C3 = 4.677e-4, 1.751e-5, -1.811e-8
        else:
            C1, C2, C3 = 4.670e-4, 1.100e-5, 1.337e-9
        term = API / g_gs if g_gs > 0 else 50.0
        Bo = 1.0 + C1 * Rs + C2 * (T_F - 60.0) * term + C3 * Rs * (T_F - 60.0) * term
        Bo = max(Bo, 1.0)
    except Exception:
        Bo = 1.0
    # Z - DAK
    try:
        T_R = T_F + 460.0
        P_pc = 677 + 15 * gas_gravity - 37.5 * gas_gravity ** 2
        T_pc = 168 + 325 * gas_gravity - 12.5 * gas_gravity ** 2
        P_pr = P / P_pc
        T_pr = T_R / T_pc
        if P_pr < 0.01:
            Z = 1.0
        else:
            A1, A2, A3, A4, A5 = 0.3265, -1.0700, -0.5339, 0.01569, -0.05165
            A6, A7, A8, A9, A10, A11 = 0.5475, -0.7361, 0.1844, 0.1056, 0.6134, 0.7210
            Z = 0.9
            for _ in range(25):
                rho_pr = 0.27 * P_pr / (Z * T_pr) if Z > 0 else 0.1
                Z_new = 1 + (A1 + A2 / T_pr + A3 / T_pr ** 3 + A4 / T_pr ** 4 + A5 / T_pr ** 5) * rho_pr \
                    + (A6 + A7 / T_pr + A8 / T_pr ** 2) * rho_pr ** 2 \
                    - A9 * (A7 / T_pr + A8 / T_pr ** 2) * rho_pr ** 5 \
                    + A10 * (1 + A11 * rho_pr ** 2) * (rho_pr ** 2 / T_pr ** 3) * np.exp(-A11 * rho_pr ** 2)
                if abs(Z_new - Z) < 1e-7:
                    Z = Z_new
                    break
                Z = 0.5 * Z + 0.5 * Z_new
            Z = max(0.5, min(1.2, Z))
    except Exception:
        Z = 0.9
    # mu_o - Beggs-Robinson
    try:
        Zc = 3.0324 - 0.02023 * API
        Y = 10 ** Zc
        X = Y * (T_F ** -1.163)
        mu_od = max(10 ** X - 1.0, 0.5)
        A = 10.715 * (Rs + 100) ** (-0.515)
        B = 5.44 * (Rs + 150) ** (-0.338)
        mu_o = max(A * (mu_od ** B), 0.2)
    except Exception:
        mu_o = 1.0
    return {"Rs": float(Rs), "Bo": float(Bo), "Z": float(Z), "mu_o": float(mu_o), "gamma_gs": float(g_gs)}

# --- VLP - Single Source of Truth - FIXED v7.4.5 ---
# Physics: Standing / McCain. Free gas lightens column.
# No well-specific numbers. Works for any GOR / WC / API.
# If GOR_free = 0 -> V_g = 0 -> returns to old liquid-only VLP automatically.
def vlp_pwf(Q_liq, Qo, Qw, GOR, Rs, Z, T_F, P_wh, Depth, Tubing_ID, API, WC, gas_gravity):
    """
    Returns Pwf from VLP for a given liquid rate.
    Q_liq: total liquid rate (bpd)
    Qo, Qw: oil / water rates (bpd)
    GOR: producing GOR (scf/stb), Rs: solution GOR at Pwh (scf/stb)
    """
    if Q_liq is None or Q_liq <= 0:
        return float(P_wh)
    # 1. Oil / Water gravity from API / WC
    gamma_o = 141.5 / (API + 131.5) if API else 0.85
    rho_o = gamma_o * 62.4
    rho_w = 62.4
    # 2. Free gas
    GOR_free = max(0.0, float(GOR) - float(Rs))
    # 3. Gas properties at wellhead (approx, for density)
    T_R = float(T_F) + 460.0
    P_avg = max(float(P_wh) + 500.0, 100.0)
    Bg = 0.00504 * float(Z) * T_R / P_avg if P_avg > 0 else 0.0  # ft3/scf
    # Gas density: rho_g = 2.7 * P * gamma_g / (Z * T_R)  [lb/ft3]
    rho_g = 2.7 * P_avg * float(gas_gravity) / (float(Z) * T_R) if Z > 0 else 0.0
    # 4. Volumes at avg conditions
    V_o = float(Qo) * 1.1
    V_w = float(Qw) * 1.0
    V_g = float(Qo) * GOR_free * Bg / 5.615 if Qo > 0 else 0.0
    V_total = V_o + V_w + V_g
    if V_total <= 0:
        rho_mix = rho_o
    else:
        rho_mix = (V_o * rho_o + V_w * rho_w + V_g * rho_g) / V_total
    # 5. Hydrostatic + Wellhead + Friction (generic, NOT tuned to W-01)
    hydrostatic = rho_mix * float(Depth) / 144.0
    friction = 0.02 * (float(Q_liq) / 1000.0) ** 2 * (float(Depth) / 8000.0) * 100.0
    return float(P_wh + hydrostatic + friction)

def get_vlp_curve(Q_grid, GOR, Rs, Z, T_F, P_wh, Depth, Tubing_ID, API, WC, gas_gravity):
    """Returns Pwf_vlp array for Q_grid. Used by Z2 / ZPro / ZESP - ONE function."""
    out = []
    for q in Q_grid:
        qo = float(q) * (1.0 - float(WC) / 100.0)
        qw = float(q) * (float(WC) / 100.0)
        out.append(vlp_pwf(q, qo, qw, GOR, Rs, Z, T_F, P_wh, Depth, Tubing_ID, API, WC, gas_gravity))
    return np.array(out)
