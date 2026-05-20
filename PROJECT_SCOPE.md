# SmartTriage — Project Scope
 
## 0. Project principle
 
SmartTriage should optimize for user trust, not just model confidence.
It should behave like a careful support assistant, not an overconfident classifier.
 
- If the system is confident, it can suggest an existing resolution.
- If the system is uncertain, it should create a ticket.
- If OCR fails, it should continue gracefully.
- If the user message is vague, emotional, or incomplete, it should still return a safe and valid response.
- It is better to create an unnecessary ticket than to confidently give the wrong fix.
For the detailed engineering (decision policy, API response contract, thresholds, edge cases, model card, roadmap), see [`DESIGN.md`](./DESIGN.md).
 
---
 
## 1. The problem I'm solving
 
Support teams waste a lot of time on two kinds of tickets:
 
- Tickets that have already been answered before, but the customer did not find the existing answer.
- Tickets that get sent to the wrong team and bounce around before reaching the right person.
SmartTriage is an API that tries to fix this. A user types their problem and optionally attaches images (usually screenshots or scanned receipts). The system does one of two things:
 
- If the problem matches a past ticket closely enough, it returns the existing fix so the user is unblocked immediately.
- If it does not match anything close enough, it figures out the right category and creates a ticket for the right team.
---
 
## 2. Who's involved
 
- **End user**: someone with a support problem they want fixed.
- **Support agent**: receives the ticket if SmartTriage decides to create one.
- **Project owner**: Vraj.
---
 
## 3. Inputs and outputs (summary)
 
**Input:** a `POST` request with `description` (text, required) and `images` (0 or more files, optional).
 
**Output (one of three shapes):**
 
- `guide` — system found a confident match in past tickets and returns the existing resolution.
- `create_ticket` — system was uncertain or no close match exists; creates a new ticket for the right team.
- `validation_error` — required field (description) was missing.
Full JSON schemas and required fields are in [`DESIGN.md` §1 (API response contract)](./DESIGN.md).
 
---
 
## 4. What's in the MVP
 
- Accept a text description from the user (required).
- Accept 0..N image attachments (optional).
- Run OCR on images; merge useful OCR text with the description.
- If OCR returns nothing useful, fall back to description-only.
- Predict one of ~10 categories from the Bitext customer support dataset.
- Find the closest past ticket using TF-IDF cosine similarity.
- Decision policy with thresholds, category-agreement guard, and resolution-quality check.
- One Django REST endpoint.
- Runs locally. No UI beyond the API.
---
 
## 5. What's NOT in the MVP
 
- Other languages — English only.
- Real image classification (CNN). That is a separate Project 2.
- Multimodal models that combine image and text features.
- Integration with Zendesk, Jira, Freshdesk, or any real ticketing system.
- User accounts, login, auth, email or Slack notifications.
- Cloud deployment, monitoring, autoscaling.
- LLM-based response generation.
- Transformers, vector databases, semantic embeddings (MVP uses TF-IDF only).
- UI of any kind beyond the API.
---
 
## 6. How I'll know the MVP is done
 
All of these have to be true:
 
- [ ] Macro-F1 on the test set is at least 0.8.
- [ ] API responds in under 100 ms for text-only requests. With OCR, slower is expected — revisit in Phase 13.
- [ ] API handles 0, 1, or many images without crashing.
- [ ] Photo with no readable text → API still returns a valid response.
- [ ] Every successful response includes `user_message` and `decision_reason`.
- [ ] All pytest tests pass.
- [ ] README documents setup, sample requests, and the decision policy.
- [ ] Repo is on GitHub with one clean commit per phase.
- [ ] I can explain every design decision in an interview.
---
 
## 7. What I'm assuming
 
- The Bitext dataset is close enough to real support tickets that a model trained on it will be useful. I'll get a clearer picture in Phase 5 (EDA).
- A single category label is enough for routing in the MVP. Priority, customer tier, SLA, and escalation rules are deliberately out of scope.
- Most user-attached images are screenshots or scanned receipts with readable text. Pure product photos are rare and gracefully handled by OCR-empty fallback.
- Past tickets have reasonably useful resolution text. If old resolutions are vague or outdated, SmartTriage may return technically similar but unhelpful guides — mitigated by a resolution-quality check (see DESIGN.md).
- MVP runs locally. Cloud deployment is post-MVP.
- This version prioritizes explainability over maximum accuracy.
---
 
## 8. Top risks and mitigations
 
| Risk | Likely | Mitigation |
|---|---|---|
| Class imbalance hurts minority categories | High | Macro-F1 instead of accuracy. Stratified train/test split. |
| Similarity threshold is just a guess at first | High | Tune empirically in Phase 11; document the chosen number. |
| OCR gives garbage on bad-quality images | High | Confidence check; ignore garbage; fall back to description. |
| OCR slows API significantly | Medium | Measure in Phase 13; consider async if >500ms. |
| Bitext data doesn't match real-world tickets | Medium | Note honestly in the model card. |
| High similarity but different root cause | Medium | Category-agreement guard before returning a guide. |
| Matched ticket has weak/empty resolution | Medium | Resolution-quality check before guiding. |
| Vague user input like "not working" | High | Return valid response, expose low confidence, create ticket. |
 
Full risk register and behavior rules are in [`DESIGN.md` §3 and §6](./DESIGN.md).
 
---
 
## 9. Tech stack
 
- Python 3.11+
- pandas, numpy, scikit-learn, joblib
- matplotlib (EDA), pytest (tests)
- Tesseract + pytesseract (OCR), Pillow (image I/O)
- Django + Django REST Framework
- Git + GitHub
Optional tools added only when needed: pathlib, logging, argparse, python-dotenv, ruff/flake8, black, coverage.
 
---
 
## 10. Non-goals
 
- Not inventing a new algorithm.
- Not chasing maximum accuracy at the cost of explainability.
- Not skipping evaluation because the model "looks fine."
- Not training a separate image classifier — OCR is preprocessing only.
- Not pretending the MVP is production-ready.