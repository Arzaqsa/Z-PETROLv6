# core_physics.py - Z-PETROL v8.1 FINAL - LOCKED | Single Source of Truth
# PROSPER-Style: Darcy + Vogel + Skin Tuning + Vasquez-Beggs + DAK + VLP
# RULES:
# 1. No Factor tuning. Tuning = Skin only.
# 2. No overwrite of Q_test. Q_test is measured.
# 3. No hardcoded well. All inputs passed in.
# 4. Vogel has 3 cases: Pr > Pb, Pr == Pb, Pr < Pb
# 5. No Hard Clip. Validation returns warnings, does not clip.
# 6. VLP lives HERE ONLY. Z2 / ZPro / ZESP call vlp_pwf_segmented(), they do NOT have their own VLP.
#    vlp_pwf() Old kept for backward compat only.
# 7. v8.1 FIX: Added vlp_pwf_segmented() - 50 seg, PVT per seg, Free Gas. Moved from Z2 v7 to Core.
# 8. v8.0 FIX: validate duplicate condition removed. No physics change.
# 9. v8.2 FIX: VLP unit correction. Bg = 0.00504*Z*T/P is rb/scf, so free-gas
#    volume Qo*GOR_free*Bg is already rb/d. Removed erroneous /5.615 (double
#    bbl->ft3 conversion). Live-oil density now by mass balance incl. dissolved
#    gas mass: rho_o = (62.4*gamma_o + 0.01357*Rs*gamma_g)/Bo.
import numpy as np

def validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth):
    """Returns list of (level, message). level = ERROR / WARNING / OK"""
    msgs = []
    if Pr is None or Pr <= 0:
        msgs.append(("ERROR", "Pr must be > 0 psi"))
    if Pb is None or Pb <= 0:
        msgs.append(("ERROR", "Pb must be > 0 psi"))
    if Q_test is not None and Q_test < 0:
        msgs.append(("ERROR", "Q_test cannot be negative"))
    if Pwf_test is not None and Pr is not None:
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
    Qmax = vogel_aof(Pr, Pb, PI)
    if Qmax <= 0:
        return np.array([0.0]), np.array([float(Pr)])
    q_arr = np.linspace(0, Qmax, n)
    pwf_arr = np.array([vogel_pwf(Pr, Pb, PI, q) for q in q_arr])
    return q_arr, pwf_arr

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

def pvt_at(P, T_F, API, gas_gravity, GOR):
    """Returns Rs, Bo, Z, mu_o. Used by ALL apps."""
    if P is None or P <= 0:
        return {"Rs": 0.0, "Bo": 1.0, "Z": 1.0, "mu_o": 1.0, "gamma_gs": float(gas_gravity)}
    try:
        if P > 114.7:
            corr = 1.0 + 5.912e-5 * API * T_F * np.log10(P / 114.7)
        else:
            corr = 1.0
        g_gs = gas_gravity / corr if corr > 0 else gas_gravity
    except Exception:
        g_gs = gas_gravity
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

def vlp_pwf(Q_liq, Qo, Qw, GOR, Rs, Z, T_F, P_wh, Depth, Tubing_ID, API, WC, gas_gravity):
    if Q_liq is None or Q_liq <= 0:
        return float(P_wh)
    gamma_o = 141.5 / (API + 131.5) if API else 0.85
    # v8.2: Live-oil density by mass balance (oil mass + dissolved gas mass) / Bo.
    # Old rho_o = gamma_o*62.4 omitted dissolved-gas mass. Bo approx 1.1 here (legacy path).
    rho_o = (gamma_o * 62.4 + 0.01357 * float(Rs) * float(gas_gravity)) / 1.1
    rho_w = 62.4
    GOR_free = max(0.0, float(GOR) - float(Rs))
    T_R = float(T_F) + 460.0
    P_avg = max(float(P_wh) + 500.0, 100.0)
    Bg = 0.00504 * float(Z) * T_R / P_avg if P_avg > 0 else 0.0
    rho_g = 2.7 * P_avg * float(gas_gravity) / (float(Z) * T_R) if Z > 0 else 0.0
    V_o = float(Qo) * 1.1
    V_w = float(Qw) * 1.0
    # v8.2: Bg [rb/scf] * Qo [STB/d] * GOR_free [scf/STB] = rb/d. No /5.615.
    V_g = float(Qo) * GOR_free * Bg if Qo > 0 else 0.0
    V_total = V_o + V_w + V_g
    if V_total <= 0:
        rho_mix = rho_o
    else:
        rho_mix = (V_o * rho_o + V_w * rho_w + V_g * rho_g) / V_total
    hydrostatic = rho_mix * float(Depth) / 144.0
    friction = 0.02 * (float(Q_liq) / 1000.0) ** 2 * (float(Depth) / 8000.0) * 100.0
    return float(P_wh + hydrostatic + friction)

def get_vlp_curve(Q_grid, GOR, Rs, Z, T_F, P_wh, Depth, Tubing_ID, API, WC, gas_gravity):
    out = []
    for q in Q_grid:
        qo = float(q) * (1.0 - float(WC) / 100.0)
        qw = float(q) * (float(WC) / 100.0)
        out.append(vlp_pwf(q, qo, qw, GOR, Rs, Z, T_F, P_wh, Depth, Tubing_ID, API, WC, gas_gravity))
    return np.array(out)

# --- VLP Segmented v8.1 - CANONICAL for Z2 / ZPro / ZESP ---
# Moved from Z2 v7 to Core. Z2/ZPro/ZESP MUST call this, no local VLP.
# Physics: 50 segments, PVT from pvt_at() per segment, Free Gas Homogeneous, Hydrostatic + Friction.
# Q=0 point is NOT excluded here. Pages exclude it from DISPLAY only.
def vlp_pwf_segmented(Q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    if Q is None or Q < 0:
        Q = 0.0
    if tubing_id is None or tubing_id <= 0 or Depth is None or Depth <= 0:
        return float(Pwh)
    N = 50
    dz = float(Depth) / N
    P = float(Pwh)
    T_surf = 80.0
    D_ft = float(tubing_id) / 12.0
    area_ft2 = np.pi * (D_ft / 2.0) ** 2
    fw = max(0.0, min(1.0, float(WC) / 100.0))
    gamma_o = 141.5 / (131.5 + float(API)) if API > -131 else 0.85
    for i in range(N):
        depth_i = (i + 0.5) * dz
        T_i = T_surf + (float(T_res) - T_surf) * (depth_i / float(Depth))
        pvt = pvt_at(max(P, 50), T_i, API, gas_gravity, GOR)
        Bo, Zf, mu_o = pvt["Bo"], pvt["Z"], pvt["mu_o"]
        Rs = pvt["Rs"]
        Qo = Q * (1 - fw)
        Qw = Q * fw
        V_o = Qo * Bo
        V_w = Qw * 1.0
        GOR_free = max(float(GOR) - Rs, 0.0)
        T_R = T_i + 460.0
        Bg = 0.00504 * max(Zf, 0.1) * T_R / max(P, 50.0)
        # v8.2: Bg [rb/scf] * Qo [STB/d] * GOR_free [scf/STB] = rb/d, same unit as V_o.
        # Old /5.615 was a double bbl->ft3 conversion and shrank free gas 5.615x.
        V_g = Qo * GOR_free * Bg if Qo > 0 else 0.0
        V_total = V_o + V_w + V_g
        # v8.2: Live-oil density by mass balance: (STO mass + dissolved gas mass) / Bo.
        # 0.01357 converts Rs*gamma_g [scf/STB] to lb/ft3. Old formula omitted gas mass.
        rho_o = (gamma_o * 62.4 + 0.01357 * Rs * float(gas_gravity)) / max(Bo, 1.0)
        rho_w = 62.4
        rho_g = 2.684 * float(gas_gravity) * max(P, 50.0) / (max(Zf, 0.1) * T_R)
        if V_total > 1e-9:
            rho_mix = (V_o * rho_o + V_w * rho_w + V_g * rho_g) / V_total
        else:
            rho_mix = (1 - fw) * rho_o + fw * rho_w
        q_total_ft3s = V_total * 5.615 / 86400.0
        v_mix = q_total_ft3s / max(area_ft2, 1e-6)
        mu_mix_cps = max(mu_o * (1 - fw) + 1.0 * fw, 0.2)
        mu_lbfts = mu_mix_cps * 0.000672
        Re = rho_mix * max(v_mix, 0.01) * D_ft / max(mu_lbfts, 1e-6)
        if Re < 2000:
            f = max(64.0 / max(Re, 1.0), 0.02)
        else:
            f = 0.316 * Re ** (-0.25)
            f = max(min(f, 0.05), 0.012)
        dP_fric = f * (dz / D_ft) * rho_mix * v_mix ** 2 / (2 * 32.2) / 144.0
        dP_hydro = rho_mix * dz / 144.0
        P = P + dP_hydro + dP_fric
        if P > 15000:
            break
    return float(P)

def get_vlp_segmented_curve(Q_grid, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id):
    return np.array([vlp_pwf_segmented(q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id) for q in Q_grid])
