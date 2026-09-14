"""Signal + background sample list for the CalRatio BDT AOD replication.

Mirrors the DAOD_LLP1 samples used to train the calratiobdt model
(../../../../calratiobdt/core/samples.yaml), restricted to the mc23a
campaign (e-tag/s-tag combos ending in ``_s4159``). That restriction is not
arbitrary: the JZ (background) DAODs only exist at s4159 in samples.yaml, so
mc23a is the only campaign where signal AND background overlap. Mixing
campaigns for the overlay pileup pairing has bitten us before (an mc23a
signal HITS paired with mc23c/d pileup RDO produced EventInfoOverlay
exeError 65 — see memory: grid-overlay-beamspot-mismatch), so every sample
below is deliberately pinned to one campaign end to end.

Two signal points present in samples.yaml have NO s4159 line and are
therefore excluded here: DSID 571249 (mH125_mS15_ct580) and DSID 571256
(mH2000_mS275_ct1000) — both only exist at s4162/s4369 (mc23c/mc23d).

``hits_ds`` is intentionally left blank — Rucio does not track derivation
lineage, only AMI does, and the AMI MCP tool needs the x509 identity linked
in the gateway (still pending as of 2026-09-14). Run resolve_datasets.py on
the UChicago node (where `lsetup pyAMI` + a voms proxy are available) to
fill in resolved_datasets.json before submitting.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    dsid: int
    physics_short: str
    e_tag: str
    s_tag: str
    r_tag: str
    p_tag: str
    label: str  # short, filesystem/dataset-name-safe identifier
    kind: str   # "signal" or "background"

    @property
    def daod_name(self) -> str:
        return (
            f"mc23_13p6TeV.{self.dsid}.{self.physics_short}"
            f".deriv.DAOD_LLP1.{self.e_tag}_{self.s_tag}_{self.r_tag}_{self.p_tag}"
        )

    @property
    def daod_did(self) -> str:
        return f"mc23_13p6TeV:{self.daod_name}"


SIGNAL = [
    Sample(537840, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH125_mS55_ct5320", "e8577", "s4159", "r17074", "p7106", "mH125_mS55_ct5320", "signal"),
    Sample(537845, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH600_mS150_ct1840", "e8577", "s4159", "r17074", "p7106", "mH600_mS150_ct1840", "signal"),
    Sample(537848, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH1000_mS275_ct2399", "e8577", "s4159", "r17074", "p7106", "mH1000_mS275_ct2399", "signal"),
    Sample(537849, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH1000_mS275_ct4328", "e8577", "s4159", "r17074", "p7106", "mH1000_mS275_ct4328", "signal"),
    Sample(537850, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH1000_mS475_ct6039", "e8577", "s4159", "r17074", "p7106", "mH1000_mS475_ct6039", "signal"),
    Sample(571250, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH400_mS100_ct1610", "e8577", "s4159", "r17074", "p7106", "mH400_mS100_ct1610", "signal"),
    Sample(571251, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH600_mS150_ct3310", "e8577", "s4159", "r17074", "p7106", "mH600_mS150_ct3310", "signal"),
    Sample(571252, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH1500_mS275_ct1360", "e8577", "s4159", "r17074", "p7106", "mH1500_mS275_ct1360", "signal"),
    Sample(571253, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH1500_mS475_ct2800", "e8577", "s4159", "r17074", "p7106", "mH1500_mS475_ct2800", "signal"),
    Sample(571254, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH1500_mS700_ct7700", "e8577", "s4159", "r17074", "p7106", "mH1500_mS700_ct7700", "signal"),
    Sample(571255, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH2000_mS50_ct190", "e8577", "s4159", "r17074", "p7106", "mH2000_mS50_ct190", "signal"),
    Sample(571257, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH2000_mS475_ct1900", "e8577", "s4159", "r17074", "p7106", "mH2000_mS475_ct1900", "signal"),
    Sample(571258, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH2000_mS700_ct3400", "e8577", "s4159", "r17074", "p7106", "mH2000_mS700_ct3400", "signal"),
    # 537567 only exists at a different e/r/p tag family (e8549_s4159_r15337_p6322),
    # not the e8577_..._r17074_p7106 family the rest of the s4159 signal points use.
    Sample(537567, "MGPy8EG_A14NNPDF23_NNPDF31ME_mH125_mS35_ct2630", "e8549", "s4159", "r15337", "p6322", "mH125_mS35_ct2630", "signal"),
]

BACKGROUND = [
    Sample(801165, "Py8EG_A14NNPDF23LO_jj_JZ0", "e8514", "s4159", "r15224", "p7077", "JZ0", "background"),
    Sample(801166, "Py8EG_A14NNPDF23LO_jj_JZ1", "e8514", "s4159", "r15224", "p7077", "JZ1", "background"),
    Sample(801167, "Py8EG_A14NNPDF23LO_jj_JZ2", "e8514", "s4159", "r15224", "p7077", "JZ2", "background"),
    Sample(801168, "Py8EG_A14NNPDF23LO_jj_JZ3", "e8514", "s4159", "r15224", "p7077", "JZ3", "background"),
    Sample(801169, "Py8EG_A14NNPDF23LO_jj_JZ4", "e8514", "s4159", "r15224", "p7077", "JZ4", "background"),
    Sample(801170, "Py8EG_A14NNPDF23LO_jj_JZ5", "e8514", "s4159", "r15224", "p7077", "JZ5", "background"),
    Sample(801171, "Py8EG_A14NNPDF23LO_jj_JZ6", "e8514", "s4159", "r15224", "p7077", "JZ6", "background"),
    Sample(801172, "Py8EG_A14NNPDF23LO_jj_JZ7", "e8514", "s4159", "r15224", "p7077", "JZ7", "background"),
    Sample(801173, "Py8EG_A14NNPDF23LO_jj_JZ8", "e8514", "s4159", "r15224", "p7077", "JZ8", "background"),
]

ALL_SAMPLES = SIGNAL + BACKGROUND

if __name__ == "__main__":
    for s in ALL_SAMPLES:
        print(f"{s.kind:10s} {s.label:20s} {s.daod_did}")
