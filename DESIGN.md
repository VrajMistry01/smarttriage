# SmartTriage — Technical Design
 
This document covers the engineering detail below the scope doc. For the high-level scope, success criteria, and risks, see [`PROJECT_SCOPE.md`](./PROJECT_SCOPE.md).
 
---
 
## 1. API response contract
 
### 1.1 Guide response
 
Returned when the system is confident enough to suggest an existing resolution.
 
```json
{
  "action": "guide",
  "matched_category": "REFUND",
  "predicted_category": "REFUND",
  "confidence": 0.88,
  "similarity_score": 0.84,
  "decision_reason": "high_similarity_category_match",
  "suggested_resolution": "Refunds take 5-7 business days...",
  "user_message": "This looks similar to a previous refund issue. Try the suggested resolution below.",
  "ocr_used": true,
  "ocr_text_preview": "ORDER #12345 ... CHARGED TWICE ..."
}
```
 
**Required fields:** `action`, `matched_category`, `predicted_category`, `confidence`, `similarity_score`, `decision_reason`, `suggested_resolution`, `user_message`, `ocr_used`.
 
### 1.2 Create-ticket response
 
Returned when the system is not confident enough to guide.
 
```json
{
  "action": "create_ticket",
  "predicted_category": "ACCOUNT",
  "confidence": 0.61,
  "similarity_score": 0.38,
  "decision_reason": "similarity_below_threshold",
  "ticket_id": "TKT-00231",
  "user_message": "I could not confidently match this to an existing fix, so I created a support ticket for the right team.",
  "ocr_used": false
}
```
 
**Required fields:** `action`, `predicted_category`, `confidence`, `similarity_score`, `decision_reason`, `ticket_id`, `user_message`, `ocr_used`.
 
### 1.3 Validation error
 
Returned when the description is missing or empty.
 
```json
{
  "action": "validation_error",
  "decision_reason": "validation_error_empty_description",
  "user_message": "Please describe the issue before submitting a support request.",
  "errors": {
    "description": "This field is required."
  }
}
```
 
### 1.4 `decision_reason` values
 
| Value | Meaning |
|---|---|
| `high_similarity_category_match` | Guide returned: similarity high, confidence high, category matched, resolution usable. |
| `similarity_below_threshold` | Ticket created: no close past ticket found. |
| `category_mismatch` | Ticket created: predicted category and matched ticket category disagreed. |
| `low_model_confidence` | Ticket created: category prediction was uncertain. |
| `empty_or_weak_resolution` | Ticket created: matched ticket had no useful resolution. |
| `ocr_empty_fallback_to_description` | OCR returned nothing useful; description used alone. |
| `ocr_low_quality_ignored` | OCR text looked noisy and was ignored. |
| `description_too_short` | Description was too vague/short; avoided returning a guide. |
| `validation_error_empty_description` | Required description was missing. |
| `no_images_provided` | Request had no images; text-only flow was used. |
 
For MVP, `decision_reason` is a single string. Later it can become a list.
 
---
 
## 2. Decision policy
 
SmartTriage should not make the final decision using only one number. It combines model confidence, similarity score, category agreement, resolution quality, OCR quality, and input quality.
 
### 2.1 MVP decision flow
 
```text
If description is missing or empty:
    return validation_error
 
extract OCR text from images (if any)
clean OCR text
 
if OCR text is useful:
    combined_text = description + OCR text
else:
    combined_text = description
 
predict (category, confidence)
similarity_search → (matched_ticket_category, similarity_score, matched_resolution)
 
if confidence < CONFIDENCE_THRESHOLD:
    create_ticket, low_model_confidence
 
elif similarity_score < GUIDE_THRESHOLD:
    create_ticket, similarity_below_threshold
 
elif predicted_category != matched_ticket_category:
    create_ticket, category_mismatch
 
elif matched_resolution is empty or too short:
    create_ticket, empty_or_weak_resolution
 
else:
    guide, high_similarity_category_match
```
 
### 2.2 Suggested thresholds (starting points)
 
```text
GUIDE_THRESHOLD        = 0.75
CONFIDENCE_THRESHOLD   = 0.70
MIN_RESOLUTION_LENGTH  = 30
MIN_DESCRIPTION_LENGTH = 10
```
 
These are not scientifically correct at the start. They must be tuned in Phase 11 using false-guide examples, false-ticket examples, manual inspection, and validation-set behavior.
 
### 2.3 Why category agreement matters
 
TF-IDF matches words, not meaning. Two tickets can share many words and still be different root causes:
 
```text
Ticket A: I cannot access my account after payment failed.
Ticket B: I was charged but cannot access my subscription.
```
 
These overlap on words like "access", "payment", "account", "subscription" — but the correct support flow may be very different. So similarity alone is not enough. For MVP, we require `predicted_category == matched_ticket_category` before returning a guide.
 
---
 
## 3. Behavior rules
 
### Rule 1: Do not guess when confidence is low
If category confidence is below the threshold, create a ticket — even if similarity is high.
 
### Rule 2: Prefer safe escalation over wrong self-service
Returning the wrong guide damages trust more than creating an extra ticket. Default to caution.
 
### Rule 3: Handle vague user messages
Inputs like `payment issue`, `not working`, `help me`, `refund problem` should not crash, should return a valid response, should expose low confidence, and should usually create a ticket.
 
### Rule 4: Handle emotional or frustrated language
Focus on the actual issue, not the emotion words. *"I am very angry, I was charged twice"* should classify on "charged twice", not on "angry".
 
### Rule 5: Handle OCR failure gracefully
If OCR returns nothing useful, do not fail. Continue with the description only. Return `ocr_used: false` and `decision_reason: ocr_empty_fallback_to_description`.
 
### Rule 6: Ignore garbage OCR
Detect noisy OCR output (e.g. `ll1l O0O -- ## 8B8B`) and ignore it instead of feeding it to the classifier.
 
### Rule 7: Expose reasoning metadata
Every successful response includes `action`, `predicted_category`, `confidence`, `similarity_score`, `decision_reason`, `user_message`, `ocr_used`. Easier to debug, test, and explain.
 
---
 
## 4. Edge cases the MVP must handle
 
| Case | Expected behavior |
|---|---|
| Description only, no image | Classify and decide guide or create_ticket |
| Description + readable screenshot | OCR text merged with description |
| Description + image with no text | Ignore OCR, continue with description |
| Very short description | Create ticket if confidence/similarity low |
| Angry / frustrated message | Extract actual issue, don't classify on emotion |
| Similarity high but category mismatch | Create ticket |
| Similarity low but confidence high | Create ticket |
| Matched ticket has empty resolution | Create ticket |
| Multiple images | OCR all, merge useful text |
| OCR garbage text | Ignore OCR text |
| Empty description | Return validation error |
| Unsupported image file | Validation error or safe skip |
| Huge image file | Reject with size limit |
| Duplicate images | OCR once or process safely |
| OCR contradicts description | Prefer description in MVP, document limitation |
 
---
 
## 5. Behavior tests (required for MVP)
 
The test suite must verify behavior, not only code correctness.
 
1. **Text-only refund issue** — response 200, category in refund/payment/billing, action is `guide` or `create_ticket`, response includes all required metadata.
2. **Image OCR fails** — API doesn't crash, `ocr_used` is `false`, classification runs on description, valid `decision_reason`.
3. **Similarity high but category mismatch** — action is `create_ticket`, `decision_reason` is `category_mismatch`.
4. **Matched resolution is empty** — action is `create_ticket`, `decision_reason` is `empty_or_weak_resolution`.
5. **Vague description** (`payment issue`) — valid response, action usually `create_ticket`, no fake certainty, no crash.
6. **Emotional language** — model focuses on actual issue, emotion words don't dominate.
7. **Multiple images** — all processed, useful OCR merged, no crash.
---
 
## 6. User trust rules
 
- Never pretend the system is certain when it is not.
- Never return an old resolution if the matched ticket has no useful resolution.
- Never fail only because OCR failed.
- Never let image text override a clear written description unless OCR strongly supports it.
- Prefer creating a ticket over giving a wrong answer.
- Keep confidence and similarity visible for debugging.
- Keep response messages clear and non-technical.
- Do not expose internal stack traces to users.
- Do not return random categories without confidence metadata.
- Do not hide uncertainty.
---
 
## 7. Module structure
 
```text
smarttriage/
├── manage.py
├── requirements.txt
├── README.md
├── PROJECT_SCOPE.md
├── DESIGN.md
├── .gitignore
├── config/
│   ├── settings.py, urls.py, wsgi.py
├── tickets/
│   ├── views.py, serializers.py, services.py, urls.py, models.py
├── ml/
│   ├── classifier.py, similarity.py, decision_policy.py
│   ├── ocr.py, preprocessing.py, schemas.py, paths.py
├── scripts/
│   ├── train_classifier.py, evaluate_classifier.py
│   ├── build_similarity_index.py, test_inference.py
├── artifacts/
│   ├── classifier.joblib, vectorizer.joblib
│   ├── similarity_matrix.joblib, label_encoder.joblib
├── data/
│   ├── raw/, processed/, sample/
└── tests/
    ├── test_decision_policy.py, test_ocr_fallback.py
    ├── test_api_response.py, test_similarity.py, test_classifier.py
```
 
---
 
## 8. Most important module: `decision_policy.py`
 
This is where the project rises above being just a classifier.
 
**Inputs:** `predicted_category`, `confidence`, `matched_ticket_category`, `similarity_score`, `matched_resolution`, `ocr_status`, `description_quality`.
 
**Outputs:** `action`, `decision_reason`, `user_message`.
 
**Logic (compact):**
 
```text
if confidence < CONFIDENCE_THRESHOLD:
    create_ticket, low_model_confidence
elif similarity_score < GUIDE_THRESHOLD:
    create_ticket, similarity_below_threshold
elif predicted_category != matched_ticket_category:
    create_ticket, category_mismatch
elif resolution is empty or weak:
    create_ticket, empty_or_weak_resolution
else:
    guide, high_similarity_category_match
```
 
---
 
## 9. Model card
 
**Model name:** SmartTriage MVP classifier.
 
**Purpose:** Classify support ticket descriptions into categories and decide whether to return an existing resolution or create a new ticket.
 
**Inputs:** User-written description + optional OCR text from uploaded images.
 
**Outputs:** Predicted category, confidence, similarity score to past tickets, action.
 
**Training data:** Bitext customer support dataset.
 
**Known limitations:**
 
- English only.
- Depends on training data quality.
- OCR may fail on blurry or low-resolution images.
- TF-IDF similarity matches words, not meaning.
- Does not understand images without readable text.
- Does not handle priority, customer tier, SLA, or escalation rules.
- Does not detect urgency reliably.
- Does not know whether old resolutions are still valid.
**Evaluation:**
 
- Macro-F1 for category prediction.
- Manual inspection of similarity matches.
- API response time benchmarks (text-only and with OCR).
- Behavior tests for the decision policy.
**Safe behavior:** when uncertain, create a ticket instead of returning a possibly wrong guide.
 
---
 
## 10. Decision log
 
### D1: TF-IDF before transformers
- **Why:** fast, explainable, easy to debug, enough for MVP.
- **Alternative:** sentence-transformers / BERT.
- **Tradeoff:** may miss deeper semantic meaning.
- **Future:** try sentence-transformers after MVP works.
### D2: Create ticket when uncertain
- **Why:** wrong self-service answers damage trust.
- **Alternative:** always return the closest guide.
- **Tradeoff:** more tickets may be created.
- **Future:** add a second-stage reranker or human feedback loop.
### D3: OCR is preprocessing, not image understanding
- **Why:** MVP only needs text from screenshots / receipts.
- **Alternative:** train an image classifier or use a multimodal model.
- **Tradeoff:** pure product photos won't be understood.
- **Future:** separate image-understanding project.
### D4: Require category agreement before returning a guide
- **Why:** similarity alone can match tickets with similar words but different root causes.
- **Alternative:** use only similarity score.
- **Tradeoff:** some valid guides may become tickets.
- **Future:** semantic embeddings + reranking.
### D5: Expose `decision_reason` in API response
- **Why:** helps debugging, testing, and portfolio explanation.
- **Alternative:** return only the final action.
- **Tradeoff:** slightly more verbose responses.
- **Future:** store decision traces for analytics.
---
 
## 11. Phase roadmap
 
| Phase | Goal | Key commit |
|---|---|---|
| 0 | Scope and design (this doc) | `docs: add SmartTriage scope and design` |
| 1 | Environment setup | `chore: set up project environment` |
| 2 | Git and project structure | `chore: create initial project structure` |
| 3 | Dataset understanding | `data: inspect Bitext support dataset` |
| 4 | Data cleaning | `data: clean support ticket dataset` |
| 5 | EDA | `analysis: add dataset EDA` |
| 6 | Feature engineering (TF-IDF) | `feat: add TF-IDF feature pipeline` |
| 7 | Baseline classifier | `feat: train baseline ticket classifier` |
| 8 | Model evaluation | `eval: add classifier evaluation report` |
| 9 | Improve model | `feat: improve classifier performance` |
| 10 | Similarity search | `feat: add ticket similarity search` |
| 11 | Decision policy | `feat: add triage decision policy` |
| 12 | OCR pipeline | `feat: add OCR text extraction pipeline` |
| 13 | Django REST API | `feat: add SmartTriage API endpoint` |
| 14 | Testing | `test: add SmartTriage behavior tests` |
| 15 | Logging & error handling | `feat: add logging and error handling` |
| 16 | Documentation | `docs: add README and model card` |
| 17 | Portfolio polish + interview prep | `docs: polish project for portfolio` |
 
---
 
## 12. Future versions (post-MVP)
 
- **v2 — Human feedback loop:** support agents mark predictions as correct/wrong; feedback flows into dataset, retraining, threshold tuning.
- **v3 — Priority prediction:** LOW / MEDIUM / HIGH / URGENT, factoring emotion, keywords, customer tier, service impact.
- **v4 — Semantic similarity:** replace TF-IDF with sentence-transformers + vector DB. Match meaning instead of words.
- **v5 — Real support integrations:** Zendesk, Jira, Freshdesk, Slack, email, internal ticket DB.
---
 
## 13. Final MVP checklist
 
SmartTriage MVP is complete when:
 
1. User can send a text description.
2. User can optionally send images.
3. OCR extracts useful text when available.
4. OCR failure does not break the API.
5. Classifier predicts a category.
6. Similarity search finds the closest past ticket.
7. Decision policy chooses `guide` or `create_ticket`.
8. Response includes a human-readable `user_message`.
9. Response includes a `decision_reason`.
10. Tests pass.
11. README explains the project clearly.
12. Project is on GitHub.
13. I can explain the design in an interview.
---
 
## 14. One-line project description
 
> SmartTriage is a Django REST API that uses NLP classification, OCR preprocessing, and TF-IDF similarity search to either suggest an existing support resolution or create a new ticket — prioritizing safe and trustworthy decisions over overconfident automation.
 