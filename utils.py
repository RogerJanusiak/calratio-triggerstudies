import numpy as np
import awkward as ak
import matplotlib.pyplot as plt

def delta_phi(phi_a, phi_b):
    dphi = phi_a - phi_b
    return np.mod(dphi + np.pi, 2 * np.pi) - np.pi

def deltaR2( rapidity1, phi1, rapidity2, phi2 ):
    dPhi = delta_phi(phi1, phi2)
    dRapidity = rapidity1 - rapidity2
    return dRapidity * dRapidity + dPhi * dPhi

def deltaR( rapidity1, phi1, rapidity2, phi2 ):
    return np.sqrt(deltaR2(rapidity1, phi1, rapidity2, phi2))

def plotEffeciency(data, bins):
    flattened_pt = ak.flatten(data["jet_pt"])
    flattened_passed = ak.flatten(data["passed"])

    hist, bin_edges = np.histogram(flattened_pt, bins=bins)

    passed_hist, _ = np.histogram(flattened_pt[flattened_passed == 1], bins=bins)

    efficiency = passed_hist / hist

    bin_centers = (bin_edges[:-1] + bin_edges[1:]) / 2

    plt.step(bin_centers, efficiency)

    plt.xlabel(r"$p_T$ [GeV]", fontsize=14)
    plt.ylabel("Efficiency", fontsize=14)
    plt.title("Trigger Efficiency vs. Jet $p_T$", fontsize=16)
    plt.grid(True)
    plt.show()