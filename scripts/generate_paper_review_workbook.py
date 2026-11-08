"""Generate the thesis paper-review workbook from reviewable source data."""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "reports" / "submission" / "THEDOCAI_PAPER_REVIEW_MATRIX.xlsx"
AUTHORS_PATH = ROOT / "scripts" / "data" / "paper_authors.json"


# The compact tuples retain a few legacy fields for source compatibility. Only
# the columns required for paper review and experiment design are exported.
PAPERS = [
    ("P01", "Retrieval/RAG", "Reading Wikipedia to Answer Open-Domain Questions", "Chen et al.", 2017, "ACL", "https://aclanthology.org/P17-1171/", "https://github.com/facebookresearch/DrQA", "Có", "SQuAD, CuratedTREC, WebQuestions, WikiMovies", "Retriever + neural reader cho open-domain QA", "Exact Match", "Pipeline extractive, chưa sinh đáp án dài hoặc citation đa phương thức", 4, "P0", "Không", "Có"),
    ("P02", "Multimodal RAG", "MuRAG: Multimodal Retrieval-Augmented Generator for Open Question Answering over Images and Text", "Chen et al.", 2022, "EMNLP", "https://aclanthology.org/2022.emnlp-main.375/", "", "Chưa xác minh", "WebQA, MultimodalQA", "Truy xuất từ external multimodal memory gồm ảnh và văn bản để hỗ trợ generation", "Exact Match, F1", "Chưa bao phủ learner state, audio/video và evidence locator của sản phẩm", 5, "P0", "Không", "Không"),
    ("P03", "Retrieval/RAG", "Dense Passage Retrieval for Open-Domain Question Answering", "Karpukhin et al.", 2020, "EMNLP", "https://aclanthology.org/2020.emnlp-main.550/", "https://github.com/facebookresearch/DPR", "Có", "Natural Questions, TriviaQA, WebQuestions, CuratedTREC, SQuAD", "Dual-encoder dense retrieval làm baseline vector search", "Recall@k, Exact Match", "Cần corpus/index lớn; không tự kiểm chứng answer", 5, "P0", "Có", "Không"),
    ("P04", "Retrieval/RAG", "REALM: Retrieval-Augmented Language Model Pre-Training", "Guu et al.", 2020, "ICML", "https://proceedings.mlr.press/v119/guu20a.html", "https://github.com/google-research/language/tree/master/language/realm", "Có", "Natural Questions, WebQuestions, CuratedTREC", "Kết hợp retrieval vào quá trình pre-training", "Exact Match", "Chi phí pre-training cao, khó phù hợp phạm vi nhóm", 3, "P2", "Không", "Không"),
    ("P05", "Retrieval/RAG", "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks", "Lewis et al.", 2020, "NeurIPS", "https://papers.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html", "https://github.com/huggingface/transformers", "Có", "Natural Questions, TriviaQA, WebQuestions, CuratedTREC, FEVER", "Nền tảng RAG kết hợp parametric và non-parametric memory", "Exact Match, accuracy, generation metrics", "Chất lượng phụ thuộc retriever; chưa có Critic/citation locator", 5, "P0", "Có", "Có"),
    ("P06", "Retrieval/RAG", "Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering", "Izacard and Grave", 2021, "EACL", "https://aclanthology.org/2021.eacl-main.74/", "https://github.com/facebookresearch/FiD", "Có", "Natural Questions, TriviaQA", "Fusion-in-Decoder tổng hợp nhiều passages", "Exact Match", "Context và compute tăng theo số passage", 4, "P1", "Không", "Không"),
    ("P07", "Multimodal RAG", "Retrieving Multimodal Information for Augmented Generation: A Survey", "Zhao et al.", 2023, "Findings of EMNLP", "https://aclanthology.org/2023.findings-emnlp.314/", "", "Không áp dụng", "146 papers về image, code, table, graph, audio và video", "Hệ thống hóa cách retrieval đa modality hỗ trợ generation", "Survey taxonomy", "Là survey, không cung cấp một baseline thực nghiệm duy nhất", 5, "P0", "Không", "Không"),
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
    ("P47", "Multimodal RAG", "Ask in Any Modality: A Comprehensive Survey on Multimodal Retrieval-Augmented Generation", "Abootorabi et al.", 2025, "Findings of ACL", "https://aclanthology.org/2025.findings-acl.861/", "https://github.com/llm-lab-org/Multimodal-RAG-Survey", "Có tài nguyên", "Text, image, audio and video studies", "Taxonomy về retrieval, fusion, generation, robustness và agent-based Multimodal RAG", "Survey taxonomy", "Là survey; các kết luận cần được kiểm chứng theo dataset và miền cụ thể", 5, "P0", "Không", "Không"),
    ("P48", "Agent Evaluation", "AgentBench: Evaluating LLMs as Agents", "Liu et al.", 2024, "ICLR", "https://openreview.net/forum?id=zAdUB0aCTQ", "https://github.com/THUDM/AgentBench", "Có", "8 interactive environments", "Benchmark agent reasoning, tool use và interaction", "Task success by environment", "Không chuyên retrieval/citation hoặc giáo dục", 5, "P0", "Có", "Không"),
    ("P49", "Agent Runtime", "An LLM Compiler for Parallel Function Calling", "Kim et al.", 2024, "ICML", "https://arxiv.org/abs/2312.04511", "https://github.com/SqueezeAILab/LLMCompiler", "Có", "Tool-use and multi-step benchmarks", "DAG planning và parallel tool execution", "Latency, cost, accuracy", "Planner errors có thể lan truyền; cần dependency contract", 5, "P1", "Không", "Không"),
    ("P50", "Learning Analytics", "Knowledge Tracing: Modeling the Acquisition of Procedural Knowledge", "Corbett and Anderson", 1994, "User Modeling and User-Adapted Interaction", "https://link.springer.com/article/10.1007/BF01099821", "", "Không", "Cognitive Tutor interaction logs", "Bayesian Knowledge Tracing nền tảng", "Prediction accuracy/model fit", "Giả định đơn giản, khó biểu diễn quan hệ concept phức tạp", 5, "P0", "Không", "Không"),
    ("P51", "Learning Analytics", "Deep Knowledge Tracing", "Piech et al.", 2015, "NeurIPS", "https://papers.nips.cc/paper/2015/hash/bac9162b47c56fc8a4d2a519803d51b3-Abstract.html", "https://github.com/chrispiech/DeepKnowledgeTracing", "Có", "Khan Academy, ASSISTments", "RNN mô hình hóa chuỗi tương tác học tập", "AUC", "Khó giải thích và có vấn đề consistency", 5, "P0", "Không", "Không"),
    ("P52", "Learning Analytics", "Dynamic Key-Value Memory Networks for Knowledge Tracing", "Zhang et al.", 2017, "WWW", "https://arxiv.org/abs/1611.08108", "https://github.com/jennyzhang0215/DKVMN", "Có", "ASSISTments, Statics2011, synthetic data", "Key-value memory tách concept và mastery state", "AUC", "Cần question-concept mapping tốt", 4, "P1", "Không", "Không"),
    ("P53", "Learning Analytics", "A Self-Attentive Model for Knowledge Tracing", "Pandey and Karypis", 2019, "EDM", "https://arxiv.org/abs/1907.06837", "", "Chưa xác minh", "ASSISTments, Statics2011, synthetic datasets", "SAKT dùng self-attention cho interaction history", "AUC", "Không trực tiếp sinh study decision có giải thích", 4, "P1", "Không", "Không"),
    ("P54", "Learning Analytics", "Context-Aware Attentive Knowledge Tracing", "Ghosh et al.", 2020, "KDD", "https://arxiv.org/abs/2007.12324", "https://github.com/arghosh/AKT", "Có", "ASSISTments, EdNet and KT benchmarks", "AKT dùng monotonic attention và contextual representations", "AUC, accuracy", "Knowledge tracing score chưa phải next-best-action ground truth", 5, "P0", "Có", "Không"),
    ("P55", "Learning Analytics", "Towards an Appropriate Query, Key, and Value Computation for Knowledge Tracing", "Choi et al.", 2020, "LAK", "https://arxiv.org/abs/2002.07033", "", "Chưa xác minh", "EdNet", "Đề xuất SAINT, encoder-decoder Transformer cho exercise/response sequence", "AUC", "Cần sequence preprocessing và concept metadata", 5, "P1", "Không", "Không"),
    ("P56", "Learning Analytics", "SAINT+: Integrating Temporal Features for EdNet Correctness Prediction", "Shin et al.", 2021, "LAK", "https://arxiv.org/abs/2010.12042", "", "Chưa xác minh", "EdNet", "Bổ sung elapsed time và lag time vào SAINT", "AUC", "Tập trung correctness prediction, không evidence-grounded recommendation", 5, "P1", "Không", "Không"),
    ("P57", "Education Dataset", "EdNet: A Large-Scale Hierarchical Dataset in Education", "Choi et al.", 2019, "AIED Workshop/arXiv", "https://arxiv.org/abs/1912.03072", "https://github.com/riiid/ednet", "Có", "EdNet KT1-KT4", "131M+ interactions, 784K+ learners và nhiều loại hành vi", "Dataset statistics; downstream KT metrics", "Rất lớn; license phi thương mại; không có gold best action", 5, "P0", "Có", "Không"),
    ("P58", "Learning Analytics", "Deep-IRT: Make Deep Learning Based Knowledge Tracing Explainable Using Item Response Theory", "Yeung", 2019, "EDM", "https://arxiv.org/abs/1904.11738", "", "Chưa xác minh", "ASSISTments, Statics2011", "Kết hợp deep KT với ability/difficulty theo IRT", "AUC and interpretability analysis", "Giải thích giới hạn ở learner/item parameters", 4, "P1", "Không", "Không"),
    ("P59", "Learning Analytics", "Graph-based Knowledge Tracing: Modeling Student Proficiency Using Graph Neural Network", "Nakagawa et al.", 2019, "IEEE/WIC/ACM WI", "https://doi.org/10.1145/3350546.3352513", "", "Chưa xác minh", "ASSISTments and KT datasets", "GNN mô hình hóa quan hệ giữa knowledge concepts", "AUC", "Phụ thuộc graph chất lượng; không xử lý học liệu đa phương thức", 4, "P1", "Không", "Không"),
    ("P60", "Learning Analytics", "simpleKT: A Simple But Tough-to-Beat Baseline for Knowledge Tracing", "Liu et al.", 2023, "ICLR", "https://openreview.net/forum?id=9_hQCSBarh", "https://github.com/pykt-team/pykt-toolkit", "Có", "Multiple public KT datasets", "Baseline Transformer gọn nhưng mạnh cho KT", "AUC, accuracy", "Không sinh quyết định học tập hoặc evidence", 5, "P0", "Không", "Không"),
]


PUBLICATION_NAMES = {
    "ACL": "Annual Meeting of the Association for Computational Linguistics",
    "ACL-IJCNLP": "Joint Conference of ACL and IJCNLP",
    "EACL": "Conference of the European Chapter of the ACL",
    "EMNLP": "Conference on Empirical Methods in Natural Language Processing",
    "Findings of ACL": "Findings of the Association for Computational Linguistics: ACL",
    "Findings of EMNLP": "Findings of the Association for Computational Linguistics: EMNLP",
    "NAACL": "Conference of the North American Chapter of the ACL",
    "NeurIPS": "Conference on Neural Information Processing Systems",
    "NeurIPS Datasets and Benchmarks": "NeurIPS Datasets and Benchmarks Track",
    "ICML": "International Conference on Machine Learning",
    "ICLR": "International Conference on Learning Representations",
    "JMLR": "Journal of Machine Learning Research",
    "EACL Demo": "Conference of the European Chapter of the ACL: System Demonstrations",
    "KDD": "ACM SIGKDD Conference on Knowledge Discovery and Data Mining",
    "ACM Multimedia": "ACM International Conference on Multimedia",
    "WWW": "The Web Conference",
    "ICCV": "IEEE/CVF International Conference on Computer Vision",
    "ECCV": "European Conference on Computer Vision",
    "WACV": "IEEE/CVF Winter Conference on Applications of Computer Vision",
    "CVPR": "IEEE/CVF Conference on Computer Vision and Pattern Recognition",
    "COLM": "Conference on Language Modeling",
    "AAAI": "AAAI Conference on Artificial Intelligence",
    "LAK": "ACM Conference on Learning Analytics and Knowledge",
    "EDM": "International Conference on Educational Data Mining",
    "IEEE/WIC/ACM WI": "IEEE/WIC/ACM International Conference on Web Intelligence",
    "AIED Workshop/arXiv": "AIED Workshop / arXiv",
    "ViGIL Workshop": "ViGIL Workshop",
    "Preprint/Microsoft Research": "Microsoft Research preprint",
    "arXiv/OpenReview": "arXiv / OpenReview preprint",
    "User Modeling and User-Adapted Interaction": "User Modeling and User-Adapted Interaction",
}


def publication_name(venue: str) -> str:
    return PUBLICATION_NAMES.get(venue, venue)


def publisher_name(venue: str) -> str:
    if venue in {"ACL", "ACL-IJCNLP", "EACL", "EMNLP", "Findings of ACL", "Findings of EMNLP", "NAACL", "EACL Demo"}:
        return "Association for Computational Linguistics"
    if venue in {"NeurIPS", "NeurIPS Datasets and Benchmarks"}:
        return "Neural Information Processing Systems Foundation"
    if venue == "ICML":
        return "PMLR"
    if venue == "JMLR":
        return "JMLR.org"
    if venue in {"KDD", "ACM Multimedia", "WWW", "LAK"}:
        return "Association for Computing Machinery"
    if venue in {"ICCV", "WACV", "CVPR", "IEEE/WIC/ACM WI"}:
        return "IEEE/CVF"
    if venue in {"ECCV", "User Modeling and User-Adapted Interaction"}:
        return "Springer"
    if venue == "AAAI":
        return "AAAI Press"
    if venue == "EDM":
        return "International Educational Data Mining Society"
    if venue in {"ICLR", "COLM", "arXiv/OpenReview"}:
        return "OpenReview.net / arXiv"
    if venue == "AIED Workshop/arXiv":
        return "Springer / arXiv"
    if venue == "Preprint/Microsoft Research":
        return "Microsoft Research / arXiv"
    if venue == "ViGIL Workshop":
        return "ViGIL Workshop / arXiv"
    return venue


def complete_authors() -> dict[str, str]:
    if not AUTHORS_PATH.exists():
        raise FileNotFoundError(
            f"Missing {AUTHORS_PATH}. Run python scripts/fetch_paper_authors.py first."
        )
    payload = json.loads(AUTHORS_PATH.read_text(encoding="utf-8"))
    authors = {
        paper_id: "; ".join(item.get("authors") or [])
        for paper_id, item in payload.items()
    }
    missing = [paper[0] for paper in PAPERS if not authors.get(paper[0])]
    if missing:
        raise ValueError(f"Missing complete author lists: {', '.join(missing)}")
    return authors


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
    ("D1", "MultiModalQA", "Hỏi đáp đa phương thức", "Văn bản, bảng, ảnh", "29.918 câu hỏi", "Official train/dev/test", "Đáp án, supporting context và modality", "Exact Match, F1, Recall@k", "https://github.com/allenai/multimodalqa", "Kiểm tra điều khoản phát hành trong repository", "Benchmark chính cho truy xuất và trả lời đa phương thức"),
    ("D2", "RAGTruth", "Phát hiện ảo giác trong RAG", "Context văn bản và câu trả lời sinh", "17.790 câu trả lời; 14.289 hallucination spans", "Official train/test; tách development từ train bằng seed cố định", "Nhãn ảo giác mức câu và word span", "Precision, Recall, F1", "https://github.com/ParticleMedia/RAGTruth", "MIT cho code; xác minh điều khoản dữ liệu trước công bố", "Benchmark chính cho Critic và hallucination detection"),
    ("D3", "Cognitive Tutor example (pyBKT)", "Ước lượng trạng thái học từ lịch sử", "Tương tác người học, kỹ năng, đúng/sai, thứ tự", "16.857 tương tác; 587 người học; 12 kỹ năng", "Split nhóm người học bằng hash seed 20261023: 352 train / 117 dev / 118 test; không phải split official", "Correct First Attempt của bước tiếp theo; không có nhãn hành động học tối ưu", "AUC, Brier score, log loss, accuracy; bootstrap theo người học", "https://github.com/CAHLR/pyBKT-examples/tree/fc592907f41dfa0e71742ed1d24f1f6df08e1ad1/data", "Không phân phối lại CSV trước khi xác minh điều khoản nguồn DataShop/KDD Cup", "Bổ sung cho quyết định học tập; không chứng minh learning gain. 32 tình huống policy riêng là AI-authored dev, không phải gold chuyên gia"),
]


EXPERIMENTS = [
    ("E01", "B0", "Direct LLM", "Không retrieval", "Không", "D1", "RQ1", "Answer EM/F1, latency"),
    ("E02", "B1", "BM25 + LLM", "Sparse top-k", "Không", "D1", "RQ1", "Recall@k, Answer F1, latency"),
    ("E03", "B2", "Vector RAG", "Dense top-k", "Không", "D1", "RQ1", "Recall@k, Answer F1, latency"),
    ("E04", "B3", "Current Hybrid RAG", "BM25 + vector + graph + chỉ mục ảnh/bảng native", "Quality pipeline hiện tại", "D1", "RQ1", "Answer F1, Citation F1, latency/cost"),
    ("E05", "B4", "Corrective/Self-reflective RAG", "Retrieve + correction", "Self/corrective", "D1,D2", "RQ1,RQ2", "Hallucination F1, false refusal, latency"),
    ("E06", "B5", "MAIN-RAG reproduction", "Retrieve + agent filtering", "Pre-generation filtering", "D1", "RQ1,RQ2", "Answer/citation metrics, consistency, latency/cost"),
    ("E07", "P0", "Coordinator + Evidence", "Agent-selected retrieval", "Citation contract", "D1", "RQ1,RQ2", "Task completion, retrieval/citation metrics"),
    ("E08", "P1", "Evidence-Critic Multi-Agent", "Evidence Agent", "Critic + bounded re-plan", "D1,D2", "RQ1,RQ2", "Answer/citation/hallucination metrics, latency/cost"),
    ("E09", "Learner replay", "Global/skill prior, last response, empirical, Beta, logistic history", "Chỉ prefix trước câu trả lời; fit train, group split theo người học", "Không dùng đáp án hiện tại để tạo feature", "D3", "RQ3 - trạng thái học", "AUC, Brier, log loss; không đo learning gain"),
    ("E10", "Decision policy", "Weakest-only, due-first, Agent/tool, LLM cố định", "32 tình huống đặc tả development, không phải nhãn chuyên gia", "Chủ đề, evidence, thời gian, phê duyệt", "Spec-32", "RQ3 - ràng buộc quyết định", "Constraint compliance, lỗi provider, latency; không suy ra hiệu quả sư phạm"),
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
    ws.append(["Liên kết bắt buộc", "Giá trị nhóm điền", "Quyền chia sẻ", "Ghi chú"])
    links = [
        ("Link báo cáo", "", "Private; edit cho email TDTU của GV", "Theo template Khoa"),
        ("Link Overleaf", "", "Private; edit cho tài khoản Overleaf GV", "Manuscript tiếng Anh"),
        ("Link GitHub", "", "Private; edit cho GitHub GV", "README + reproducible experiments"),
        ("Link Google Sheets", "", "Private; edit cho email TDTU của GV", "Upload workbook này lên Drive"),
        ("Link report tuần", "", "Private; edit cho email TDTU của GV", "Cập nhật hàng tuần"),
    ]
    for item in links:
        ws.append(item)
    style_header(ws, 4, 1, 4)
    apply_body_style(ws, 5, 9, 1, 4)
    for row in range(5, 10):
        ws.cell(row, 2).fill = PatternFill("solid", fgColor=COLORS["yellow"])

    ws.append([])
    ws.append(["KPI theo yêu cầu giảng viên", "Kết quả hiện tại", "Mục tiêu", "Đạt?", "Cách tính", "Lưu ý"])
    kpi_rows = [
        ("Paper đọc rộng", "=COUNTA('01_60_Papers'!A2:A200)", 60, "=IF(B12>=C12,\"Đạt\",\"Thiếu\")", "Đếm metadata paper", "Tối thiểu 60"),
        ("Paper chọn đọc chi tiết", "=COUNTIF('01_60_Papers'!N2:N200,\"Có\")", 15, "=IF(B13=C13,\"Đạt\",\"Kiểm tra\")", "Cột Chọn 15", "Có phân tích tại sheet 02"),
        ("Mô hình đối sánh", "=COUNTIF('01_60_Papers'!O2:O200,\"Có\")", 5, "=IF(B14=C14,\"Đạt\",\"Kiểm tra\")", "Cột Chọn 5", "1 trước 2020, 3 trong 2020-2024, 1 trong 2024-2025"),
        ("Dataset thực nghiệm", "=COUNTA('04_Datasets'!A2:A100)", 2, "=IF(B15>=C15,\"Đạt\",\"Kiểm tra\")", "Đếm datasets, tối thiểu 2", "Hai bộ chính và một bộ lịch sử học bổ sung; không đồng nghĩa đã hoàn tất mọi benchmark"),
    ]
    for item in kpi_rows:
        ws.append(item)
    style_header(ws, 11, 1, 6)
    apply_body_style(ws, 12, 15, 1, 6)
    ws.conditional_formatting.add("D12:D15", FormulaRule(formula=["D12=\"Đạt\""], fill=PatternFill("solid", fgColor=COLORS["light_green"])))
    ws.conditional_formatting.add("D12:D15", FormulaRule(formula=["D12<>\"Đạt\""], fill=PatternFill("solid", fgColor=COLORS["yellow"])))
    style_sheet(ws, {"A": 30, "B": 38, "C": 40, "D": 44, "E": 24, "F": 42}, "A4")


def build_papers(wb: Workbook) -> None:
    ws = wb.create_sheet("01_60_Papers")
    author_lists = complete_authors()
    headers = [
        "ID", "Nhóm", "Tên bài báo", "Danh sách tác giả", "Năm", "Tên tạp chí/Hội nghị",
        "Nhà xuất bản", "Link paper", "Link source code", "Dataset", "Đóng góp chính",
        "Metrics", "Hạn chế liên quan đề tài", "Chọn 15 đọc chi tiết", "Chọn 5 đối sánh",
    ]
    ws.append(headers)
    for paper in PAPERS:
        (
            pid, category, title, _authors, year, venue, paper_url, code_url, _code_status,
            datasets, contribution, metrics, limitation, relevance, priority, detailed, comparison,
        ) = paper
        ws.append([
            pid, category, title, author_lists[pid], year, publication_name(venue), publisher_name(venue),
            paper_url, code_url, datasets, contribution, metrics, limitation, detailed, comparison,
        ])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(PAPERS) + 1, 1, len(headers))
    add_hyperlinks(ws, [8, 9], 2, len(PAPERS) + 1)
    add_table(ws, "PapersTable", f"A1:O{len(PAPERS) + 1}")
    add_list_validation(ws, "Có,Không", "N2:O200")
    ws.conditional_formatting.add("N2:O200", FormulaRule(formula=["N2=\"Có\""], fill=PatternFill("solid", fgColor=COLORS["light_blue"])))
    style_sheet(ws, {
        "A": 8, "B": 20, "C": 52, "D": 28, "E": 9, "F": 42, "G": 32, "H": 38,
        "I": 38, "J": 35, "K": 45, "L": 28, "M": 45, "N": 20, "O": 18,
    })


def build_details(wb: Workbook) -> None:
    ws = wb.create_sheet("02_15_Doc_chi_tiet")
    headers = [
        "ID", "Tên bài báo", "Research question", "Phương pháp/kiến trúc", "Input -> Output",
        "Dataset", "Baseline trong paper", "Metrics", "Kết quả chính đã sàng lọc",
        "Hạn chế", "Kế thừa vào TheDocAI", "Việc cần tái lập/kiểm tra", "Link paper",
        "Link code",
    ]
    ws.append(headers)
    paper_by_id = {paper[0]: paper for paper in PAPERS}
    for pid, detail in DETAILS.items():
        paper = paper_by_id[pid]
        ws.append([
            pid, paper[2], *detail, paper[6], paper[7],
        ])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(DETAILS) + 1, 1, len(headers))
    add_hyperlinks(ws, [13, 14], 2, len(DETAILS) + 1)
    add_table(ws, "DetailedPapersTable", f"A1:N{len(DETAILS) + 1}")
    style_sheet(ws, {
        "A": 8, "B": 48, "C": 42, "D": 50, "E": 38, "F": 34, "G": 35, "H": 26,
        "I": 48, "J": 42, "K": 46, "L": 48, "M": 38, "N": 38,
    })


def build_model_comparison(wb: Workbook) -> None:
    ws = wb.create_sheet("03_5_Mo_hinh_doi_sanh")
    headers = [
        "Mã", "Paper ID", "Mô hình/phương pháp", "Mốc năm", "Kiến trúc", "Có correction",
        "Có Critic", "Multi-Agent", "Source code", "Vai trò thực nghiệm", "Điểm mạnh",
        "Hạn chế", "Điều kiện triển khai công bằng",
    ]
    ws.append(headers)
    for model in MODEL_COMPARISON:
        ws.append([
            *model,
            "Cùng corpus/split/generator/token budget; ghi rõ adaptation nếu không dùng checkpoint gốc.",
        ])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(MODEL_COMPARISON) + 1, 1, len(headers))
    add_table(ws, "ModelComparisonTable", f"A1:M{len(MODEL_COMPARISON) + 1}")
    style_sheet(ws, {
        "A": 8, "B": 10, "C": 28, "D": 18, "E": 42, "F": 16, "G": 13,
        "H": 14, "I": 16, "J": 28, "K": 38, "L": 42, "M": 50,
    })


def build_datasets(wb: Workbook) -> None:
    ws = wb.create_sheet("04_Datasets")
    headers = [
        "ID", "Dataset", "Bài toán", "Modalities", "Quy mô", "Split dự kiến", "Nhãn/ground truth",
        "Metrics", "Link", "License/quyền sử dụng", "Vai trò trong thực nghiệm",
    ]
    ws.append(headers)
    for dataset in DATASETS:
        ws.append(dataset)
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(DATASETS) + 1, 1, len(headers))
    add_hyperlinks(ws, [9], 2, len(DATASETS) + 1)
    add_table(ws, "DatasetsTable", f"A1:K{len(DATASETS) + 1}")
    style_sheet(ws, {
        "A": 8, "B": 30, "C": 34, "D": 30, "E": 30, "F": 36, "G": 45,
        "H": 30, "I": 40, "J": 38, "K": 42,
    })


def build_experiments(wb: Workbook) -> None:
    ws = wb.create_sheet("05_Ma_tran_thuc_nghiem")
    headers = [
        "ID", "Cấu hình", "Tên", "Retrieval/context", "Verification", "Dataset", "RQ",
        "Metrics chính", "Generator model", "Embedding/reranker", "Seed", "Cấu hình cố định",
        "Kết quả đo", "Minh chứng và phạm vi",
    ]
    ws.append(headers)
    for experiment in EXPERIMENTS:
        model, seed = "", 20260927
        config = "Cùng split, prompt budget và top-k; đây là thiết kế, không chứng nhận đã chạy"
        result, evidence = "", ""
        if experiment[0] in {"E09", "E10"}:
            seed = 20261023
            config = "Protocol bổ sung 23/10; xem docs/research/LEARNING_DECISION_PROTOCOL.md"
            summary_path = ROOT / "server/evaluation/results/20261023_learning_decision_fixed_comparison/summary.json"
            evidence = "Chưa kèm kết quả cục bộ; chạy evaluation.learning_decision_benchmark để tái lập"
            if summary_path.is_file():
                measured = json.loads(summary_path.read_text(encoding="utf-8"))
                if experiment[0] == "E09":
                    metrics = measured["next_response_metrics"]["test"]
                    result = "; ".join(f"{name}: Brier={values['brier']:.4f}, AUC={values['auc']:.4f}"
                                       for name, values in metrics.items())
                    evidence = "Test 3.200 tương tác/118 người; replay sau pilot đã đọc. Không đo hành động tối ưu hoặc learning gain"
                else:
                    model = "gemini-3.1-flash-lite (fixed)"
                    metrics = measured["scenario_metrics"]
                    result = "; ".join(f"{name}: {round(values['all_constraints_rate'] * values['count'])}/{values['count']}"
                                       for name, values in metrics.items())
                    evidence = "32 ca AI-authored dev, 8 template; ranker v9, v10 kiểm riêng 32/32; không phải expert labels/learning gain"
                evidence += "; " + str(summary_path.relative_to(ROOT)).replace("\\", "/")
        ws.append([*experiment, model, "", seed, config, result, evidence])
    style_header(ws, 1, 1, len(headers))
    apply_body_style(ws, 2, len(EXPERIMENTS) + 1, 1, len(headers))
    add_table(ws, "ExperimentsTable", f"A1:N{len(EXPERIMENTS) + 1}")
    style_sheet(ws, {
        "A": 8, "B": 12, "C": 38, "D": 38, "E": 34, "F": 24, "G": 18, "H": 42,
        "I": 28, "J": 30, "K": 14, "L": 42,
        "M": 65, "N": 65,
    })


def build_workbook() -> Workbook:
    wb = Workbook()
    build_overview(wb)
    build_papers(wb)
    build_details(wb)
    build_model_comparison(wb)
    build_datasets(wb)
    build_experiments(wb)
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
    ]
    assert workbook.sheetnames == expected_sheets
    assert workbook["01_60_Papers"].max_row - 1 == 60
    assert workbook["02_15_Doc_chi_tiet"].max_row - 1 == 15
    assert workbook["03_5_Mo_hinh_doi_sanh"].max_row - 1 == 5
    assert workbook["04_Datasets"].max_row - 1 == 3
    paper_sheet = workbook["01_60_Papers"]
    headers = [cell.value for cell in paper_sheet[1]]
    assert "Trạng thái" not in headers
    assert "Owner" not in headers
    assert "Danh sách tác giả" in headers
    author_column = headers.index("Danh sách tác giả") + 1
    author_values = [
        str(paper_sheet.cell(row=row, column=author_column).value or "")
        for row in range(2, paper_sheet.max_row + 1)
    ]
    assert all(authors.strip() for authors in author_values)
    assert all("et al." not in authors.casefold() for authors in author_values)


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    workbook = build_workbook()
    workbook.save(OUTPUT)
    validate_workbook(OUTPUT)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
