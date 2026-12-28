# Reading: retrieval over policy documents

Links opened and checked on 22 December 2026. You are not expected to read everything.

## Start here
| Read | Why |
|---|---|
| [Contextual Retrieval](https://www.anthropic.com/news/contextual-retrieval) (Anthropic, 2024) | A chunk loses which paper and clause it came from. This adds that context back |
| [Docling technical report](https://arxiv.org/abs/2408.09869) (Auer et al., 2024) | Turning PDFs with layouts and tables into structured text |
| [LegalBench-RAG](https://arxiv.org/abs/2408.10343) (Pipitone and Alami, 2024) | Judging whether retrieval found the exact passage |
| [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) (Anthropic, 2024) | The agent loop and designing its tools |
| [ALCE: generating text with citations](https://arxiv.org/abs/2305.14627) (Gao et al., 2023) | Checking that a citation supports the answer |
| [Ragas](https://arxiv.org/abs/2309.15217) (Es et al., 2023) | Telling retrieval failures from answer failures |
| [PageIndex](https://github.com/VectifyAI/PageIndex) (VectifyAI) | Tree search without embeddings. Its benchmark figures are the vendor's own |

## Deeper
- [Late Chunking](https://arxiv.org/abs/2409.04701) (Günther et al., 2024): another way to keep context in chunk embeddings.
- [Blended RAG](https://arxiv.org/abs/2404.07220) (Sawarkar et al., 2024): combining keyword and vector search.
- [TableFormer](https://arxiv.org/abs/2203.01017) (Nassar et al., 2022): why tables are hard to read from PDFs.
- [RAPTOR](https://arxiv.org/abs/2401.18059) (Sarthi et al., 2024): retrieval over a tree of summaries.
- [Knowledge conflicts for LLMs](https://arxiv.org/abs/2403.08319) (Xu et al., 2024): what happens when sources disagree.
- [Agentic RAG survey](https://arxiv.org/abs/2501.09136) (Singh et al., 2025): designs for agents that retrieve.
- [FinanceBench](https://arxiv.org/abs/2311.11944) (Islam et al., 2023): how badly retrieval can fail on long financial documents.

## An open problem for you
We found nothing on this list that solves **versions, amendments and "as of" dates**. That part is yours to design and to test.
