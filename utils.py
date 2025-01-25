import numpy as np
import awkward as ak

def delta_phi(phi_a, phi_b):
    dphi = phi_a - phi_b
    return np.mod(dphi + np.pi, 2 * np.pi) - np.pi

def deltaR2( rapidity1, phi1, rapidity2, phi2 ):
    dPhi = delta_phi(phi1, phi2)
    dRapidity = rapidity1 - rapidity2
    return dRapidity * dRapidity + dPhi * dPhi

def deltaR( rapidity1, phi1, rapidity2, phi2 ):
    return np.sqrt(deltaR2(rapidity1, phi1, rapidity2, phi2))