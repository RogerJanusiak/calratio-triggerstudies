# Run 3 CalRatio lifetime study

Run `.venv/bin/python studies/run3/lifetime.py --output lifetime_results` from the repository. The script reads the local ServiceX cache index under the configured cache_path. Use --config to override ~/Documents/servicex.yaml. It requires the existing DAOD_CLEAN_mu_<DSID> and Run3_baseline_<sample> transforms and makes no requests. The CSV efficiencies are fractions. Radius and proper lengths are in mm, masses and transverse momenta in GeV, delays in ns.

## What changes when only lifetime changes?

The 600/150 and 1000/275 GeV pairs give fiducial OR losses of 3.20 ± 0.35 and 2.30 ± 0.34 percentage points respectively (independent binomial statistical errors). For a given transverse momentum the mean transverse flight distance is (pT/mS)cτ. Increasing cτ shifts decays outward and changes which boosts populate the fixed barrel window. Mean selected LLP pT falls from 237 to 226 and from 372 to 357 GeV. Mean selected radius increases by 43 and 31 mm respectively. Two qualifying LLPs give two chances to trigger. Their share of selected events falls from 8.8% to 7.3% and 9.1% to 7.2%. The loss persists with exactly one qualifying LLP.

In fixed_mass, “all” means all events present in that DAOD transform. “Both” requires the fiducial selection and the OR. It excludes trigger passes outside the selection. The DAOD OR combines the jJ160, eTAU40HT and eTAU60HM CLEANllp j30 chains. The 125/35 sample lacks decisions and is excluded. The AOD sample uses separate reprocessing and coverage, especially at 1000/475 and 1500/700. Do not divide the DAOD OR by the AOD seed efficiency. AOD base_bit and clean_bit are parallel chain decisions without and with CLEANllp, respectively.

## Cross-check by lifetime reweighting

For each event estimate both proper decay lengths as ℓ = Lxy mS / pT, assuming straight flight from the origin. For the long sample weight each LLP by exp[ℓ(1/cτ_long − 1/cτ_short)] and multiply the weights. Constant normalization factors cancel. This assumes independent exponential decays and equivalent production and detector conditions. Reweighting toward shorter lifetimes suppresses the sparse tail. The resulting fiducial OR (rw_short) is 56.85% and 61.26%, compared with 57.37% and 61.19% in the independent short samples.

For exactly one fiducial LLP, rw_one is the analogous prediction. fid_shift and partner_shift split the modeled gain by averaging each LLP's marginal reweighting effect over both orders. The fiducial LLP contributes 2.16 and 1.58 points, the partner 0.26 and 0.36 points. This is a distributional decomposition, not a causal attribution to individual trigger cuts.

## What the delay plot tests

The truth proxy is Δt = Lxy cosh(η) (1/β − 1)/c with β = p/√(p²+mS²). Each event has exactly one fiducial LLP. The event may fire on another object. Radius bands reduce geometry differences, but time, momentum and direction remain correlated. The last bin includes all delays from 35 ns onward. A low visible jet energy near the outer edge, bunch-crossing assignment, energy reconstruction and cleaning are plausible mechanisms. Identifying which dominates requires matched trigger objects, measured timing, energies and intermediate decisions. No timing cut is inferred here.

The repository baseline in base_emulation.py requires a 30 GeV jet, log10(Ehad/EEM) ≥ 1.2 with special EM fraction handling, and a track veto. It does not implement CLEANllp. These plots use stored trigger decisions. For the general signature see [ATLAS CalRatio search](https://link.springer.com/article/10.1140/epjc/s10052-019-6962-6).
