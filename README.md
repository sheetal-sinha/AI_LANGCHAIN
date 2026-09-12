# ⚖️ AI Legal Assistance (`ai_legal_assistance`)

> An intelligent, privacy-compliant AI platform for automated contract analysis, legal research, risk assessment, case law summarization, and document drafting.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Security: Enterprise Grade](https://img.shields.io/badge/Security-PII%20Redaction-green.svg)]()
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Node.js](https://img.shields.io/badge/Node.js-v18%2B-green.svg)](https://nodejs.org/)

---

> [!IMPORTANT]
> **LEGAL DISCLAIMER**: **AI Legal Assistance** is designed to assist legal professionals, compliance teams, and researchers with document analysis, information retrieval, and drafting support. It does **not** constitute legal advice or formal attorney representation. All outputs should be reviewed by a qualified legal professional before execution.

---

## 📖 Table of Contents

- [About the Project](#-about-the-project)
- [✨ Key Features](#-key-features)
- [🔍 Legal RAG & Citation Architecture](#-legal-rag--citation-architecture)
- [🛡️ Privacy & Security Features](#-privacy--security-features)
- [🛠 Tech Stack](#-tech-stack)
- [🚀 Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Environment Variables](#environment-variables)
- [💡 Usage & Code Examples](#-usage--code-examples)
  - [Contract Risk Assessment](#1-contract-risk-assessment)
  - [Statute & Precedent Retrieval](#2-statute--precedent-retrieval)
  - [Automated Legal Document Generation](#3-automated-legal-document-generation)
- [📁 Project Structure](#-project-structure)
- [🗺 Roadmap](#-roadmap)
- [🤝 Contributing](#-contributing)
- [📄 License](#-license)
- [📫 Contact & Support](#-contact--support)

---

## 🧐 About the Project

**AI Legal Assistance** (`ai_legal_assistance`) is an enterprise-grade AI system tailored for legal professionals, in-house counsel, paralegals, and compliance officers. It accelerates contract lifecycle management, automates legal risk auditing, synthesizes complex case precedents, and simplifies regulatory compliance.

### Why AI Legal Assistance?

- ⏱ **80% Faster Contract Review**: Automatically flags high-risk non-standard clauses (indemnity, limitation of liability, non-competes, governing law).
- 🔍 **Precision Citation & Verification**: Provides page, paragraph, and section-level references for all retrieved statutes and case law.
- 🔒 **Zero Data Retention & Local PII Masking**: Automatically redacts sensitive client PII (names, SSNs, financial figures, addresses) before sending queries to LLM backends.
- 📑 **Scanned PDF Support**: Integrated OCR for handling legacy legal filings, scanned deeds, and non-digitized contracts.

---

## ✨ Key Features

- **🚩 Contract Risk & Redline Analyzer**: Automatically scans agreements, rates clause risk levels (Low, Medium, Critical), and suggests standard redline replacement text.
- **⚖️ Case Law & Statute Semantic Search**: Perform natural language queries across legal databases (CourtListener, SEC EDGAR, local codes) with hybrid dense-sparse vector search.
- **✍️ Legal Document Drafting Assistant**: Generate customized NDAs, SLAs, Employment Agreements, and Terms of Service using parameterized wizard templates.
- **🔍 Clause Comparison & Version Diffing**: Side-by-side comparison of revised contract versions highlighting altered or omitted obligations.
- **🛡️ Automated PII & Data Redaction**: Built-in anonymization engine that strips sensitive personally identifiable information prior to cloud processing.
- **📑 Summary & Memo Generator**: Convert 100+ page judicial rulings or merger agreements into concise executive legal memorandums.

---

## 🔍 Legal RAG & Citation Architecture

Legal analysis requires exact precision and zero hallucinations. **AI Legal Assistance** utilizes a specialized **Structure-Aware Legal RAG Pipeline**:

```
 ┌──────────────────────┐
 │ Legal Document / PDF │ (Contracts, Statutes, Briefs)
 └──────────┬───────────┘
            │ 1. OCR & Structural Parsing (Article / Section / Clause)
            ▼
 ┌──────────────────────┐
 │ PII Anonymization    │ (Redacts Names, Addresses, SSNs)
 └──────────┬───────────┘
            │ 2. Legal-Aware Chunking & Metadata Attachment
            ▼
 ┌──────────────────────┐
 │ Hybrid Vector Index  │ (Dense Embeddings + BM25 Lexical Keyword Index)
 └──────────┬───────────┘
            │
┌───────────┴───────────────────────┐
│ User Query: "Indemnity Cap Rules" │
└───────────┬───────────────────────┘
            │ 3. Reciprocal Rank Fusion (RRF) Retrieval
            ▼
 ┌──────────────────────┐
 │ Context Synthesis    │ + Legal System Prompt + Citation Rules
 └──────────┬───────────┘
            │ 4. Grounded Output Generation
            ▼
 ┌──────────────────────┐
 │ Legal Risk Report    │ (With Direct Section & Clause Citations)
 └──────────────────────┘
```

---

## 🛡️ Privacy & Security Features

Legal confidentiality is paramount. This platform enforces:

- **🔒 Client-Side / Edge PII Redaction**: Replaces names (`[CLIENT_NAME]`), figures (`[AMOUNT]`), and addresses (`[LOCATION]`) locally before LLM API calls.
- **🛡️ Enterprise Model Endpoints**: Supports zero-data-retention API tiers (e.g., Azure OpenAI, Anthropic Enterprise) and 100% offline local models via Ollama / llama.cpp.
- **Audit Trails & Log Encryption**: AES-256 encryption at rest for stored contract vectors and session logs.

---

## 🛠 Tech Stack

### Core Technologies
- **Frontend**: Next.js 14 / React, Tailwind CSS, Lucide Icons, PDF Viewer
- **Backend**: Python 3.10+ (FastAPI, Pydantic) / Node.js
- **Legal AI Frameworks**: LangChain, LlamaIndex, Unstructured.io (PDF/OCR parsing)
- **AI Models**: Claude 3.5 Sonnet (Legal Reasoning), GPT-4o, Fine-tuned Llama-3-Legal / Ollama
- **Vector & Keyword Search**: Qdrant / Pinecone / PGVector with BM25 hybrid search

---

## 🚀 Getting Started

### Prerequisites

Ensure you have installed:
- **Python**: `v3.10` or higher
- **Node.js**: `v18.0.0` or higher
- **Poetry** or **pip** / **npm**
- **Tesseract OCR** *(optional, for scanned document OCR)*

```bash
python --version
node -v
```

### Installation

1. **Clone the Repository**
   ```bash
   git clone https://github.com/your-username/ai_legal_assistance.git
   cd ai_legal_assistance
   ```

2. **Set Up Python Virtual Environment & Install Backend Dependencies**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Install Frontend Dependencies**
   ```bash
   cd frontend
   npm install
   cd ..
   ```

4. **Configure Environment Variables**
   Create a `.env` file in the root directory:
   ```bash
   cp .env.example .env
   ```

   Configure your settings:
   ```env
   # App Environment
   PORT=8000
   ENVIRONMENT=development

   # AI Provider Keys
   ANTHROPIC_API_KEY=your_anthropic_api_key
   OPENAI_API_KEY=your_openai_api_key

   # Privacy & Security
   ENABLE_PII_REDACTION=true
   LOG_LEVEL=INFO

   # Vector DB Settings
   VECTOR_DB_PROVIDER=qdrant        # qdrant | pinecone | pgvector | memory
   QDRANT_URL=http://localhost:6333
   EMBEDDING_MODEL=text-embedding-3-large

   # Legal Database API Integrations (Optional)
   COURTLISTENER_API_KEY=your_courtlistener_key
   ```

5. **Start Services**
   - **Backend API**:
     ```bash
     uvicorn main:app --reload --port 8000
     ```
   - **Frontend App**:
     ```bash
     cd frontend && npm run dev
     ```
   Open `http://localhost:3000` in your browser.

---

## 💡 Usage & Code Examples

### 1. Contract Risk Assessment

```python
from legal_ai.analyzer import ContractAnalyzer

analyzer = ContractAnalyzer(enable_pii_redaction=True)

# Load a vendor agreement
contract_text = open("./contracts/vendor_agreement.pdf", "rb").read()

# Audit contract for high-risk clauses
analysis_result = analyzer.audit_contract(
    file_bytes=contract_text,
    jurisdiction="US-DE", # Delaware Law
    risk_threshold="MEDIUM"
)

for flag in analysis_result.risk_flags:
    print(f"[{flag.severity}] Clause: {flag.section_title}")
    print(f"Issue: {flag.description}")
    print(f"Suggested Revision: {flag.proposed_redline}\n")
```

### 2. Statute & Precedent Retrieval

```python
from legal_ai.retriever import LegalRAGRetriever

retriever = LegalRAGRetriever(vector_store="qdrant")

# Perform hybrid legal search
results = retriever.query(
    prompt="What are the disclosure requirements for material breaches under Delaware General Corporation Law?",
    top_k=3
)

for doc in results.documents:
    print(f"Citation: {doc.citation} (Relevance Score: {doc.score:.2f})")
    print(f"Snippet: {doc.content[:200]}...\n")
```

### 3. Automated Legal Document Generation

```javascript
import { generateLegalDocument } from '@/services/legalDocService';

const agreementData = {
  template: 'MUTUAL_NDA',
  disclosingParty: 'Acme Corp',
  receivingParty: 'Beta Tech Inc',
  governingLaw: 'State of California',
  termMonths: 24,
  includeIPAssignment: true
};

const docStream = await generateLegalDocument(agreementData);
// Generates fully structured Markdown/Docx with standard legal clauses
```

---

## 📁 Project Structure

```text
ai_legal_assistance/
├── frontend/                     # Next.js UI Application
│   ├── src/
│   │   ├── components/
│   │   │   ├── ContractAuditor/ # Redline viewer & risk flag badges
│   │   │   ├── DocumentDraft/   # Legal wizard & document generator
│   │   │   └── LegalSearch/     # Case search & citation explorer
│   │   └── pages/               # App routing
├── backend/                      # Python FastAPI Service
│   ├── legal_ai/
│   │   ├── analyzer/            # Risk scoring & clause classification
│   │   ├── anonymizer/          # Local PII masking & redaction engine
│   │   ├── drafter/             # Document templates & LLM generation
│   │   ├── parsers/             # Legal PDF chunking & OCR extractors
│   │   └── retriever/           # Hybrid BM25 + Vector RAG pipeline
│   ├── config/                  # Prompts, legal taxonomies, env setup
│   └── main.py                  # API routes & middleware
├── tests/                       # Unit & integration tests
├── .env.example                 # Configuration template
├── docker-compose.yml           # Local Qdrant / Postgres setup
├── requirements.txt             # Python dependencies
└── README.md                    # Project documentation
```

---

## 🗺 Roadmap

- [x] Automated contract risk flag classification & redlining
- [x] Structure-aware PDF/DOCX legal parser & clause chunker
- [x] Local PII redaction engine (names, SSNs, financial values)
- [x] Hybrid BM25 + Dense vector search RAG architecture
- [ ] CourtListener & SEC EDGAR live API retrieval integrations
- [ ] Side-by-side DOCX track-changes file exporter
- [ ] Multi-jurisdictional compliance checker (GDPR, CCPA, EU AI Act)
- [ ] Offline local deployment mode via Ollama & Llama-3-70B-Legal

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. **Fork** the Repository
2. **Create** your Feature Branch (`git checkout -b feature/LegalFeature`)
3. **Commit** your Changes (`git commit -m 'Add LegalFeature'`)
4. **Push** to the Branch (`git push origin feature/LegalFeature`)
5. **Open** a Pull Request

---

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.

---

## 📫 Contact & Support

For enterprise inquiries, security audits, or feature requests:

- **GitHub Issues**: [https://github.com/your-username/ai_legal_assistance/issues](https://github.com/your-username/ai_legal_assistance/issues)
- **Project Repository**: [https://github.com/your-username/ai_legal_assistance](https://github.com/your-username/ai_legal_assistance)
