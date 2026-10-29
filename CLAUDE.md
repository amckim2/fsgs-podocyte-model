# FSGS Podocyte Depletion Model

02-120 Programming for Scientists (CMU, Fall 2026) final project.
Title: **Modeling Podocyte Depletion and Focal Segmental Glomerulosclerosis**

## Scientific question

How do the **amount** and **spatial distribution** of podocyte depletion affect the
development of focal and segmental glomerulosclerosis (FSGS)?

Approach: a stochastic spatial model of a glomerulus whose regions are healthy podocyte
coverage, podocyte depletion, or sclerosis. Compare depletion levels and, especially,
**random vs. clustered** depletion at the same total podocyte loss.

## Primary reference and validation target

Kim et al. (2001), "Podocyte depletion and glomerulosclerosis have a direct relationship
in the PAN-treated rat." Main validation goal: the model reproduces the experimentally
observed trend that more podocyte depletion leads to more glomerulosclerosis. Any numbers
taken from the paper must be checked against the paper itself and cited. Do not quote them
from memory.

## Scope

- No Zhao Lab or patient data. The student works with FSGS tissue in the Zhao Lab, which
  motivated the topic, but the project uses only simulation plus published literature.

## Working rules

- The student is new to Python and must be able to explain and defend every part of the
  project. **Do not generate the finished project.** Build it in small steps.
- **Explain important choices** (biology, assumptions, algorithms, code design) *before*
  implementing them, and wait for agreement on major decisions.
- Start with the **simplest scientifically defensible model**, and add complexity only when
  a specific question needs it.
- **Test important functions** with small, hand-checkable cases.
- Always label claims as one of:
  - **Literature-supported**: cite the source.
  - **Modeling assumption**: something we introduced, with the reasoning for it.
  - **Model result**: what the simulation produced, which is not evidence about real kidneys
    on its own.
- Prefer clear, readable code over clever code. Write short functions with docstrings.
- Fix random seeds for reproducibility, and record the parameters used for every result.

## Build journal (course requirement)

- `.claude/hooks/save_journal.py` and `.claude/settings.json` copy Claude Code session logs
  into `journal/`. Do not edit, ignore, or remove them.
- Commit and push `journal/` regularly. Checkpoints: Oct 30, Nov 10, Nov 20, Dec 1 (11:59 pm).
- Never put passwords, tokens, or API keys in the repo or in sessions.

## Environment

- Python 3.9 (macOS system). numpy, matplotlib, and pytest are not installed yet. Set up a
  virtual environment before adding dependencies.
