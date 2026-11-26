# core_physics.py - Z-PETROL Single Source of Truth
# PROSPER-Style: Darcy + Vogel + Skin Tuning + Vasquez-Beggs + DAK
# RULES:
# 1. No Factor tuning. Tuning = Skin only.
# 2. No overwrite of Q_test. Q_test is measured.
# 3. No hardcoded well. All inputs passed in.
# 4. One Vogel: Qmax = Qb + PI*Pb/1.8

import numpy as np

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
    if PI <= 0 or kh <= 0 or Bo <= 0 or mu <= 0:
        return None
    # kh / [141.2*Bo*mu*(ln -0.75 + S)] = PI
    # => ln -0.75 + S = kh / (141.2*Bo*mu*PI)
    term = kh / (141.2 * Bo * mu * PI)
    S = term - np.log(re_rw) + 0.75
    return float(S)

# --- Vogel - PROSPER ---
def vogel_q(Pr, Pb, PI, Pwf):
    if Pwf >= Pr:
        return 0.0
    if Pwf >= Pb:
        return float(PI * (Pr - Pwf))
    Qb = PI * (Pr - Pb)
    Qmax = Qb + PI * Pb / 1.8
    factor = 1 - 0.2*(Pwf/Pb) - 0.8*(Pwf/Pb)**2 if Pb > 0 else 0.0
    return float(Qb + (Qmax - Qb) * factor)

def vogel_aof(Pr, Pb, PI):
    return float(vogel_q(Pr, Pb, PI, 0.0))

def vogel_pwf(Pr, Pb, PI, Q):
    if Q <= 0:
        return float(Pr)
    Qb = PI * (Pr - Pb)
    if Q <= Qb:
        return float(Pr - Q / PI) if PI > 0 else 0.0
    Qmax = Qb + PI * Pb / 1.8
    if Qmax <= Qb:
        return 0.0
    R = max(0.0, min(1.0, (Q - Qb) / (Qmax - Qb)))
    # Solve: R = 1 -0.2*x -0.8*x^2, x=Pwf/Pb
    # 0.8*x^2 + 0.2*x + (R-1) = 0
    disc = 0.04 - 4*0.8*(R-1)
    x = (-0.2 + np.sqrt(max(0.0, disc))) / (2*0.8)
    return float(Pb * max(0.0, min(1.0, x)))

# --- Tuning - Skin, NOT Factor ---
def tune_skin(Pr, Pb, kh, Bo, mu, re_rw, S_orig, Q_test, Pwf_test):
    """
    Returns: PI_tuned, S_tuned, status
    PROSPER logic: find PI that passes through (Q_test, Pwf_test),
    then convert PI to Skin.
    No clamp to 2.0 or 5.0. If S_tuned is absurd, warn, don't clip silently.
    """
    if Q_test is None or Pwf_test is None or Q_test <= 0 or Pwf_test <= 0:
        PI0 = darcy_pi(kh, Bo, mu, re_rw, S_orig)
        return PI0, S_orig, "NO_TEST"
    # Q is linear in PI: Q = PI * F(Pwf_test)
    # F = Q(PI=1)
    F = vogel_q(Pr, Pb, 1.0, Pwf_test)
    if F <= 0:
        PI0 = darcy_pi(kh, Bo, mu, re_rw, S_orig)
        return PI0, S_orig, "NO_TEST"
    PI_tuned = Q_test / F
    S_tuned = pi_to_skin(kh, Bo, mu, re_rw, PI_tuned)
    if S_tuned is None:
        PI0 = darcy_pi(kh, Bo, mu, re_rw, S_orig)
        return PI0, S_orig, "NO_TEST"
    # Warning only, no silent clip
    if S_tuned > 20 or S_tuned < -5:
        status = f"WARN_S_TUNED={S_tuned:.1f}_CHECK_TEST"
    else:
        status = "TUNED_BY_SKIN"
    return float(PI_tuned), float(S_tuned), status

# --- PVT - Vasquez-Beggs + DAK - One version ---
def pvt_at(P, T_F, API, gas_gravity, GOR):
    """Returns Rs, Bo, Z, mu_o. Used by ALL apps."""
    if P <= 0:
        return {"Rs": 0.0, "Bo": 1.0, "Z": 1.0, "mu_o": 1.0}
    # gamma_gs - Standing correction
    try:
        corr = 1.0 + 5.912e-5 * API * 100.0 * np.log10(100.0/114.7)
        g_gs = gas_gravity / corr if corr > 0 else gas_gravity
    except:
        g_gs = gas_gravity
    # Rs
    if P < 125 or P > 5000 or GOR > 2070:
        try:
            term = (P/18.2 + 1.4) * 10**(0.0125*API - 0.00091*T_F)
            Rs = min(max(gas_gravity * term**1.2048, 0), GOR)
        except:
            Rs = 0.0
    else:
        try:
            T_R = T_F + 460.0
            if API <= 30: C1,C2,C3 = 0.0362,1.0937,25.7240
            else: C1,C2,C3 = 0.0178,1.1870,23.9310
            Rs = C1 * g_gs * (P**C2) * np.exp(C3*API/T_R)
            Rs = min(max(Rs,0.0), GOR)
        except:
            Rs = 0.0
    # Bo
    try:
        if API <= 30: C1,C2,C3 = 4.677e-4,1.751e-5,-1.811e-8
        else: C1,C2,C3 = 4.670e-4,1.100e-5,1.337e-9
        term = API / g_gs if g_gs > 0 else 50.0
        Bo = 1.0 + C1*Rs + C2*(T_F-60.0)*term + C3*Rs*(T_F-60.0)*term
        Bo = max(Bo, 1.0)
    except:
        Bo = 1.0
    # Z - DAK
    try:
        T_R = T_F + 460.0
        P_pc = 677 + 15*gas_gravity - 37.5*gas_gravity**2
        T_pc = 168 + 325*gas_gravity - 12.5*gas_gravity**2
        P_pr = P / P_pc; T_pr = T_R / T_pc
        if P_pr < 0.01:
            Z = 1.0
        else:
            A1,A2,A3,A4,A5 = 0.3265,-1.0700,-0.5339,0.01569,-0.05165
            A6,A7,A8,A9,A10,A11 = 0.5475,-0.7361,0.1844,0.1056,0.6134,0.7210
            Z = 0.9
            for _ in range(25):
                rho_pr = 0.27*P_pr/(Z*T_pr) if Z>0 else 0.1
                Z_new = 1 + (A1+A2/T_pr+A3/T_pr**3+A4/T_pr**4+A5/T_pr**5)*rho_pr \
                    + (A6+A7/T_pr+A8/T_pr**2)*rho_pr**2 \
                    - A9*(A7/T_pr+A8/T_pr**2)*rho_pr**5 \
                    + A10*(1+A11*rho_pr**2)*(rho_pr**2/T_pr**3)*np.exp(-A11*rho_pr**2)
                if abs(Z_new-Z) < 1e-7:
                    Z = Z_new; break
                Z = 0.5*Z + 0.5*Z_new
            Z = max(0.5, min(1.2, Z))
    except:
        Z = 0.9
    # mu_o - Beggs-Robinson
    try:
        Zc = 3.0324 - 0.02023*API
        Y = 10**Zc
        X = Y * (T_F**-1.163)
        mu_od = max(10**X - 1.0, 0.5)
        A = 10.715 * (Rs+100)**(-0.515)
        B = 5.44 * (Rs+150)**(-0.338)
        mu_o = max(A * (mu_od**B), 0.2)
    except:
        mu_o = 1.0
    return {"Rs": float(Rs), "Bo": float(Bo), "Z": float(Z), "mu_o": float(mu_o), "gamma_gs": float(g_gs)}
