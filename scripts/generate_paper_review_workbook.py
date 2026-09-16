"""Generate the thesis paper-review workbook used by the two-person team.

The workbook is deliberately generated from source data so links, reading status,
and experiment selections can be reviewed in Git instead of living only in a
binary spreadsheet.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "research" / "THEDOCAI_PAPER_REVIEW_MATRIX.xlsx"


# id, category, title, authors, year, venue, paper, code, code_status,
# datasets, contribution, metrics, limitation, relevance, priority,
# detailed, comparison
PAPERS = [
    ("P01", "Retrieval/RAG", "Reading Wikipedia to Answer Open-Domain Questions", "Chen et al.", 2017, "ACL", "https://aclanthology.org/P17-1171/", "https://github.com/facebookresearch/DrQA", "Có", "SQuAD, CuratedTREC, WebQuestions, WikiMovies", "Retriever + neural reader cho open-domain QA", "Exact Match", "Pipeline extractive, chưa sinh đáp án dài hoặc citation đa phương thức", 4, "P0", "Không", "Có"),
    ("P02", "Retrieval/RAG", "Latent Retrieval for Weakly Supervised Open Domain Question Answering", "Lee et al.", 2019, "ACL", "https://aclanthology.org/P19-1612/", "", "Chưa xác minh", "Natural Questions, WebQuestions, CuratedTREC", "Học retriever khi không có passage supervision trực tiếp", "Exact Match", "Retrieval latent khó tái lập và không hướng đến workflow Agent", 3, "P1", "Không", "Không"),
    ("P03", "Retrieval/RAG", "Dense Passage Retrieval for Open-Domain Question Answering", "Karpukhin et al.", 2020, "EMNLP", "https://aclanthology.org/2020.emnlp-main.550/", "https://github.com/facebookresearch/DPR", "Có", "Natural Questions, TriviaQA, WebQuestions, CuratedTREC, SQuAD", "Dual-encoder dense retrieval làm baseline vector search", "Recall@k, Exact Match", "Cần corpus/index lớn; không tự kiểm chứng answer", 5, "P0", "Có", "Không"),
    ("P04", "Retrieval/RAG", "REALM: Retrieval-Augmented Language Model Pre-Training", "Guu et al.", 2020, "ICML", "https://proceedings.mlr.press/v119/guu20a.html", "https://github.com/google-research/language/tree/master/language/realm", "Có", "Natural Questions, WebQuestions, CuratedTREC", "Kết hợp retrieval vào quá trình pre-training", "Exact Match", "Chi phí pre-training cao, khó phù hợp phạm vi nhóm", 3, "P2", "Không", "Không"),
    ("P05", "Retrieval/RAG", "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", "Lewis et al.", 2020, "NeurIPS", "https://papers.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html", "https://github.com/huggingface/transformers", "Có", "Natural Questions, TriviaQA, WebQuestions, CuratedTREC, FEVER", "Nền tảng RAG kết hợp parametric và non-parametric memory", "Exact Match, accuracy, generation metrics", "Chất lượng phụ thuộc retriever; chưa có Critic/citation locator", 5, "P0", "Có", "Có"),
    ("P06", "Retrieval/RAG", "Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering", "Izacard and Grave", 2021, "EACL", "https://aclanthology.org/2021.eacl-main.74/", "https://github.com/facebookresearch/FiD", "Có", "Natural Questions, TriviaQA", "Fusion-in-Decoder tổng hợp nhiều passages", "Exact Match", "Context và compute tăng theo số passage", 4, "P1", "Không", "Không"),
    ("P07", "Retrieval/RAG", "Improving Language Models by Retrieving from Trillions of Tokens", "Borgeaud et al.", 2022, "ICML", "https://proceedings.mlr.press/v162/borgeaud22a.html", "https://github.com/lucidrains/RETRO-pytorch", "Không chính thức", "Massive Multilingual, C4, news/books/code corpora", "Retrieval-enhanced LM ở quy mô rất lớn", "Perplexity, downstream accuracy", "Hạ tầng và dữ liệu vượt phạm vi luận văn", 2, "P2", "Không", "Không"),
    ("P08", "Retrieval/RAG", "Atlas: Few-shot Learning with Retrieval Augmented Language Models", "Izacard et al.", 2023, "JMLR", "https://www.jmlr.org/papers/v24/23-0037.html", "https://github.com/facebookresearch/atlas", "Có", "Natural Questions, TriviaQA, FEVER, KILT", "Few-shot RAG và retrieval-aware training", "Exact Match, accuracy", "Yêu cầu training/checkpoint lớn", 3, "P1", "Không", "Không"),
    ("P09", "Retrieval/RAG", "Precise Zero-Shot Dense Retrieval without Relevance Labels", "Gao et al.", 2023, "ACL", "https://aclanthology.org/2023.acl-long.99/", "https://github.com/texttron/hyde", "Có", "BEIR", "HyDE tạo hypothetical document để cải thiện zero-shot retrieval", "nDCG@10, Recall", "Hypothetical text có thể đưa bias/hallucination vào query", 4, "P1", "Không", "Không"),
    ("P10", "Retrieval/RAG", "Active Retrieval Augmented Generation", "Jiang et al.", 2023, "EMNLP", "https://aclanthology.org/2023.emnlp-main.495/", "https://github.com/jzbjyb/FLARE", "Có", "Long-form QA and knowledge-intensive generation", "Chủ động retrieve trong lúc generation khi model thiếu tự tin", "Accuracy, MAUVE, human evaluation", "Nhiều lần retrieval làm tăng latency", 4, "P1", "Không", "Không"),
    ("P11", "Retrieval/RAG", "Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection", "Asai et al.", 2024, "ICLR", "https://openreview.net/forum?id=hSyW5go0v8", "https://github.com/AkariAsai/self-rag", "Có", "PopQA, TriviaQA, PubHealth, biography generation", "Reflection tokens để quyết định retrieve và critique", "Accuracy, FactScore, citation metrics", "Cần model/training chuyên biệt; không trực tiếp dùng learner state", 5, "P0", "Có", "Có"),
    ("P12", "Retrieval/RAG", "Corrective Retrieval Augmented Generation", "Yan et al.", 2024, "arXiv/OpenReview", "https://arxiv.org/abs/2401.15884", "https://github.com/HuskyInSalt/CRAG", "Có", "PopQA, PubHealth, ARC-Challenge, biography generation", "Retrieval evaluator kích hoạt correct/ambiguous/incorrect actions", "Accuracy, FactScore, citation correctness", "Web fallback khó kiểm soát ACL và reproducibility", 5, "P0", "Có", "Có"),
    ("P13", "Retrieval/RAG", "RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval", "Sarthi et al.", 2024, "ICLR", "https://openreview.net/forum?id=GN921JHCRw", "https://github.com/parthsarthi03/raptor", "Có", "NarrativeQA, QASPER, QuALITY", "Cây tóm tắt phân cấp cho câu hỏi local/global", "Accuracy/F1 theo dataset", "Indexing tốn LLM cost và có thể tích lũy lỗi tóm tắt", 5, "P0", "Có", "Không"),
    ("P14", "Retrieval/RAG", "Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity", "Jeong et al.", 2024, "NAACL", "https://aclanthology.org/2024.naacl-long.389/", "https://github.com/starsuzi/Adaptive-RAG", "Có", "SQuAD, Natural Questions, TriviaQA, MuSiQue, HotpotQA, 2WikiMultiHopQA", "Router chọn no-retrieval, single-step hoặc iterative retrieval", "Exact Match, F1, efficiency", "Classifier/router có thể lệch miền", 5, "P0", "Có", "Không"),
    ("P15", "Retrieval/RAG", "From Local to Global: A Graph RAG Approach to Query-Focused Summarization", "Edge et al.", 2024, "Preprint/Microsoft Research", "https://arxiv.org/abs/2404.16130", "https://github.com/microsoft/graphrag", "Có", "Podcast transcripts, news-style private corpora", "Entity graph, community summaries và global search", "Comprehensiveness, diversity, empowerment, directness", "Indexing đắt; mạnh cho global query hơn factual local QA", 5, "P0", "Có", "Không"),
    ("P16", "Retrieval/RAG", "Searching for Best Practices in Retrieval-Augmented Generation", "Wang et al.", 2024, "EMNLP", "https://aclanthology.org/2024.emnlp-main.981/", "https://github.com/USTCAGI/RAG-X", "Có", "Nhiều QA benchmark", "Thực nghiệm các module và cấu hình RAG theo pipeline", "Accuracy, generation and retrieval metrics", "Best practice phụ thuộc dataset/model và thời điểm", 5, "P0", "Không", "Không"),
    ("P17", "Evaluation", "RAGAS: Automated Evaluation of Retrieval Augmented Generation", "Es et al.", 2024, "EACL Demo", "https://aclanthology.org/2024.eacl-demo.16/", "https://github.com/explodinggradients/ragas", "Có", "WikiEval and generated QA sets", "Reference-free evaluation cho faithfulness/relevance/context", "Faithfulness, answer relevance, context precision/recall", "LLM judge bias và phụ thuộc evaluator model", 5, "P0", "Không", "Không"),
    ("P18", "Evaluation", "ARES: An Automated Evaluation Framework for Retrieval-Augmented Generation Systems", "Saad-Falcon et al.", 2024, "NAACL", "https://arxiv.org/abs/2311.09476", "https://github.com/stanford-futuredata/ARES", "Có", "KILT and domain-specific QA corpora", "Synthetic training + prediction-powered inference cho RAG evaluation", "Context relevance, answer faithfulness, answer relevance", "Cần judge training/calibration và human labels nhỏ", 4, "P1", "Không", "Không"),
    ("P19", "Evaluation", "RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models", "Niu et al.", 2024, "ACL", "https://aclanthology.org/2024.acl-long.585/", "https://github.com/ParticleMedia/RAGTruth", "Có", "RAGTruth", "Gần 18K responses với case/word-level hallucination annotation", "Hallucination detection precision/recall/F1", "Không phải benchmark citation đa modality end-to-end", 5, "P0", "Có", "Không"),
    ("P20", "Evaluation", "Benchmarking Large Language Models in Retrieval-Augmented Generation", "Chen et al.", 2024, "AAAI", "https://arxiv.org/abs/2309.01431", "https://github.com/chen700564/RGB", "Có", "RGB", "Đánh giá noise robustness, negative rejection, information integration và counterfactual robustness", "Accuracy theo bốn năng lực", "Benchmark thiên text và cấu hình LLM thay đổi nhanh", 4, "P1", "Không", "Không"),
    ("P21", "Agentic RAG", "MAIN-RAG: Multi-Agent Filtering Retrieval-Augmented Generation", "Chang et al.", 2025, "ACL", "https://aclanthology.org/2025.acl-long.131/", "", "Chưa xác minh", "Open-domain QA benchmarks", "Multi-agent filtering giảm noisy/irrelevant retrieved documents", "Answer accuracy, response consistency, efficiency", "Cần kiểm tra code chính thức và chi phí nhiều Agent", 5, "P0", "Có", "Có"),
    ("P22", "Agentic RAG", "GEAR: Graph-enhanced Agent for Retrieval-augmented Generation", "Xu et al.", 2025, "Findings of ACL", "https://aclanthology.org/2025.findings-acl.624/", "", "Chưa xác minh", "Multi-hop QA benchmarks", "Graph-enhanced Agent hỗ trợ multi-hop retrieval", "Recall/EM/F1 và efficiency", "Cần kiểm tra khả năng tái lập và chi phí graph", 5, "P1", "Không", "Không"),
    ("P23", "Document AI", "LayoutLM: Pre-training of Text and Layout for Document Image Understanding", "Xu et al.", 2020, "KDD", "https://arxiv.org/abs/1912.13318", "https://github.com/microsoft/unilm", "Có", "FUNSD, RVL-CDIP, SROIE", "Kết hợp text và 2D layout cho document understanding", "F1, accuracy", "Phụ thuộc OCR và chưa sinh câu trả lời", 4, "P1", "Không", "Không"),
    ("P24", "Document AI", "LayoutLMv2: Multi-modal Pre-training for Visually-Rich Document Understanding", "Xu et al.", 2021, "ACL-IJCNLP", "https://aclanthology.org/2021.acl-long.201/", "https://github.com/microsoft/unilm", "Có", "FUNSD, CORD, SROIE, DocVQA, RVL-CDIP", "Pre-training text-layout-image với spatial-aware attention", "F1, ANLS, accuracy", "Model chuyên biệt và vẫn phụ thuộc OCR", 4, "P1", "Không", "Không"),
    ("P25", "Document AI", "LayoutLMv3: Pre-training for Document AI with Unified Text and Image Masking", "Huang et al.", 2022, "ACM Multimedia", "https://arxiv.org/abs/2204.08387", "https://github.com/microsoft/unilm/tree/master/layoutlmv3", "Có", "FUNSD, CORD, SROIE, DocVQA, RVL-CDIP", "Unified masking cho text và image patches", "F1, ANLS, accuracy", "Không giải quyết orchestration/citation", 4, "P1", "Không", "Không"),
    ("P26", "Document AI", "DocFormer: End-to-End Transformer for Document Understanding", "Appalaraju et al.", 2021, "ICCV", "https://arxiv.org/abs/2106.11539", "", "Chưa xác minh", "FUNSD, CORD, RVL-CDIP", "Fuses text, vision and spatial features", "F1, accuracy", "Cần OCR/layout features và compute cao", 3, "P2", "Không", "Không"),
    ("P27", "Document AI", "OCR-free Document Understanding Transformer", "Kim et al.", 2022, "ECCV", "https://arxiv.org/abs/2111.15664", "https://github.com/clovaai/donut", "Có", "SynthDoG, CORD, DocVQA, RVL-CDIP", "Donut xử lý document image end-to-end không OCR", "ANLS, F1, accuracy", "Khó bảo toàn provenance token/bbox và cần fine-tuning", 4, "P1", "Không", "Không"),
    ("P28", "Multimodal QA", "DocVQA: A Dataset for VQA on Document Images", "Mathew et al.", 2021, "WACV", "https://arxiv.org/abs/2007.00398", "https://www.docvqa.org/", "Có dataset", "DocVQA", "Benchmark question answering trên document images", "ANLS", "Chủ yếu single-document image; không learner decision", 5, "P1", "Không", "Không"),
    ("P29", "Multimodal QA", "InfographicVQA", "Mathew et al.", 2022, "WACV", "https://arxiv.org/abs/2104.12756", "https://www.docvqa.org/datasets/infographicvqa", "Có dataset", "InfographicVQA", "QA trên infographic có text, layout và graphics", "ANLS", "Không bao phủ audio/video hoặc workflow nhiều bước", 4, "P1", "Không", "Không"),
    ("P30", "Multimodal QA", "ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning", "Masry et al.", 2022, "Findings of ACL", "https://aclanthology.org/2022.findings-acl.177/", "https://github.com/vis-nlp/ChartQA", "Có", "ChartQA", "QA cần visual và logical reasoning trên chart", "Relaxed accuracy", "Chart-centric, không đánh giá retrieval/citation", 4, "P1", "Không", "Không"),
    ("P31", "Multimodal QA", "MultiModalQA: Complex Question Answering over Text, Tables and Images", "Talmor et al.", 2021, "NAACL", "https://arxiv.org/abs/2104.06039", "https://github.com/allenai/multimodalqa", "Có", "MultiModalQA", "29,918 câu hỏi cross-modal text/table/image", "Exact Match, F1", "Không có audio/video và không phải learner-history task", 5, "P0", "Có", "Không"),
    ("P32", "Multimodal QA", "WebQA: Multihop and Multimodal QA", "Chang et al.", 2022, "CVPR", "https://arxiv.org/abs/2109.00590", "https://github.com/WebQnA/WebQA_Baseline", "Có", "WebQA", "Multi-hop QA qua text và image từ web", "QA accuracy, retrieval metrics, fluency", "Nguồn web và scoring khó ánh xạ trực tiếp sang private learning corpus", 4, "P1", "Không", "Không"),
    ("P33", "Table QA", "TAT-QA: A Question Answering Benchmark on a Hybrid of Tabular and Textual Content in Finance", "Zhu et al.", 2021, "ACL-IJCNLP", "https://aclanthology.org/2021.acl-long.254/", "https://github.com/NExTplusplus/TAT-QA", "Có", "TAT-QA", "QA trên bảng và text, có numerical reasoning", "Exact Match, F1", "Miền tài chính; cần chuyển sang bảng học tập", 4, "P1", "Không", "Không"),
    ("P34", "Table QA", "FinQA: A Dataset of Numerical Reasoning over Financial Data", "Chen et al.", 2021, "EMNLP", "https://aclanthology.org/2021.emnlp-main.300/", "https://github.com/czyssrs/FinQA", "Có", "FinQA", "Program-based numerical reasoning từ report", "Execution accuracy, program accuracy", "Miền tài chính và chưa có multimodal media", 3, "P2", "Không", "Không"),
    ("P35", "Multimodal QA", "MMCoQA: Conversational Question Answering over Text, Tables, and Images", "Li et al.", 2022, "ACL", "https://arxiv.org/abs/2204.08128", "", "Chưa xác minh", "MMCoQA", "Conversational multimodal QA nhiều lượt", "Retrieval and answer F1", "Cần kiểm tra code/split và phù hợp tiếng Việt", 5, "P1", "Không", "Không"),
    ("P36", "Long-document QA", "MMLongBench-Doc: Benchmarking Long-context Document Understanding with Visualizations", "Ma et al.", 2024, "NeurIPS Datasets and Benchmarks", "https://arxiv.org/abs/2407.01523", "https://github.com/mayubo2333/MMLongBench-Doc", "Có", "MMLongBench-Doc", "Long-document QA giữ text, layout và visual elements", "Accuracy theo evidence/page types", "Model/API và benchmark có thể thay đổi; tài liệu dài tốn context", 5, "P0", "Có", "Không"),
    ("P37", "Video QA", "LongVideoBench: A Benchmark for Long-context Interleaved Video-Language Understanding", "Wu et al.", 2024, "NeurIPS Datasets and Benchmarks", "https://arxiv.org/abs/2407.15754", "https://github.com/longvideobench/LongVideoBench", "Có", "LongVideoBench", "Video QA dài với subtitle và interleaved frames", "Multiple-choice accuracy", "Đòi hỏi video model/GPU; không trực tiếp đánh giá ASR citation", 4, "P1", "Không", "Không"),
    ("P38", "Audio/ASR", "Robust Speech Recognition via Large-Scale Weak Supervision", "Radford et al.", 2023, "ICML", "https://proceedings.mlr.press/v202/radford23a.html", "https://github.com/openai/whisper", "Có", "680K hours weakly supervised audio", "Whisper multilingual ASR làm nền tảng transcript", "WER, zero-shot ASR metrics", "ASR error lan sang RAG; compute lớn với model mạnh", 5, "P1", "Không", "Không"),
    ("P39", "Audio/Video", "How2: A Large-scale Dataset for Multimodal Language Understanding", "Sanabria et al.", 2018, "ViGIL Workshop", "https://arxiv.org/abs/1811.00347", "https://github.com/srvk/how2-dataset", "Có", "How2", "Instructional video, audio và transcript cho multimodal learning", "BLEU, WER, retrieval/classification metrics", "Tiếng Anh và data access lớn", 4, "P1", "Không", "Không"),
    ("P40", "LLM Agents", "ReAct: Synergizing Reasoning and Acting in Language Models", "Yao et al.", 2023, "ICLR", "https://openreview.net/forum?id=WE_vluYUL-X", "https://github.com/ysymyth/ReAct", "Có", "HotpotQA, FEVER, ALFWorld, WebShop", "Interleave reasoning traces và actions/tool observations", "Success rate, EM, F1", "Prompt-sensitive; reasoning trace không nên hiển thị nguyên dạng", 5, "P0", "Có", "Không"),
    ("P41", "LLM Agents", "Toolformer: Language Models Can Teach Themselves to Use Tools", "Schick et al.", 2023, "NeurIPS", "https://arxiv.org/abs/2302.04761", "", "Không chính thức", "CCNet-derived corpus and downstream NLP tasks", "Self-supervised API-call data generation", "Perplexity and downstream accuracy", "Cần fine-tuning; tool set cố định và không persistent workflow", 4, "P1", "Không", "Không"),
    ("P42", "LLM Agents", "Reflexion: Language Agents with Verbal Reinforcement Learning", "Shinn et al.", 2023, "NeurIPS", "https://arxiv.org/abs/2303.11366", "https://github.com/noahshinn/reflexion", "Có", "AlfWorld, HotPotQA, HumanEval", "Verbal feedback lưu episodic memory để cải thiện lần sau", "Success rate, pass@k, EM", "Feedback có thể củng cố lỗi và tăng token", 4, "P1", "Không", "Không"),
    ("P43", "LLM Agents", "Tree of Thoughts: Deliberate Problem Solving with Large Language Models", "Yao et al.", 2023, "NeurIPS", "https://arxiv.org/abs/2305.10601", "https://github.com/princeton-nlp/tree-of-thought-llm", "Có", "Game of 24, creative writing, mini crosswords", "Search qua nhiều thought candidates và self-evaluation", "Success/solve rate", "Branching gây cost lớn; không evidence-grounded mặc định", 3, "P2", "Không", "Không"),
    ("P44", "Multi-Agent", "CAMEL: Communicative Agents for Mind Exploration of Large Scale Language Model Society", "Li et al.", 2023, "NeurIPS", "https://arxiv.org/abs/2303.17760", "https://github.com/camel-ai/camel", "Có", "Role-playing task datasets", "Role-playing multi-agent communication", "Task completion and qualitative evaluation", "Role-play không tự bảo đảm factuality/citation", 4, "P1", "Không", "Không"),
    ("P45", "Multi-Agent", "AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation", "Wu et al.", 2024, "COLM", "https://arxiv.org/abs/2308.08155", "https://github.com/microsoft/autogen", "Có", "Coding, math, tool-use case studies", "Framework cho conversational agents và human/tool integration", "Task success, cost and case-specific metrics", "Framework rộng; cần tự thiết kế scientific protocol", 5, "P1", "Không", "Không"),
    ("P46", "Multi-Agent", "AgentVerse: Facilitating Multi-Agent Collaboration and Exploring Emergent Behaviors", "Chen et al.", 2024, "ICLR", "https://openreview.net/forum?id=EHg5GDnyq1", "https://github.com/OpenBMB/AgentVerse", "Có", "Multi-agent task-solving benchmarks", "Recruitment, collaborative decision, action và evaluation phases", "Task success and benchmark-specific scores", "Nhiều role không đồng nghĩa hiệu quả; overhead cao", 4, "P1", "Không", "Không"),
    ("P47", "Multi-Agent", "MetaGPT: Meta Programming for Multi-Agent Collaborative Framework", "Hong et al.", 2024, "ICLR", "https://arxiv.org/abs/2308.00352", "https://github.com/FoundationAgents/MetaGPT", "Có", "Software generation benchmarks", "Encode SOP vào multi-agent software workflow", "Executable rate, human evaluation, cost", "Miền software engineering, không trực tiếp RAG/learning", 3, "P2", "Không", "Không"),
    ("P48", "Agent Evaluation", "AgentBench: Evaluating LLMs as Agents", "Liu et al.", 2024, "ICLR", "https://openreview.net/forum?id=zAdUB0aCTQ", "https://github.com/THUDM/AgentBench", "Có", "8 interactive environments", "Benchmark agent reasoning, tool use và interaction", "Task success by environment", "Không chuyên retrieval/citation hoặc giáo dục", 5, "P0", "Có", "Không"),
    ("P49", "Agent Runtime", "An LLM Compiler for Parallel Function Calling", "Kim et al.", 2024, "ICML", "https://arxiv.org/abs/2312.04511", "https://github.com/SqueezeAILab/LLMCompiler", "Có", "Tool-use and multi-step benchmarks", "DAG planning và parallel tool execution", "Latency, cost, accuracy", "Planner errors có thể lan truyền; cần dependency contract", 5, "P1", "Không", "Không"),
    ("P50", "Learning Analytics", "Knowledge Tracing: Modeling the Acquisition of Procedural Knowledge", "Corbett and Anderson", 1994, "User Modeling and User-Adapted Interaction", "https://link.springer.com/article/10.1007/BF01099821", "", "Không", "Cognitive Tutor interaction logs", "Bayesian Knowledge Tracing nền tảng", "Prediction accuracy/model fit", "Giả định đơn giản, khó biểu diễn quan hệ concept phức tạp", 5, "P0", "Không", "Không"),
    ("P51", "Learning Analytics", "Deep Knowledge Tracing", "Piech et al.", 2015, "NeurIPS", "https://papers.nips.cc/paper/2015/hash/bac9162b47c56fc8a4d2a519803d51b3-Abstract.html", "https://github.com/chrispiech/DeepKnowledgeTracing", "Có", "Khan Academy, ASSISTments", "RNN mô hình hóa chuỗi tương tác học tập", "AUC", "Khó giải thích và có vấn đề consistency", 5, "P0", "Không", "Không"),
    ("P52", "Learning Analytics", "Dynamic Key-Value Memory Networks for Knowledge Tracing", "Zhang et al.", 2017, "WWW", "https://arxiv.org/abs/1611.08108", "https://github.com/jennyzhang0215/DKVMN", "Có", "ASSISTments, Statics2011, synthetic data", "Key-value memory tách concept và mastery state", "AUC", "Cần question-concept mapping tốt", 4, "P1", "Không", "Không"),
    ("P53", "Learning Analytics", "A Self-Attentive Model for Knowledge Tracing", "Pandey and Karypis", 2019, "EDM", "https://arxiv.org/abs/1907.06837", "", "Chưa xác minh", "ASSISTments, Statics2011, synthetic datasets", "SAKT dùng self-attention cho interaction history", "AUC", "Không trực tiếp sinh study decision có giải thích", 4, "P1", "Không", "Không"),
    ("P54", "Learning Analytics", "Context-Aware Attentive Knowledge Tracing", "Ghosh et al.", 2020, "KDD", "https://arxiv.org/abs/2007.12324", "https://github.com/arghosh/AKT", "Có", "ASSISTments, EdNet and KT benchmarks", "AKT dùng monotonic attention và contextual representations", "AUC, accuracy", "Knowledge tracing score chưa phải next-best-action ground truth", 5, "P0", "Có", "Không"),
    ("P55", "Learning Analytics", "SAINT: Towards an Interpretable Knowledge Tracing Model Using Transformer", "Choi et al.", 2020, "LAK", "https://arxiv.org/abs/2002.07033", "", "Chưa xác minh", "EdNet", "Encoder-decoder Transformer cho exercise/response sequence", "AUC", "Cần sequence preprocessing và concept metadata", 5, "P1", "Không", "Không"),
    ("P56", "Learning Analytics", "SAINT+: Integrating Temporal Features for EdNet Correctness Prediction", "Shin et al.", 2021, "LAK", "https://arxiv.org/abs/2010.12042", "", "Chưa xác minh", "EdNet", "Bổ sung elapsed time và lag time vào SAINT", "AUC", "Tập trung correctness prediction, không evidence-grounded recommendation", 5, "P1", "Không", "Không"),
    ("P57", "Education Dataset", "EdNet: A Large-Scale Hierarchical Dataset in Education", "Choi et al.", 2019, "AIED Workshop/arXiv", "https://arxiv.org/abs/1912.03072", "https://github.com/riiid/ednet", "Có", "EdNet KT1-KT4", "131M+ interactions, 784K+ learners và nhiều loại hành vi", "Dataset statistics; downstream KT metrics", "Rất lớn; license phi thương mại; không có gold best action", 5, "P0", "Có", "Không"),
    ("P58", "Learning Analytics", "Deep-IRT: Make Deep Learning Based Knowledge Tracing Explainable Using Item Response Theory", "Yeung", 2019, "EDM", "https://arxiv.org/abs/1904.11738", "", "Chưa xác minh", "ASSISTments, Statics2011", "Kết hợp deep KT với ability/difficulty theo IRT", "AUC and interpretability analysis", "Giải thích giới hạn ở learner/item parameters", 4, "P1", "Không", "Không"),
    ("P59", "Learning Analytics", "Graph-based Knowledge Tracing: Modeling Student Proficiency Using Graph Neural Network", "Nakagawa et al.", 2019, "IEEE/WIC/ACM WI", "https://arxiv.org/abs/1905.10991", "", "Chưa xác minh", "ASSISTments and KT datasets", "GNN mô hình hóa quan hệ giữa knowledge concepts", "AUC", "Phụ thuộc graph chất lượng; không xử lý học liệu đa phương thức", 4, "P1", "Không", "Không"),
    ("P60", "Learning Analytics", "simpleKT: A Simple But Tough-to-Beat Baseline for Knowledge Tracing", "Liu et al.", 2023, "ICLR", "https://openreview.net/forum?id=9_hQCSBarh", "https://github.com/pykt-team/pykt-toolkit", "Có", "Multiple public KT datasets", "Baseline Transformer gọn nhưng mạnh cho KT", "AUC, accuracy", "Không sinh quyết định học tập hoặc evidence", 5, "P0", "Không", "Không"),
]


DETAILS = {
    "P03": ("Dense retrieval có vượt sparse retrieval cho open-domain QA?", "Dual encoder mã hóa query/passage; inner-product search; reader sinh/chọn đáp án.", "Question -> top-k passages -> reader answer.", "NQ, TriviaQA, WebQuestions, CuratedTREC, SQuAD", "BM25 và các neural retrievers trước DPR", "Recall@k, Exact Match", "Dense retrieval tạo baseline mạnh và được dùng rộng rãi trong RAG.", "Không có verification hoặc multimodal locator.", "B2 Vector RAG và dense branch của B3/P1.", "Tái lập index nhỏ trên corpus nội bộ; khóa embedding và top-k."),
    "P05": ("Kết hợp retrieval với generator có cải thiện knowledge-intensive tasks không?", "RAG-Sequence/RAG-Token kết hợp dense retriever với seq2seq generator.", "Question -> retrieve Wikipedia passages -> conditional generation.", "NQ, TriviaQA, WebQuestions, CuratedTREC, FEVER", "Parametric seq2seq và retrieve-then-extract", "EM, accuracy và generation metrics", "Bài báo báo SOTA trên ba open-domain QA tasks và factual generation tốt hơn parametric-only baseline.", "Retrieval lỗi vẫn dẫn đến answer lỗi; provenance chưa đủ claim-level.", "B3 Standard/Hybrid RAG scientific baseline.", "Dùng cùng generator với P1; không fine-tune nếu ngoài phạm vi và phải ghi rõ."),
    "P11": ("Mô hình có thể tự quyết định retrieve và tự critique output không?", "Reflection tokens cho retrieve, relevance, support và utility; train critic/generator.", "Prompt -> optional retrieve -> generate segment -> critique/rank.", "PopQA, TriviaQA, PubHealth và long-form generation", "RAG và instruction-tuned LMs", "Accuracy, FactScore, citation/utility metrics", "Self-reflection cải thiện factuality và citation trong các thiết lập được báo cáo.", "Cần training/checkpoints và không phải drop-in orchestration thuần API.", "B4 self-reflective baseline; thiết kế Critic labels.", "Dùng official checkpoint hoặc tái hiện inference policy; không gọi prompt-only là Self-RAG nguyên bản."),
    "P12": ("Làm gì khi retrieved documents sai hoặc không đủ?", "Retriever evaluator phân loại correct/ambiguous/incorrect; refine và web fallback.", "Query -> retrieve -> grade -> refine/search -> generate.", "PopQA, PubHealth, ARC-Challenge, biography generation", "RAG và Self-RAG-related settings", "Accuracy, FactScore và citation-related metrics", "Corrective actions cải thiện robustness trên bốn datasets theo bài báo.", "Web fallback xung đột private-corpus/RAG-only policy và tăng variance.", "B4 corrective baseline; error taxonomy và retrieve_more action.", "Thay web fallback bằng scoped internal retrieval trong thí nghiệm chính; ghi rõ adaptation."),
    "P13": ("Hierarchical summaries có giúp QA trên tài liệu dài không?", "Cluster embeddings đệ quy, tạo summaries và tree-organized retrieval.", "Document chunks -> hierarchy -> retrieve nodes -> answer.", "NarrativeQA, QASPER, QuALITY", "Flat retrieval and long-context baselines", "Dataset-specific accuracy/F1", "RAPTOR cải thiện các long-document QA benchmarks trong paper.", "Summary hallucination có thể lan lên node cha; indexing cost cao.", "Ablation hierarchical context cho tài liệu học dài.", "Đo cả quality và indexing token/cost; giữ corpus snapshot."),
    "P14": ("Có nên thay đổi số bước retrieval theo độ phức tạp câu hỏi?", "Classifier chọn no retrieval, single-step hoặc iterative strategy.", "Question -> complexity route -> selected RAG strategy.", "Single-hop và multi-hop QA suites", "Always retrieve và fixed strategy baselines", "EM/F1 và efficiency", "Adaptive routing cải thiện cân bằng quality/efficiency theo paper.", "Classifier có domain shift; label complexity có thể tốn công.", "Request Router cho Fast/Standard/Multi-Agent.", "Tạo gold route cho internal subset và báo routing confusion matrix."),
    "P15": ("Global sensemaking trên corpus lớn có tốt hơn flat RAG không?", "LLM entity graph, community detection, community summaries và map-reduce response.", "Corpus -> graph/community reports -> global query -> aggregate.", "Private long-form corpora", "Conventional RAG", "Comprehensiveness, diversity, empowerment, directness", "GraphRAG cải thiện global questions trong corpus quy mô lớn theo paper.", "Indexing cost cao và không tối ưu cho mọi local factual query.", "Graph tool/ablation, không dùng mặc định mọi query.", "Tách local/global question set; đo index cost và citation trace."),
    "P19": ("Làm sao xây hallucination detector đáng tin cho RAG?", "Corpus gần 18K model responses với annotation case/word level.", "Retrieved context + response -> hallucination labels.", "RAGTruth", "Prompt-based detectors và fine-tuned smaller models", "Precision, Recall, F1", "Fine-tuned smaller model có thể cạnh tranh với prompt-based stronger LLMs theo paper.", "Không đo full retrieval pipeline hoặc page/timestamp citation.", "Auxiliary Critic benchmark và claim taxonomy.", "Không trộn RAGTruth train vào internal test; báo transfer result riêng."),
    "P21": ("Multi-agent filtering có giảm tác động của noisy retrieval không?", "Nhiều Agent phối hợp đánh giá/lọc retrieved documents trước generation.", "Question -> retrieval -> agent filtering -> generation.", "Open-domain QA benchmarks trong paper", "RAG and filtering baselines", "Answer accuracy, consistency, efficiency", "Paper báo cải thiện consistency và answer accuracy.", "Cần xác minh official code, exact cost và khả năng tái lập.", "Baseline gần nhất với Evidence Agent; phân biệt filtering và full workflow.", "Đọc kỹ appendix, xin/kiểm tra code; không tuyên bố reproduction trước khi chạy."),
    "P31": ("Có thể reasoning qua text, table và image trong một câu hỏi không?", "Sinh complex cross-modal questions và ImplicitDecomp multi-hop model.", "Question -> modality retrieval/reasoning -> answer.", "MultiModalQA, 29,918 questions", "Strong single/multi-modal baselines", "EM, F1", "Cross-modal F1 51.7 của ImplicitDecomp so với baseline 38.2 và human 90.1 theo paper.", "Không có audio/video, personalized history hoặc agent trace.", "D1 public benchmark cho T1 multimodal evidence QA.", "Giữ official split và scorer; map evidence sang Evidence schema."),
    "P36": ("Multimodal LLM có hiểu document dài chứa layout/visualization không?", "Benchmark tài liệu dài với evidence ở text, layout và figures/tables.", "Long document pages -> multimodal QA.", "MMLongBench-Doc", "Long-context multimodal and text-only systems", "Accuracy và breakdown theo evidence type", "Cho thấy document dài và cross-page evidence vẫn khó với hệ thống hiện đại.", "API/model version thay đổi; inference cost lớn.", "Stress test document evidence và page locator.", "Chọn subset phù hợp budget; khóa model version và document rendering."),
    "P40": ("Reasoning kết hợp tool action có tốt hơn reasoning/action riêng không?", "Interleave Thought, Action và Observation trong trajectory.", "Task -> action/tool -> observation -> next action -> answer.", "HotpotQA, FEVER, ALFWorld, WebShop", "CoT-only và action-only", "EM/F1 và success rate", "ReAct cải thiện interpretability/action grounding trên các tasks được báo cáo.", "Trace dài, prompt-sensitive và có thể lặp; không tự bảo đảm evidence.", "Agent loop contract và bounded action/re-plan.", "UI chỉ hiển thị plan/action/evidence summary, không raw private reasoning."),
    "P48": ("Đánh giá LLM như Agent trên nhiều môi trường thế nào?", "8 interactive environments với task-specific success criteria.", "Instruction -> actions -> environment observations -> terminal state.", "AgentBench environments", "Nhiều commercial/open LLM agents", "Task success by environment", "Benchmark chỉ ra khoảng cách lớn giữa model và yêu cầu Agent thực tế.", "Không chuyên RAG/citation/education.", "Thiết kế Task Completion và Tool Selection evaluation.", "Tạo education-specific environment nhỏ theo cùng nguyên tắc terminal success."),
    "P54": ("Attention có mô hình hóa learner context và quên theo thời gian tốt hơn không?", "Monotonic attention với context-aware representations.", "Exercise/response sequence -> correctness probability.", "ASSISTments, EdNet and KT benchmarks", "BKT, DKT, DKVMN, SAKT", "AUC, accuracy", "AKT đạt kết quả mạnh trên nhiều KT datasets theo paper.", "Correctness prediction không tương đương best learning action.", "Learner-state baseline và weak-concept signal.", "Chạy subset EdNet theo temporal split; không dùng future interactions."),
    "P57": ("Cần dataset quy mô nào để đánh giá learner modeling thực tế?", "Bốn cấp KT1-KT4 gồm question solving và các activity khác.", "Timestamped learner events -> KT/behavior modeling.", "EdNet", "So sánh quy mô với ASSISTments/Junyi và datasets cũ", "Dataset statistics; downstream AUC tùy model", "131,441,538 interactions từ 784,309 learners theo paper.", "Rất lớn, phi thương mại và không gán nhãn next-best-action.", "D2 learner sequence dataset; không dùng trực tiếp làm gold recommendation.", "Dùng fixed subset/seed, temporal split và lưu manifest/license."),
}


MODEL_COMPARISON = [
    ("M1", "P01", "DrQA", "2017 (<2020)", "Sparse document retrieval + extractive reader", "Không", "Không", "Không", "Có", "Baseline lịch sử B1", "Nhanh, dễ hiểu, code có sẵn", "Extractive/text-only; không Critic hoặc multimodal"),
    ("M2", "P05", "RAG", "2020", "Dense retriever + seq2seq generator", "Không", "Không", "Không", "Có", "Baseline chuẩn B2/B3", "Nền tảng RAG được trích dẫn rộng", "Phụ thuộc retrieval; không self-verification"),
    ("M3", "P11", "Self-RAG", "2024", "Retrieve/generate/critique bằng reflection tokens", "Có", "Có", "Không", "Có", "Baseline self-reflective B4", "Critique relevance/support/utility", "Cần training/checkpoint chuyên biệt"),
    ("M4", "P12", "CRAG", "2024", "Retrieval evaluator + corrective actions", "Có", "Có giới hạn", "Không", "Có", "Baseline corrective B4", "Xử lý retrieval sai/không rõ", "Web fallback khó công bằng với private corpus"),
    ("M5", "P21", "MAIN-RAG", "2025 (2024-2025)", "Multi-agent filtering trước generation", "Có", "Có", "Có", "Chưa xác minh", "Đối sánh gần P1 nhất", "Nhắm trực tiếp noisy retrieval", "Cần xác minh code và overhead"),
]


DATASETS = [
    ("D1", "MultiModalQA", "Multimodal QA", "Text, table, image", "29,918 questions", "Official split", "Gold answer + supporting modality/evidence", "EM, F1, retrieval metrics", "https://arxiv.org/abs/2104.06039", "Cần kiểm tra repo/license trước tải", "Cốt lõi T1", "Chưa tải"),
    ("D2", "EdNet", "Knowledge tracing/learner state", "Temporal learner events", "131,441,538 interactions; 784,309 learners", "Temporal user split/subset có seed", "Correctness and timestamped activities", "AUC, accuracy, log loss", "https://arxiv.org/abs/1912.03072", "CC BY-NC 4.0 theo paper; xác minh lại", "Cốt lõi T3; không phải gold recommendation", "Chưa tải"),
    ("D3", "TheDocAI Learning Evidence Benchmark", "Vietnamese multimodal evidence QA + multi-step tasks", "PDF/Office/table/image/audio-video transcript", "Pilot 100-150 questions", "Split theo document/topic; test khóa checksum", "Gold answer + page/bbox/sheet-cell/timestamp + answerability", "Faithfulness, Citation F1, Task Completion", "Nội bộ", "Chỉ phát hành dữ liệu có quyền chia sẻ", "Cốt lõi end-to-end", "Chưa annotation"),
    ("D4", "RAGTruth", "Hallucination detection", "Text context + generated responses", "Gần 18,000 responses", "Official split", "Case-level và word-level hallucination", "Precision, Recall, F1", "https://aclanthology.org/2024.acl-long.585/", "Kiểm tra license repository", "Bổ trợ Critic", "Chưa tải"),
    ("D5", "MMLongBench-Doc", "Long-document multimodal QA", "Long PDF pages, layout, figures, tables", "Theo official release", "Official split", "Answer/evidence type", "Accuracy and evidence breakdown", "https://arxiv.org/abs/2407.01523", "Kiểm tra license/repo", "Bổ trợ stress test", "Chưa tải"),
    ("D6", "LongVideoBench", "Long-video QA", "Video, subtitles, frames", "Theo official release", "Official split/subset", "Multiple-choice answers and temporal context", "Accuracy", "https://arxiv.org/abs/2407.15754", "Kiểm tra license/data access", "Bổ trợ video evidence", "Chưa tải"),
]


EXPERIMENTS = [
    ("E01", "B0", "Direct LLM", "Không retrieval", "Không", "D1,D3", "RQ1", "Answer metrics, hallucination, latency", "Chưa chạy"),
    ("E02", "B1", "BM25 + LLM", "Sparse top-k", "Không", "D1,D3", "RQ1", "Recall@k, answer/citation metrics", "Chưa chạy"),
    ("E03", "B2", "Vector RAG", "Dense top-k", "Không", "D1,D3", "RQ1", "Recall@k, answer/citation metrics", "Chưa chạy"),
    ("E04", "B3", "Current Hybrid RAG", "BM25 + vector + configured graph/rerank", "Current quality pipeline", "D1,D3", "RQ1", "Faithfulness, Citation F1, latency/cost", "Chưa chạy scientific baseline"),
    ("E05", "B4", "Corrective/Self-reflective RAG", "Retrieve + correction", "Self/corrective", "D1,D3,D4", "RQ1,RQ2", "Hallucination, false refusal, citation", "Chưa chạy"),
    ("E06", "B5", "MAIN-RAG/multi-agent filtering reproduction", "Retrieve + agent filtering", "Pre-generation filtering", "D1,D3", "RQ1,RQ2", "Answer/citation metrics, consistency, latency/cost", "Chưa xác minh khả năng tái lập"),
    ("E07", "P0", "Coordinator + Evidence, no Critic", "Agent-selected retrieval", "Không Critic", "D1,D3", "RQ1,RQ2", "Task completion, tool accuracy, citation", "Chưa triển khai"),
    ("E08", "P1", "Full Evidence-Critic Multi-Agent", "Evidence Agent", "Critic + bounded re-plan", "D1,D3,D4", "RQ1,RQ2", "All QA/agent/efficiency metrics", "Chưa triển khai"),
    ("E09", "D0", "Rule-only learning decision", "Learner statistics", "Rule validation", "D2,D3 decision cases", "RQ3", "AUC/NDCG/expert agreement", "Chưa chạy"),
    ("E10", "D1", "LLM-only decision", "History summary", "Không evidence Critic", "D2,D3 decision cases", "RQ3", "NDCG/expert agreement/calibration", "Chưa chạy"),
    ("E11", "D2", "Hybrid RAG + learner context", "Hybrid evidence + learner context", "Không Critic", "D2,D3 decision cases", "RQ3", "NDCG/expert agreement/calibration", "Chưa chạy"),
    ("E12", "P2", "LearningDecisionAgent", "Learner state + verified evidence", "Decision Critic", "D2,D3 decision cases", "RQ3", "NDCG/expert agreement/calibration/cost", "Chưa triển khai"),
]


COLORS = {
    "navy": "17365D",
    "blue": "2F75B5",
    "light_blue": "D9EAF7",
    "green": "70AD47",
    "light_green": "E2F0D9",
    "yellow": "FFF2CC",
    "orange": "F4B183",
    "red": "C00000",
    "light_red": "FCE4D6",
    "gray": "E7E6E6",
    "dark": "1F1F1F",
    "white": "FFFFFF",
}


def style_sheet(ws, widths: dict[str, float], freeze: str = "A2") -> None:
    ws.freeze_panes = freeze
    ws.sheet_view.showGridLines = False
    for column, width in widths.items():
        ws.column_dimensions[column].width = width


def style_header(ws, row: int, start: int, end: int) -> None:
    fill = PatternFill("solid", fgColor=COLORS["navy"])
    for cell in ws.iter_cols(min_col=start, max_col=end, min_row=row, max_row=row):
        c = cell[0]
        c.fill = fill
        c.font = Font(color=COLORS["white"], bold=True)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[row].height = 34


def add_table(ws, name: str, ref: str) -> None:
    table = Table(displayName=name, ref=ref)
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(table)


def add_hyperlinks(ws, columns: list[int], start_row: int, end_row: int) -> None:
    for row in range(start_row, end_row + 1):
        for col in columns:
            cell = ws.cell(row=row, column=col)
            if isinstance(cell.value, str) and cell.value.startswith("http"):
                cell.hyperlink = cell.value
                cell.style = "Hyperlink"


def apply_body_style(ws, min_row: int, max_row: int, min_col: int, max_col: int) -> None:
    thin = Side(style="thin", color="D9E2F3")
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(bottom=thin)


def add_list_validation(ws, formula: str, cell_range: str) -> None:
    validation = DataValidation(type="list", formula1=f'"{formula}"', allow_blank=True)
    validation.error = "Vui lòng chọn một giá trị trong danh sách."
    validation.errorTitle = "Giá trị không hợp lệ"
    ws.add_data_validation(validation)
    validation.add(cell_range)


def build_overview(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "00_Tong_quan"
    ws.merge_cells("A1:F1")
    ws["A1"] = "THEDOCAI - PAPER REVIEW & EXPERIMENT TRACKER"
    ws["A1"].font = Font(size=18, bold=True, color=COLORS["white"])
    ws["A1"].fill = PatternFill("solid", fgColor=COLORS["navy"])
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 36

    ws.merge_cells("A2:F2")
    ws["A2"] = "Đề tài: Evidence-Critic Multi-Agent RAG cho phân tích học liệu đa phương thức và quyết định học tập cá nhân"
    ws["A2"].alignment = Alignment(horizontal="center", wrap_text=True)
    ws["A2"].font = Font(italic=True, color=COLORS["navy"])

    ws.append([])
    ws.append(["Liên kết bắt buộc", "Giá trị nhóm điền", "Quyền chia sẻ", "Trạng thái", "Ghi chú", "Owner"])
    links = [
        ("Link báo cáo", "", "Private; edit cho email TDTU của GV", "Chưa điền", "Theo template Khoa", "Cả nhóm"),
        ("Link Overleaf", "", "Private; edit cho tài khoản Overleaf GV", "Chưa điền", "Manuscript tiếng Anh", "Người 2"),
        ("Link GitHub", "", "Private; edit cho GitHub GV", "Chưa điền", "README + reproducible experiments", "Người 1"),
        ("Link Google Sheets", "", "Private; edit cho email TDTU của GV", "Chưa điền", "Có thể upload workbook này lên Drive", "Cả nhóm"),
        ("Link report tuần", "", "Private; edit cho email TDTU của GV", "Chưa điền", "Cập nhật hàng tuần", "Cả nhóm"),
    ]
    for item in links:
        ws.append(item)
    style_header(ws, 4, 1, 6)
    apply_body_style(ws, 5, 9, 1, 6)
    for row in range(5, 10):
        ws.cell(row, 2).fill = PatternFill("solid", fgColor=COLORS["yellow"])
        ws.cell(row, 4).font = Font(color=COLORS["red"], bold=True)

    ws.append([])
    ws.append(["KPI theo yêu cầu giảng viên", "Kết quả hiện tại", "Mục tiêu", "Đạt?", "Cách tính", "Lưu ý"])
    kpi_rows = [
        ("Paper đọc rộng", "=COUNTA('01_60_Papers'!A2:A200)", 60, "=IF(B12>=C12,\"Đạt\",\"Thiếu\")", "Đếm metadata paper", "Không đồng nghĩa đã đọc xong"),
        ("Paper chọn đọc chi tiết", "=COUNTIF('01_60_Papers'!Q2:Q200,\"Có\")", 15, "=IF(B13=C13,\"Đạt\",\"Kiểm tra\")", "Cột Chọn 15", "Phải hoàn thiện sheet 02"),
        ("Mô hình đối sánh", "=COUNTIF('01_60_Papers'!R2:R200,\"Có\")", 5, "=IF(B14=C14,\"Đạt\",\"Kiểm tra\")", "Cột Chọn 5", "1 trước 2020, 3 trong 2020-2024, 1 trong 2024-2025"),
        ("Dataset thực nghiệm", "=COUNTA('04_Datasets'!A2:A100)", 2, "=IF(B15>=C15,\"Đạt\",\"Thiếu\")", "Đếm datasets", "Phải kiểm tra license và split"),
        ("Paper đã đọc chi tiết", "=COUNTIF('01_60_Papers'!P2:P200,\"Đã đọc chi tiết\")+COUNTIF('01_60_Papers'!P2:P200,\"Đã tái lập\")", 15, "=IF(B16>=C16,\"Đạt\",\"Đang làm\")", "Dựa trạng thái đọc", "Ban đầu chưa đạt là đúng"),
    ]
    for item in kpi_rows:
        ws.append(item)
    style_header(ws, 11, 1, 6)
    apply_body_style(ws, 12, 16, 1, 6)
    ws.conditional_formatting.add("D12:D16", FormulaRule(formula=["D12=\"Đạt\""], fill=PatternFill("solid", fgColor=COLORS["light_green"])))
    ws.conditional_formatting.add("D12:D16", FormulaRule(formula=["D12<>\"Đạt\""], fill=PatternFill("solid", fgColor=COLORS["yellow"])))

    ws.append([])
    ws.append(["Quy ước trạng thái", "Ý nghĩa", "Không được hiểu là", "", "", ""])
    conventions = [
        ("Chưa đọc", "Mới thu thập metadata", "Nhóm đã hiểu paper"),
        ("Đọc lướt", "Đã đọc abstract/introduction/conclusion", "Đã kiểm tra architecture và experiment"),
        ("Đang đọc chi tiết", "Đang điền sheet 02", "Đã tái lập kết quả"),
        ("Đã đọc chi tiết", "Đã kiểm tra method/dataset/baseline/result/limitation", "Đã chạy code"),
        ("Đã tái lập", "Đã chạy code/config và lưu report", "Kết quả giống tuyệt đối mọi môi trường"),
    ]
    for status, meaning, not_meaning in conventions:
        ws.append([status, meaning, not_meaning, "", "", ""])
    style_header(ws, 18, 1, 6)
    apply_body_style(ws, 19, 23, 1, 3)
    style_sheet(ws, {"A": 30, "B": 38, "C": 36, "D": 18, "E": 42, "F": 16}, "A4")


def build_papers(wb: Workbook) -> None:
    ws = wb.create_sheet("01_60_Papers")
    headers = [
        "ID", "Nhóm", "Tên bài báo", "Tác giả", "Năm", "Tạp chí/Hội nghị", "Link paper",
        "Link source code", "Trạng thái code", "Dataset", "Đóng góp chính", "Metrics",
        "Hạn chế liên quan đề tài", "Liên quan (1-5)", "Ưu tiên", "Trạng thái đọc",
        "Chọn 15", "Chọn 5", "Ghi chú của nhóm",
    ]
    ws.append(headers)
    for paper in PAPERS:
        (
            pid, category, title, authors, year, venue, paper_url, code_url, code_status,
            datasets, contribution, metrics, limitation, relevance, priority, detailed, comparison,
        ) = paper
        status = "Đọc lướt" if detailed == "Có" else "Chưa đọc"
        ws.append([
            pid, category, title, authors, year, venue, paper_url, code_url, code_status,
            datasets, contribution, metrics, limitation, relevance, priority, status,
            detailed, comparison, "Cần nhóm xác minh metadata/kết quả trước khi trích dẫn chính thức.",
        ])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(PAPERS) + 1, 1, len(headers))
    add_hyperlinks(ws, [7, 8], 2, len(PAPERS) + 1)
    add_table(ws, "PapersTable", f"A1:S{len(PAPERS) + 1}")
    add_list_validation(ws, "Có,Không,Không chính thức,Có dataset,Chưa xác minh", "I2:I200")
    add_list_validation(ws, "P0,P1,P2", "O2:O200")
    add_list_validation(ws, "Chưa đọc,Đọc lướt,Đang đọc chi tiết,Đã đọc chi tiết,Đã tái lập", "P2:P200")
    add_list_validation(ws, "Có,Không", "Q2:R200")
    ws.conditional_formatting.add("N2:N200", CellIsRule(operator="greaterThanOrEqual", formula=["5"], fill=PatternFill("solid", fgColor=COLORS["light_green"])))
    ws.conditional_formatting.add("O2:O200", FormulaRule(formula=["O2=\"P0\""], fill=PatternFill("solid", fgColor=COLORS["yellow"])))
    ws.conditional_formatting.add("Q2:R200", FormulaRule(formula=["Q2=\"Có\""], fill=PatternFill("solid", fgColor=COLORS["light_blue"])))
    style_sheet(ws, {
        "A": 8, "B": 20, "C": 52, "D": 23, "E": 9, "F": 22, "G": 38, "H": 38,
        "I": 18, "J": 35, "K": 45, "L": 28, "M": 45, "N": 15, "O": 11, "P": 20,
        "Q": 11, "R": 11, "S": 42,
    })


def build_details(wb: Workbook) -> None:
    ws = wb.create_sheet("02_15_Doc_chi_tiet")
    headers = [
        "ID", "Tên bài báo", "Research question", "Phương pháp/kiến trúc", "Input -> Output",
        "Dataset", "Baseline trong paper", "Metrics", "Kết quả chính đã sàng lọc",
        "Hạn chế", "Kế thừa vào TheDocAI", "Việc cần tái lập/kiểm tra", "Link paper",
        "Link code", "Trạng thái xác minh",
    ]
    ws.append(headers)
    paper_by_id = {paper[0]: paper for paper in PAPERS}
    for pid, detail in DETAILS.items():
        paper = paper_by_id[pid]
        ws.append([
            pid, paper[2], *detail, paper[6], paper[7],
            "Bản phân tích ban đầu - cần thành viên đọc toàn văn và xác minh bảng kết quả",
        ])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(DETAILS) + 1, 1, len(headers))
    add_hyperlinks(ws, [13, 14], 2, len(DETAILS) + 1)
    add_table(ws, "DetailedPapersTable", f"A1:O{len(DETAILS) + 1}")
    add_list_validation(ws, "Chưa xác minh,Đang đọc toàn văn,Đã xác minh paper,Đã chạy code", "O2:O100")
    style_sheet(ws, {
        "A": 8, "B": 48, "C": 42, "D": 50, "E": 38, "F": 34, "G": 35, "H": 26,
        "I": 48, "J": 42, "K": 46, "L": 48, "M": 38, "N": 38, "O": 28,
    })


def build_model_comparison(wb: Workbook) -> None:
    ws = wb.create_sheet("03_5_Mo_hinh_doi_sanh")
    headers = [
        "Mã", "Paper ID", "Mô hình/phương pháp", "Mốc năm", "Kiến trúc", "Có correction",
        "Có Critic", "Multi-Agent", "Source code", "Vai trò thực nghiệm", "Điểm mạnh",
        "Hạn chế", "Điều kiện triển khai công bằng", "Trạng thái reproduction",
    ]
    ws.append(headers)
    for model in MODEL_COMPARISON:
        ws.append([
            *model,
            "Cùng corpus/split/generator/token budget; ghi rõ adaptation nếu không dùng checkpoint gốc.",
            "Chưa chạy",
        ])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(MODEL_COMPARISON) + 1, 1, len(headers))
    add_table(ws, "ModelComparisonTable", f"A1:N{len(MODEL_COMPARISON) + 1}")
    add_list_validation(ws, "Chưa chạy,Đang cài đặt,Đã chạy pilot,Đã chạy chính thức,Không tái lập được", "N2:N50")
    style_sheet(ws, {
        "A": 8, "B": 10, "C": 28, "D": 18, "E": 42, "F": 16, "G": 13,
        "H": 14, "I": 16, "J": 28, "K": 38, "L": 42, "M": 50, "N": 24,
    })


def build_datasets(wb: Workbook) -> None:
    ws = wb.create_sheet("04_Datasets")
    headers = [
        "ID", "Dataset", "Bài toán", "Modalities", "Quy mô", "Split dự kiến", "Nhãn/ground truth",
        "Metrics", "Link", "License/quyền sử dụng", "Vai trò", "Trạng thái", "Owner", "Checksum/version",
    ]
    ws.append(headers)
    for dataset in DATASETS:
        ws.append([*dataset, "Chưa phân công", "Chưa khóa"])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(DATASETS) + 1, 1, len(headers))
    add_hyperlinks(ws, [9], 2, len(DATASETS) + 1)
    add_table(ws, "DatasetsTable", f"A1:N{len(DATASETS) + 1}")
    add_list_validation(ws, "Chưa tải,Đang kiểm tra license,Đã tải,Đã chuẩn hóa,Đã khóa split,Chưa annotation,Đang annotation,Đã annotation", "L2:L100")
    add_list_validation(ws, "Người 1,Người 2,Cả nhóm,Chưa phân công", "M2:M100")
    style_sheet(ws, {
        "A": 8, "B": 30, "C": 34, "D": 30, "E": 30, "F": 36, "G": 45,
        "H": 30, "I": 40, "J": 38, "K": 32, "L": 22, "M": 18, "N": 24,
    })


def build_experiments(wb: Workbook) -> None:
    ws = wb.create_sheet("05_Ma_tran_thuc_nghiem")
    headers = [
        "ID", "Cấu hình", "Tên", "Retrieval/context", "Verification", "Dataset", "RQ",
        "Metrics chính", "Trạng thái", "Generator model", "Embedding/reranker", "Seed",
        "Config path", "Raw output path", "Kết quả", "Ghi chú lỗi",
    ]
    ws.append(headers)
    for experiment in EXPERIMENTS:
        ws.append([*experiment, "Chưa khóa", "Chưa khóa", "Chưa khóa", "", "", "", ""])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(EXPERIMENTS) + 1, 1, len(headers))
    add_table(ws, "ExperimentsTable", f"A1:P{len(EXPERIMENTS) + 1}")
    add_list_validation(ws, "Chưa chạy,Chưa chạy scientific baseline,Chưa xác minh khả năng tái lập,Chưa triển khai,Đang chạy,Hoàn thành,Lỗi", "I2:I100")
    style_sheet(ws, {
        "A": 8, "B": 12, "C": 38, "D": 38, "E": 34, "F": 24, "G": 18, "H": 42,
        "I": 30, "J": 26, "K": 30, "L": 14, "M": 35, "N": 35, "O": 30, "P": 42,
    })


def build_progress(wb: Workbook) -> None:
    ws = wb.create_sheet("06_Tien_do_doc_paper")
    headers = [
        "Tuần", "Thành viên", "Paper ID", "Mục tiêu đọc", "Ngày bắt đầu", "Ngày hoàn thành",
        "Trạng thái", "Link ghi chú", "Kết quả/điểm rút ra", "Vấn đề cần trao đổi", "GV góp ý",
    ]
    ws.append(headers)
    for week in range(4, 17):
        ws.append([week, "Người 1", "", "", "", "", "Chưa bắt đầu", "", "", "", ""])
        ws.append([week, "Người 2", "", "", "", "", "Chưa bắt đầu", "", "", "", ""])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, 27, 1, len(headers))
    add_table(ws, "ReadingProgressTable", "A1:K27")
    add_list_validation(ws, "Người 1,Người 2,Cả nhóm", "B2:B200")
    add_list_validation(ws, "Chưa bắt đầu,Đang đọc,Đã đọc lướt,Đã đọc chi tiết,Đã tái lập,Bị chặn", "G2:G200")
    style_sheet(ws, {
        "A": 10, "B": 15, "C": 12, "D": 38, "E": 16, "F": 18, "G": 20, "H": 36,
        "I": 48, "J": 42, "K": 42,
    })


def build_workbook() -> Workbook:
    wb = Workbook()
    build_overview(wb)
    build_papers(wb)
    build_details(wb)
    build_model_comparison(wb)
    build_datasets(wb)
    build_experiments(wb)
    build_progress(wb)
    wb.calculation.fullCalcOnLoad = True
    wb.calculation.forceFullCalc = True
    return wb


def validate_workbook(path: Path) -> None:
    workbook = load_workbook(path, data_only=False)
    expected_sheets = [
        "00_Tong_quan",
        "01_60_Papers",
        "02_15_Doc_chi_tiet",
        "03_5_Mo_hinh_doi_sanh",
        "04_Datasets",
        "05_Ma_tran_thuc_nghiem",
        "06_Tien_do_doc_paper",
    ]
    assert workbook.sheetnames == expected_sheets
    assert workbook["01_60_Papers"].max_row - 1 == 60
    assert workbook["02_15_Doc_chi_tiet"].max_row - 1 == 15
    assert workbook["03_5_Mo_hinh_doi_sanh"].max_row - 1 == 5
    assert workbook["04_Datasets"].max_row - 1 >= 2


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    workbook = build_workbook()
    workbook.save(OUTPUT)
    validate_workbook(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
