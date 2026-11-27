# Scoring Rubric & Quantifiable Learning Analytics

Every completed alignment session logs structured objective metrics—zero annoying end-of-session survey forms required. Below is the exact rubric and mathematical formula implemented in `knowledge_alignment/analytics.py`.

---

## 1. Transparent Per-Session Rubric (`feynman_score`: 0–5)

| Score | Label | Observable Evidence in Reverse-Grill Dialogue |
| :---: | :--- | :--- |
| **5** | **Steward Mastery** | Explains causality in crisp plain English with zero unanchored jargon; accurately traces toy cases, catches perturbation edge cases, and defends engineering trade-offs. Ready for Apache peer review. |
| **4** | **Solid Alignment** | Understands core mechanism and code mapping; needs at most one small hint on a subtle boundary condition or secondary trade-off. |
| **3** | **Functional Grasp** | Grasps high-level intuition and happy path, but initially relied on one buzzword or missed a perturbation/failure path before recovering after a brief hint. |
| **2** | **Surface Familiarity** | Recognizes terms and files, required one full remedial plain-language re-explanation to pass basic trace/causality check. |
| **1** | **Minimal Recall** | Heavy conceptual gaps requiring multiple remedial loops; passed only with heavy scaffolding. |
| **0** | **Deferred / Black Box** | Session explicitly skipped (`ka defer`)—recorded as open **Knowledge Debt** (`comprehension_coverage` drops until paid down). |

---

## 2. Composite Dimension Indices (0–100 Scale)

Let $E$ be the set of alignment events up to session $t$, $A \subseteq E$ be `aligned` sessions, and $D \subseteq E$ be `deferred` sessions. Let $O_t$ be the number of currently **open** (unresolved) Knowledge Debt items at step $t$, and $R_{\text{resolved}}$ be resolved debt items.

### A. Understanding Index ($U_t \in [0, 100]$)
Measures *depth and authenticity of comprehension* over the trailing alignment window ($W = 6$ active sessions, excluding deferred entries once their Knowledge Debt is paid down):

$$U_t = 100 \times \left( 0.55 \cdot \frac{\overline{S}_{\text{feynman}}}{5} + 0.25 \cdot r_{\text{first\_pass}} + 0.20 \cdot r_{\text{anti\_buzzword}} \right)$$

Where:
- $\overline{S}_{\text{feynman}}$ is the mean `feynman_score` across events (deferred sessions score `0` until resolved, or weighted in rolling window).
- $r_{\text{first\_pass}}$ is the fraction of aligned sessions passed without needing remedial re-teaching (`first_pass == true`).
- $r_{\text{anti\_buzzword}}$ is the fraction of sessions that passed without falling back on empty jargon (`anti_buzzword_pass == true`).

### B. Alignment Efficiency ($E_t \in [0, 100]$)
Measures *how fast and frictionlessly alignment is reached* as the developer builds reusable mental models:

$$E_t = 100 \times \left( 0.45 \cdot \text{clamp}\left(\frac{4 - \overline{\text{rounds}}}{3}, 0, 1\right) + 0.35 \cdot (1 - r_{\text{remedial}}) + 0.20 \cdot \text{clamp}\left(\frac{\overline{\text{score\_per\_min}}}{2.0}, 0, 1\right) \right)$$

Where:
- $\overline{\text{rounds}}$ is average reverse-grill Q&A rounds (1 round -> `1.0`, 4+ rounds -> `0.0`).
- $r_{\text{remedial}} = \min\left(1, \frac{\sum \text{remedial\_count}}{\max(1, \sum \text{rounds})}\right)$ is the remedial re-explanation rate (falling toward 0 means the AI teaches cleanly on the first try and prior memory avoids redundant basics).
- $\overline{\text{score\_per\_min}}$ reflects comprehension points earned per minute spent aligning (`feynman_score / max(duration_sec / 60, 0.5)`).

### C. Alignment ROI ($R_t \in [0, 100]$)
Measures *tangible engineering payoff*—eliminating black-box AI debt, resolving prior debt, and transferring mastered patterns across tasks:

$$R_t = 100 \times \left( 0.45 \cdot C_{\text{cov}} + 0.30 \cdot r_{\text{transfer}} + 0.25 \cdot r_{\text{debt\_burndown}} \right)$$

Where:
- **Black-Box Debt Eliminated (Comprehension Coverage)**:
  $$C_{\text{cov}} = \frac{|A|}{|A| + O_t}$$
  *(Tracks what share of substantive AI-generated changes the human genuinely owns rather than leaving as black-box debt.)*
- **Concept Reuse / Transfer Rate**:
  $$r_{\text{transfer}} = \min\left(1, \frac{\text{sessions with } |\text{reused\_concepts}| > 0}{|A|}\right)$$
- **Knowledge Debt Burndown Ratio**:
  $$r_{\text{debt\_burndown}} = \begin{cases} 1.0 & \text{if } R_{\text{resolved}} + O_t = 0 \\ \frac{R_{\text{resolved}}}{R_{\text{resolved}} + O_t} & \text{otherwise} \end{cases}$$

---

## 3. Domain Mastery Score

For each technical domain (e.g., `algorithms`, `architecture`, `concurrency`, `security`):

$$\text{Domain Mastery} = 100 \times \left( 0.70 \cdot \frac{\overline{S}_{\text{domain}}}{5} + 0.30 \cdot r_{\text{first\_pass, domain}} \right) \times \min\left(1, 0.65 + 0.15 \cdot n_{\text{domain}}\right)$$

The sample-size maturity multiplier (`0.65 + 0.15*n`, capped at `1.0` after 3+ sessions) prevents a single lucky session from falsely reading 100% domain mastery.
