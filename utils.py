import math

def delta_phi(phi_a, phi_b):
    return -math.remainder(-phi_a + phi_b, 2 * math.pi)

def deltaR2( rapidity1, phi1, rapidity2, phi2 ):
    dPhi = delta_phi(phi1, phi2)
    dRapidity = rapidity1 - rapidity2
    return dRapidity * dRapidity + dPhi * dPhi

def deltaR( rapidity1, phi1, rapidity2, phi2 ):
    return math.sqrt(deltaR2(rapidity1, phi1, rapidity2, phi2))