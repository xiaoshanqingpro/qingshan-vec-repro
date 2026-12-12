# Counted methods and source notes

The team method report, sections 4.1–4.4, describes the four recipes. The two original code snapshots establish the executable details. The direct runner keeps the counted forecasts. The [portable harness](../harness/README.md) also implements the Heart control and finalist comparison logic.

| Entry | Original team code | Reproduction module |
| --- | --- | --- |
| 1 November, T2 Heart | `frozen/t2_extrap.py`, X1 from the Heart harness | [nov01_heart.py](../src/nov01_heart.py) |
| 17 November, T1 | `t1_maturation.py`, temporal axis | [nov17_t1.py](../src/nov17_t1.py) |
| 17 November, T2 Embryo | `t2_experiment.py`, stage mixture | [nov17_embryo.py](../src/nov17_embryo.py) |
| 17 November, T3 | `t3_delay.py`, early fraction 0.25 | [nov17_t3.py](../src/nov17_t3.py) |

## T2 Heart

Use E8.75 and E9.5 to compute a mean expression difference for each shared type. Project E9.5 cells onto the corresponding direction and standardise within type. Draw the rounded quota for each E9.5 type with replacement, weighting cells by `exp(2z)`. Types with no earlier counterpart receive uniform weights. Preserve the original rounding correction. The selected X1 seed was **2**. Seed 0 belonged to the X0 control.

Estimate each stage’s volume by cubing the root mean square distance from its centroid. Fit log volume against 8.25, 8.75 and 9.5. Extend the slope from 9.5 to 12.5 with damping 0.7. Scale the sampled coordinates about their centroid by the cube root of the volume ratio.

## T1

For types with at least 40 E9.5 cells, use the difference between E10.5 and E9.5 mean log expression as the direction. Standardise projections within each E10.5 type, clip to [−2, 2], exponentiate with coefficient 3 and rescale to mean weight 1 within that type. Other cells retain weight 1. Draw 4,000 E10.5 cells without replacement using seed 17.

## T2 Embryo

Centre and normalise each stage by its root mean square radius. Use a proper rotation fitted to shared type centroids when at least three types have more than 50 cells in each stage. Exclude the label `Unknown` from the fit. Draw 1,500 E7.5 cells with seed 17 and 1,500 E8.0 cells with seed 18. Scale both clouds to the geometric mean of the stage radii. The original harness also prepared PCA and nearest neighbours for other candidates. The selected mixture never consumed those pairs.

## T3

Draw 3,000 E8.75 wild-type cells with seed 17 and 1,000 E8.5 wild-type cells with seed 18. Stack the later group first, keeping every expression row paired with its measured coordinates. The method uses no knockout cells.

## Implementation boundaries

[run.py](../src/run.py) replaces the experiment drivers and local path settings. It reads a supplied panel index, validates each matrix, keeps expression sparse and writes new cell identifiers. The 1 November adapter required an already ordered Heart panel. This runner can also reorder complete panels by gene name. The November 17 tasks assume the released donor pools are large enough for sampling without replacement.

The [official evaluator](https://github.com/aristoteleo/veckit/tree/cc3859ab2a2305efc4544815d3f44f660efa77d4) was used during development. It is separate from forecast generation. External terminal references and other rejected candidates do not enter the four forecasts.
