# دليل العرض والمناقشة: Codebase Intelligence Agent

## 1. المشروع في جملتين
أداة بتاخد مشروع Python، وبتجاوب على أسئلة عن الكود، وبتحقق في الـ errors، وبتقول التغيير ممكن يأثر على إيه، ومعاها الملف والسطور كدليل.

**المشكلة:** فهم codebase مش بتاعك بياخد وقت، والـ LLM لوحده ممكن يألف أسماء ملفات. **الحل:** RAG: نجيب الكود الحقيقي الأول، ونخلي الموديل يشرح منه بس.

## 2. الرحلة
    Indexing: ZIP -> safe extract -> scan -> AST parse -> chunks -> SQLite/FTS5 + FAISS + Graph
    Question: route -> retrieve -> rerank -> graph expansion -> LLM -> verify citations

## 3. كل جزء بيعمل إيه

| الملف | بيعمل إيه (input -> output) | ليه / البديل | الحد بتاعه |
|---|---|---|---|
| `ingestion/zip_handler.py` | ZIP -> فولدر | الملف المرفوع مش موثوق: path traversal و zip bomb و symlink | مفيش فحص للمحتوى نفسه |
| `ingestion/repository_scanner.py` | فولدر -> ملفات Python + hash | بيحترم `.gitignore` ويسيب `venv` | Python بس، ومفيش notebooks |
| `parsing/python_parser.py` | ملف -> functions و classes و imports و calls | `ast` مدمج وبيدي أرقام السطور، البديل Tree-sitter | ملف فيه syntax error بيتقرا كنص |
| `chunking/code_chunker.py` | symbols -> chunks | التقطيع العشوائي بيكسر الـ function | الحجم بالسطور مش بالـ tokens |
| `storage/metadata_store.py` | chunks -> SQLite + FTS5 (BM25) | بحث دقيق بالأسماء ورسايل الخطأ | مفيش stemming |
| `retrieval/vector_store.py` | vectors -> أقرب chunks (FAISS) | مشروع صغير، exact search كفاية، البديل Qdrant | الـ vectors مش بتتحفظ على الـ disk |
| `retrieval/fusion.py` | ترتيبين -> ترتيب واحد (RRF) | مش محتاج نوحد الـ scores | مش بيتعلم أوزان |
| `retrieval/hybrid_search.py` | سؤال -> أدلة، مع reranker و graph expansion | الـ reranker بيقرا السؤال والكود مع بعض | الـ reranker بيقرا 512 token بس |
| `graph/dependency_graph.py` | parsed files -> علاقات (NetworkX) | تحليل التأثير محتاج علاقات مش تشابه كلام | مفيش type inference |
| `agents/workflow.py` | سؤال -> إجابة (LangGraph) | routing ومحاولة تصحيح واحدة | التصنيف بقواعد بسيطة |
| `verification/citations.py` | إجابة + أدلة -> قايمة مشاكل | يمنع مصدر أو اسم متألف | **مبيتأكدش إن الاستنتاج صح** |
| `llm/generator.py`, `server.py`, `remote.py` | prompt -> نص، محلياً أو من Kaggle بـ HTTP | كارت 4GB ميكفيش الـ 9B | محتاج session شغالة |

**LangChain** مستخدم في الـ `PromptTemplate` بس. قولها زي ما هي.

## 4. الـ Graph
- **Nodes:** ملفات و classes و functions.
- **Edges:** `contains` و `imports` و `inherits` و `calls`.
- **Confidence:** `direct` (ظاهرة في الكود)، `resolved` (عرفنا التعريف بالـ import أو `self`)، `uncertain` (`obj.method()` ونوع `obj` مش معروف).
- مثال: `self.get_user()` في `deactivate` مؤكدة. `user_service.get_user()` في `login` محتملة.

## 5. سيناريو العرض (على MiniShop)
1. **Use demo repository** ثم **Dashboard**: اشرح الـ indexing.
2. **Explorer**: افتح `auth/login.py` ووري الـ symbols والعلاقات.
3. **Graph**: من غير اختيار (imports بين الملفات)، وبعدين `UserService.get_user` ووري الـ solid والـ dashed.
4. **Impact**: نفس الـ function: Confirmed و Possible.
5. **Bug**: `AttributeError: 'NoneType' object has no attribute 'password'`. وري `login` و `get_user` و `find_by_email`.
6. **Ask** (مع الموديل): `Explain the complete payment flow.` وقارن الإجابة بالأدلة.
7. **Evaluation**: الأرقام المقاسة.

جرب السيناريو كله قبل العرض، وخد screenshots احتياطي لو الـ session وقعت.

## 6. الأرقام (MiniShop: 16 سؤال، صغيرة)
- BM25 لوحده: test Recall@5 = 0.509 و MRR = 0.587.
- bge-small + MiniLM + graph: test Recall@5 = 0.815 و MRR = 0.861.
- على `library_hub` (7 أسئلة): الـ 9B حل مشكلتين الـ 4B فشل أو ضعف فيهم، بمتوسط 29.7 ثانية مقابل 21.4.

## 7. أسئلة متوقعة
**ليه RAG مش تدي المشروع كله للموديل؟** المشروع الكبير أكبر من الـ context، وأبطأ، وصعب تعرف الإجابة جت منين.

**ليه hybrid؟** BM25 قوي في الأسماء الدقيقة، والـ embeddings في المعنى. بس عندنا الـ hybrid لوحده مكانش دايماً أحسن من الـ vector، والفرق الحقيقي جه من الـ reranker والـ graph.

**إيه هو RRF؟** كل نتيجة بتاخد `1 / (60 + rank)` من كل قايمة، ونجمعهم.

**فين الـ corrective retrieval؟** لو الإجابة اترفضت: محاولة تانية بأدلة أكتر، ولو فيه اسم اتذكر ومتجابش بندور عليه. مرة واحدة بس.

**بتمنع الـ hallucination إزاي؟** الموديل بيكتب `[E1]` بس، والكود هو اللي بيكتب الملف والسطور، وبيرفض أي ملف أو اسم مش موجود. ده بيقللها ومبيمنعهاش.

**إيه اللي مبيشتغلش؟** dynamic calls، والاستنتاج الغلط بمصادر صح، وسؤال ملوش إجابة ساعات بيتسجل answered، ولسه متجربش على repo حقيقي كبير.

**الكود بيتبعت لحد؟** لو الموديل على Kaggle، الأدلة بتعدي على tunnel لـ Kaggle. عشان كده متستخدمهاش على كود سري.

**التطوير الجاي؟** type inference، وتصنيف أسئلة أحسن، وحفظ الـ embeddings، وتقييم على repos حقيقية.

## 8. المراجع (موديل تاني)
`verification/judge.py`: `gpt-oss-20b` بياخد جمل الإجابة والأدلة، ويقول `OK` أو `WRONG` لكل جملة، في طلب واحد.
بيطلّع **تحذيرات بس** لأنه موديل وممكن يغلط، ومش بيلاحظ المعلومة الناقصة. جودته تتقاس بـ
`python -m src.evaluation.judge_eval` (6 جمل صح و 6 غلط).
