# AI Learning-Loop Demonstration

**Classification:** AI-authored lesson and AI self-test; functional demonstration only. This is not a human-participant study or evidence of learning gain.

## Objective

Check whether a short lesson can be derived from the project's Agent flow, followed by a source-aligned quiz and deterministic answer-key scoring.

## Source

`docs/uml/07_agent_full_flow.puml`, especially the claim-verification and final citation-gate steps (lines 432, 457-464, 476, 519-521).

## Lesson

Retrieval gathers and ranks candidate evidence. A high retrieval score describes relevance to the query; by itself, it does not prove that a factual claim is true. The verification stage maps each claim to the evidence IDs that support it. A factual claim marked supported without evidence is treated as insufficient.

When a draft is revised, the system verifies the resulting claims again. If the remaining step, tool, token, or time budget cannot fit a complete revision cycle, it does not start a partial cycle. It can return an already verified partial answer or refuse. When the replan budget is exhausted, it preserves the latest evidence-verified state instead of publishing an unverified draft.

Before publication, the final gate checks that every factual claim is supported and cited, non-factual items are classified safely, citations point to valid sources, and the output structure is complete.

## Quiz And Answer Key

| ID | Question | Options | Key |
| --- | --- | --- | --- |
| Q1 | A factual claim is marked supported but has no evidence. What does the flow do? | A. Accept it if retrieval ranked a source highly. B. Mark it insufficient. C. Remove the citation check. | B |
| Q2 | A revision changes the meaning of a claim. What must happen before publication? | A. Keep the earlier verification automatically. B. Verify the resulting final claims again. C. Publish the revised draft immediately. | B |
| Q3 | The remaining budget cannot fit a complete revision cycle. What is the safe behavior? | A. Start the cycle and skip verification. B. Do not start a partial cycle; return a verified partial or refusal. C. Increase the deadline silently. | B |
| Q4 | What does the final citation gate require? | A. Any answer with at least one citation. B. Supported and cited factual claims, safe classification, valid references, and complete structure. C. A successful HTTP response only. | B |
| Q5 | The replan budget is exhausted. What may be released? | A. The latest evidence-verified safe state. B. The newest draft even if unverified. C. Any answer with a plausible explanation. | A |

## AI Self-Test And Scoring

| Item | AI response | Key | Result |
| --- | --- | --- | --- |
| Q1 | B | B | Correct |
| Q2 | B | B | Correct |
| Q3 | B | B | Correct |
| Q4 | B | B | Correct |
| Q5 | A | A | Correct |

**Score:** 5/5 (100%) on this five-item, source-aligned quiz.

The answerer and lesson/quiz author are the same coding assistant. The assistant already had access to the source flow and answer key while constructing the exercise, so this is not blind testing. The score only confirms that the generated answers match the generated key; it does not measure acquired knowledge, product effectiveness, retention, or human learning.

**Execution:** no external model/provider calls; no participant account or learner profile was created or changed. This artifact is not a standard benchmark dataset and must not be added to human-study sample counts.
