# Specs index

The repo is the source for rebuilding the prototype without the chat (D-077). Methodology: the owner's Development Methodology Specification v1.0 (D-076), with the record rules in `methodology.md`.

## Role specs (`agents/`)
| Role | File | Methodology section |
|---|---|---|
| Coordinator | `agents/coordinator.md` | 5.2 |
| Data Engineer | `agents/data_engineer.md` | 7.2 |
| ML Engineer | `agents/ml_engineer.md` | 7.1 |
| LLM Engineer (notes and drafts) | `agents/llm_engineer.md` | 7.3 |
| App Engineer (Streamlit screens, D-122) | `agents/app_engineer.md` | Added (not in v1.0) |
| DevOps Engineer | `agents/devops_engineer.md` | 7.4, 8 |
| QA Engineer | `agents/qa_engineer.md` | 7.5 |
| Reviewer (independent role, D-123) | `agents/reviewer.md` | 7.5, plus D-098 |
| Evaluator | `agents/evaluator.md` | Added (not in v1.0) |

## Component specs (10-section format, methodology 5.3)
| Component | File | Owner role | Gate | State |
|---|---|---|---|---|
| Data contract | `../docs/data_contract.md` | Data Engineer | G1 | APPROVED v1.7 |
| Feature list | `features.md` | ML Engineer | G2 | APPROVED (D-080, D-099) |
| Note features | `note_features.md` | LLM Engineer | G2 | v0.1; signals APPROVED |
| Models, evaluation, fairness | `ml_engineer.md` sections 5 to 7, then `evaluation.md` | ML Engineer, Evaluator | G3 | Models validated; Evaluator pass pending |
| Infrastructure and security | `infrastructure.md` | DevOps Engineer | before deploy | v0.1; needs owner approval |
| App and outreach | `app.md` | App Engineer, ML Engineer, LLM Engineer (D-122) | before G6 | v0.3 reviewed; v0.4 with Nov 28 owner decisions in progress |
| Business requirements | `../docs/business_requirements.md` | Owner (from a business-level agent) | | Input to `app.md` v0.4 |
| Demo script | `demo.md` | Coordinator | G6 | Not started |
| System spec | Claude Doc "Late Payment Prototype v2"; repo copy proposed (Q-014) | Owner | | |
