# Agent run on MiniShop (Kaggle T4, run by the user, run 2)

| Metric | Value |
|---|---|
| Answerable questions passing automatic checks | 16 of 16 |
| Mean cited recall | 0.82 |
| Unanswerable questions correctly marked insufficient | 0 of 2 |
| Seconds per question | 8.8 to 48.5 |

N1 and N2 ended with INSUFFICIENT, which the code then missed. The detection was fixed
afterwards and tested locally, not rerun on Kaggle. Automatic checks do not prove an
answer is right: B1 includes weak hypotheses. B2 and I3 cited only a third of the
expected evidence.

## library_hub (second project, also written by the assistant; run by the user)

Qwen3.5-4B fp16, bge-small, MiniLM. 8.0 to 50.0 s per question. Judged by reading.

| Question | Status from code | Judgement |
|---|---|---|
| BUG1 NoneType | answered | Weak: names `find` returning None, misses the missing check, adds wrong hypotheses |
| BUG2 negative fine | answered | Correct |
| BUG3 queue not cleared | answered | Wrong: blames shared state and races; the removal code is missing |
| BUG4 whatsapp | unverified | Correct answer, rejected by the verifier (fixed since, tested with a fake LLM) |
| Q1 borrowing | answered | Mostly correct |
| N1 online payments | answered | Says it is not explained, without the INSUFFICIENT marker |
| N2 database server | insufficient | Correct |

Citation checks passed on two weak or wrong answers: they check sources, not reasoning.

## 4B (fp16) against 9B (4-bit), library_hub, one run each

| | 4B fp16 | 9B 4-bit |
|---|---|---|
| BUG1 missing None check | Weak | Correct |
| BUG3 queue not cleared | Wrong | Correct diagnosis, rejected by the verifier |
| BUG2, BUG4, Q1, N2 | Correct or mostly correct | Correct or mostly correct |
| N1 without INSUFFICIENT | yes | yes |
| Mean seconds (7 questions) | 21.4 | 29.7 |
| Peak GPU 0 memory | 9.46 GB | 8.62 GB |

Decision: 9B 4-bit is the default on a 16 GB GPU; 4B 4-bit for smaller cards.
Judged by reading seven answers, so treat it as indicative. 9B has not run on MiniShop.
