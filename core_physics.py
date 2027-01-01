# core_physics.py - Z-PETROL v9.2 | Single Source of Truth
# PROSPER-Style: Darcy + Vogel + Skin Tuning + PVT + DAK + VLP
# RULES:
# 1. No Factor tuning. Tuning = Skin only.
# 2. No overwrite of Q_test. Q_test is measured.
# 3. No hardcoded well. All inputs passed in.
# 4. Vogel has 3 cases: Pr > Pb, Pr == Pb, Pr < Pb
# 5. No Hard Clip. Validation returns warnings, does not clip.
# 6. VLP lives HERE ONLY. vlp_pwf_segmented() Q = TOTAL LIQUID bpd.
#    Caller converts: Q_liq = Q_oil / (1 - WC/100). IPR Q = OIL always.
# 7. PVT calibrated to Pb: Rs(Pb) = GOR for BOTH correlations.
# 8. VLP holdup = Drift-Flux vertical (theta > 70), Beggs-Brill inclined.
# 9. v9.2: Petrosky-Farshad PVT added (Rs, Bo, mu_o, Pb) beside
#    Vasquez-Beggs. Caller picks corr= per page; default unchanged
#    so old pages keep old results. blind_pi() is the ONE blind-PI
#    path for Z1/Z2/ZPro/ZESP: no page reads a stale PI from file.
import numpy as np

PVT_CORRELATIONS = ("Vasquez-Beggs", "Petrosky-Farshad")

def validate_well_inputs(Pr, Pb, Q_test, Pwf_test, GOR, API, WC, Depth):
    msgs = []
    if Pr is None or Pr <= 0:
        msgs.append(("ERROR", "Pr must be > 0 psi"))
    if Pb is None or Pb <= 0:
        msgs.append(("ERROR", "Pb must be > 0 psi"))
    if Q_test is not None and Q_test < 0:
        msgs.append(("ERROR", "Q_test cannot be negative"))
    if Q_test is not None and Q_test > 0:
        if Pwf_test is None or Pwf_test <= 0:
            msgs.append(("ERROR", "Pwf_test must be > 0 psi when Q_test > 0"))
        elif Pr is not None and Pwf_test >= Pr:
            msgs.append(("ERROR", "Pwf_test must be < Pr. Otherwise Q_test should be 0."))
    elif Q_test == 0:
        msgs.append(("OK", "No test point - Untuned Darcy PI will be used."))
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
    if kh <= 0 or Bo <= 0 or mu <= 0 or re_rw <= 1:
        return 0.0
    denom = 141.2 * Bo * mu * (np.log(re_rw) - 0.75 + S)
    if denom <= 0:
        return 0.0
    return float(kh / denom)

def pi_to_skin(kh, Bo, mu, re_rw, PI):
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

# ---------------- PVT: Vasquez-Beggs ----------------
def _rs_vasquez_beggs(P, T_F, API, gamma_g):
    T_R = T_F + 460.0
    if API <= 30:
        C1, C2, C3 = 0.0362, 1.0937, 25.7240
    else:
        C1, C2, C3 = 0.0178, 1.1870, 23.9310
    return C1 * gamma_g * (max(P, 1.0) ** C2) * np.exp(C3 * API / T_R)

def _bo_vasquez_beggs(Rs, T_F, API, gamma_g):
    if API <= 30:
        C1, C2, C3 = 4.677e-4, 1.751e-5, -1.811e-8
    else:
        C1, C2, C3 = 4.670e-4, 1.100e-5, 1.337e-9
    term = API / gamma_g if gamma_g > 0 else 50.0
    Bo = 1.0 + C1 * Rs + C2 * (T_F - 60.0) * term + C3 * Rs * (T_F - 60.0) * term
    return max(Bo, 1.0)

def _mu_live(Rs, T_F, API):
    # Beggs-Robinson live oil (used with Vasquez-Beggs)
    Zc = 3.0324 - 0.02023 * API
    Y = 10 ** Zc
    X = Y * (max(T_F, 1.0) ** -1.163)
    mu_od = max(10 ** X - 1.0, 0.5)
    A = 10.715 * (Rs + 100) ** (-0.515)
    B = 5.44 * (Rs + 150) ** (-0.338)
    return max(A * (mu_od ** B), 0.2)

# ---------------- PVT: Petrosky-Farshad (1993/1998) ----------------
def _rs_petrosky(P, T_F, API, gamma_g):
    X = 7.916e-4 * API ** 1.5410 - 4.561e-5 * max(T_F, 1.0) ** 1.3911
    return ((max(P, 1.0) / 112.727 + 12.340) * gamma_g ** 0.8439 * 10 ** X) ** 1.73184

def pb_petrosky(Rsb, T_F, API, gamma_g):
    """Bubble point from solution GOR at Pb (scf/stb)."""
    X = 4.561e-5 * max(T_F, 1.0) ** 1.3911 - 7.916e-4 * API ** 1.5410
    return float(112.727 * (max(Rsb, 1.0) ** 0.5774 / gamma_g ** 0.8439) * 10 ** X - 1391.051)

def _bo_petrosky(Rs, T_F, API, gamma_g):
    gamma_o = 141.5 / (131.5 + API)
    return max(1.0113 + 7.2046e-5 * (Rs ** 0.3738 * (gamma_g ** 0.2914 / gamma_o ** 0.6265)
               + 0.24626 * max(T_F, 1.0) ** 0.5371) ** 3.0936, 1.0)

def _mu_petrosky(Rs, T_F, API):
    T = max(T_F, 1.0)
    mu_od = 2.3511e7 * T ** -2.10255 * np.log10(max(API, 2.0)) ** (4.59388 * np.log10(T) - 22.82792)
    A = 0.1651 + 0.6165 * 10 ** (-6.0866e-4 * Rs)
    B = 0.5131 + 0.5109 * 10 ** (-1.1831e-3 * Rs)
    return max(A * max(mu_od, 0.1) ** B, 0.1)

def _rs_raw(corr, P, T_F, API, gamma_g):
    if corr == "Petrosky-Farshad":
        return _rs_petrosky(P, T_F, API, gamma_g)
    return _rs_vasquez_beggs(P, T_F, API, gamma_g)

def pvt_at(P, T_F, API, gas_gravity, GOR, Pb=None, corr="Vasquez-Beggs"):
    """Rs, Bo, Z, mu_o. corr: 'Vasquez-Beggs' | 'Petrosky-Farshad'.
    Pb given -> Rs calibrated so Rs(Pb)=GOR (both correlations)."""
    if corr not in PVT_CORRELATIONS:
        corr = "Vasquez-Beggs"
    if P is None or P <= 0:
        return {"Rs": 0.0, "Bo": 1.0, "Z": 1.0, "mu_o": 1.0, "gamma_gs": float(gas_gravity)}
    gamma_g = float(gas_gravity)
    Rs_raw = _rs_raw(corr, P, T_F, API, gamma_g)
    if Pb is not None and Pb > 0 and GOR and GOR > 0:
        Rs_at_Pb = _rs_raw(corr, Pb, T_F, API, gamma_g)
        Rs = Rs_raw * (float(GOR) / Rs_at_Pb) if Rs_at_Pb > 0 else Rs_raw
    else:
        Rs = Rs_raw
    Rs = float(min(max(Rs, 0.0), float(GOR) if GOR else Rs))
    if corr == "Petrosky-Farshad":
        Bo = float(_bo_petrosky(Rs, T_F, API, gamma_g))
        mu_o = _mu_petrosky(Rs, T_F, API)
    else:
        Bo = float(_bo_vasquez_beggs(Rs, T_F, API, gamma_g))
        mu_o = _mu_live(Rs, T_F, API)
    # Undersaturated corrections above Pb
    if Pb is not None and Pb > 0 and P > Pb:
        Rsb = float(GOR) if GOR else Rs
        co = (-1433 + 5 * Rsb + 17.2 * T_F - 1180 * gamma_g + 12.61 * API) / (1e5 * P)
        Bo = float(Bo * np.exp(max(co, 0.0) * (P - Pb))) if corr == "Petrosky-Farshad" else Bo
        mu_b = _mu_petrosky(Rsb, T_F, API) if corr == "Petrosky-Farshad" else _mu_live(Rsb, T_F, API)
        m = 2.6 * (P ** 1.187) * np.exp(-11.513 - 8.98e-5 * P)
        mu_o = mu_b * (P / Pb) ** m
    try:
        T_R = T_F + 460.0
        P_pc = 677 + 15 * gamma_g - 37.5 * gamma_g ** 2
        T_pc = 168 + 325 * gamma_g - 12.5 * gamma_g ** 2
        P_pr = P / P_pc
        T_pr = T_R / T_pc
        if P_pr < 0.01:
            Z = 1.0
        else:
            A1, A2, A3, A4, A5 = 0.3265, -1.0700, -0.5339, 0.01569, -0.05165
            A6, A7, A8, A9, A10, A11 = 0.5475, -0.7361, 0.1844, 0.1056, 0.6134, 0.7210
            Z = 0.9
            for _ in range(50):
                rho_pr = 0.27 * P_pr / (Z * T_pr) if Z > 0 else 0.1
                Z_new = 1 + (A1 + A2 / T_pr + A3 / T_pr ** 3 + A4 / T_pr ** 4 + A5 / T_pr ** 5) * rho_pr \
                    + (A6 + A7 / T_pr + A8 / T_pr ** 2) * rho_pr ** 2 \
                    - A9 * (A7 / T_pr + A8 / T_pr ** 2) * rho_pr ** 5 \
                    + A10 * (1 + A11 * rho_pr ** 2) * (rho_pr ** 2 / T_pr ** 3) * np.exp(-A11 * rho_pr ** 2)
                if abs(Z_new - Z) < 1e-9:
                    Z = Z_new
                    break
                Z = 0.5 * Z + 0.5 * Z_new
    except Exception:
        Z = 0.9
    return {"Rs": float(Rs), "Bo": float(Bo), "Z": float(Z), "mu_o": float(mu_o), "gamma_gs": gamma_g}

def blind_pi(Pr, Pb, kh, S, re_rw, T_res, API, gas_gravity, GOR,
             corr="Vasquez-Beggs", lab_Bo=None, lab_mu=None):
    """ONE blind-PI path for every page. Returns (PI, Bo, mu_o, source).
    lab_Bo/lab_mu given (>0) -> manual Lab PVT. Else correlation at Pb
    (or Pr if saturated). No page may read PI from the well file."""
    pvt = pvt_at(Pb if Pr > Pb else Pr, T_res, API, gas_gravity, GOR, Pb=Pb, corr=corr)
    if lab_Bo and lab_mu and lab_Bo > 0 and lab_mu > 0:
        Bo, mu_o, src = float(lab_Bo), float(lab_mu), "Lab PVT"
    else:
        Bo, mu_o, src = pvt["Bo"], pvt["mu_o"], corr
    PI = darcy_pi(kh, Bo, mu_o, re_rw, S)
    return float(PI), float(Bo), float(mu_o), f"Blind - Darcy PI ({src}: Bo={Bo:.3f}, mu={mu_o:.3f})"

# --- VLP v9.2 - CANONICAL for Z2 / ZPro / ZESP ---
def vlp_pwf_segmented(Q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id,
                      MD_ft=None, roughness_ft=0.0006, T_surf=80.0, Pb=None,
                      corr="Vasquez-Beggs"):
    if Q is None or Q < 0:
        Q = 0.0
    if tubing_id is None or tubing_id <= 0 or Depth is None or Depth <= 0:
        return float(Pwh)
    TVD = float(Depth)
    MD = float(MD_ft) if MD_ft and MD_ft >= TVD else TVD
    theta_deg = np.degrees(np.arcsin(min(TVD / MD, 1.0)))
    N = 50
    dz_md = MD / N
    dz_tvd = TVD / N
    P = float(Pwh)
    D_ft = float(tubing_id) / 12.0
    area_ft2 = np.pi * (D_ft / 2.0) ** 2
    fw = max(0.0, min(1.0, float(WC) / 100.0))
    gamma_o = 141.5 / (131.5 + float(API)) if API > -131 else 0.85
    Qo = Q * (1 - fw)
    Qw = Q * fw
    for i in range(N):
        depth_i = (i + 0.5) * dz_tvd
        T_i = T_surf + (float(T_res) - T_surf) * (depth_i / TVD)
        pvt = pvt_at(max(P, 50), T_i, API, gas_gravity, GOR, Pb=Pb, corr=corr)
        Bo, Zf, mu_o, Rs = pvt["Bo"], pvt["Z"], pvt["mu_o"], pvt["Rs"]
        V_o = Qo * Bo
        V_w = Qw * 1.0
        V_l = V_o + V_w
        GOR_free = max(float(GOR) - Rs, 0.0)
        T_R = T_i + 460.0
        Bg = 0.00504 * max(Zf, 0.1) * T_R / max(P, 50.0)
        V_g = Qo * GOR_free * Bg if Qo > 0 else 0.0
        V_total = V_l + V_g
        rho_o = (gamma_o * 62.4 + 0.01357 * Rs * float(gas_gravity)) / max(Bo, 1.0)
        rho_w = 62.4
        rho_g = 2.699 * float(gas_gravity) * max(P, 50.0) / (max(Zf, 0.1) * T_R)
        rho_l = (V_o * rho_o + V_w * rho_w) / V_l if V_l > 1e-9 else rho_o
        if V_total <= 1e-9:
            rho_s = (1 - fw) * rho_o + fw * rho_w
            P = P + rho_s * dz_tvd / 144.0
            continue
        conv = 5.615 / 86400.0 / area_ft2
        v_sl = V_l * conv
        v_sg = V_g * conv
        v_m = v_sl + v_sg
        lam = V_l / V_total
        rho_ns = rho_l * lam + rho_g * (1 - lam)
        if theta_deg > 70:
            sigma = 30.0
            v_d = 1.53 * (32.2 * sigma * 0.0000685 * max(rho_l - rho_g, 1.0) / max(rho_l ** 2, 1.0)) ** 0.25
            HL = v_sl / max(1.2 * v_m + v_d, 1e-6)
            HL = min(max(HL, lam * 0.5), 1.0)
        else:
            NFr = v_m ** 2 / (32.2 * D_ft) if D_ft > 0 else 0.0
            lam_c = max(lam, 1e-6)
            L1 = 316 * lam_c ** 0.302
            L2 = 0.0009252 * lam_c ** -2.4684
            L3 = 0.10 * lam_c ** -1.4516
            L4 = 0.5 * lam_c ** -6.738
            if (lam < 0.01 and NFr < L1) or (lam >= 0.01 and NFr < L2):
                pattern = "segregated"
            elif lam >= 0.01 and L2 <= NFr <= L3:
                pattern = "transition"
            elif (0.01 <= lam < 0.4 and L3 < NFr <= L1) or (lam >= 0.4 and L3 < NFr <= L4):
                pattern = "intermittent"
            else:
                pattern = "distributed"
            coef = {"segregated": (0.98, 0.4846, 0.0868),
                    "intermittent": (0.845, 0.5351, 0.0173),
                    "distributed": (1.065, 0.5824, 0.0609)}
            def holdup_horizontal(pat):
                a, b, c = coef[pat]
                return a * lam_c ** b / max(NFr, 1e-6) ** c
            if pattern == "transition":
                A_tr = (L3 - NFr) / (L3 - L2) if L3 > L2 else 0.0
                HL0 = A_tr * holdup_horizontal("segregated") + (1 - A_tr) * holdup_horizontal("intermittent")
                pat_c = "intermittent"
            else:
                HL0 = holdup_horizontal(pattern)
                pat_c = pattern
            HL0 = max(HL0, lam)
            sigma = 30.0
            Nlv = 1.938 * v_sl * (rho_l / sigma) ** 0.25
            ccoef = {"segregated": (0.011, -3.768, 3.539, -1.614),
                     "intermittent": (2.96, 0.305, -0.4473, 0.0978),
                     "distributed": (0.0, 0.0, 0.0, 0.0)}
            d, e, f_, g_ = ccoef[pat_c]
            if d > 0:
                C = (1 - lam) * np.log(max(d * lam_c ** e * max(Nlv, 1e-6) ** f_ * max(NFr, 1e-6) ** g_, 1e-12))
                C = max(C, 0.0)
            else:
                C = 0.0
            th = np.radians(theta_deg)
            psi = 1 + C * (np.sin(1.8 * th) - (1.0 / 3.0) * np.sin(1.8 * th) ** 3)
            HL = HL0 * psi
            HL = min(max(HL, lam), 1.0)
        rho_s = rho_l * HL + rho_g * (1 - HL)
        mu_l = max(mu_o * (1 - fw) + 1.0 * fw, 0.2)
        mu_ns_cps = mu_l * lam + 0.02 * (1 - lam)
        Re = rho_ns * max(v_m, 0.01) * D_ft / max(mu_ns_cps * 0.000672, 1e-9)
        if Re < 2000:
            f_ns = 64.0 / max(Re, 1.0)
        else:
            f_ns = (-1.8 * np.log10((roughness_ft / D_ft / 3.7) ** 1.11 + 6.9 / Re)) ** -2
        y = lam / max(HL ** 2, 1e-9)
        if 1.0 < y < 1.2:
            s = np.log(2.2 * y - 1.2)
        else:
            ln_y = np.log(max(y, 1e-9))
            denom_s = -0.0523 + 3.182 * ln_y - 0.8725 * ln_y ** 2 + 0.01853 * ln_y ** 4
            s = ln_y / denom_s if abs(denom_s) > 1e-9 else 0.0
        f_tp = f_ns * np.exp(s)
        dP_fric = f_tp * (dz_md / D_ft) * rho_ns * v_m ** 2 / (2 * 32.2) / 144.0
        dP_hydro = rho_s * dz_tvd / 144.0
        P = P + dP_hydro + dP_fric
        if P > 15000:
            break
    return float(P)

def get_vlp_segmented_curve(Q_grid, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id, **kw):
    return np.array([vlp_pwf_segmented(q, Pwh, Depth, T_res, API, gas_gravity, GOR, WC, tubing_id, **kw) for q in Q_grid])
