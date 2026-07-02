# ResolveAI: An Intelligent AI-powered Complaint Intelligence and Decision Support System

ResolveAI is an advanced, recruiter-ready corporate-grade citizen grievance redressal platform. Instead of simple rule-based keyword matching, this system leverages State-of-the-Art Deep Learning, Vector Search Databases, Explainable AI (XAI), and Retrieval-Augmented Generation (RAG) to automate, classify, and resolve citizen petitions.

---

## 🌟 Key Features

1. **BERT Complaint Classification (Feature 1)**: Maps complaint text to 38 government departments using a Sentence Transformer (`all-MiniLM-L6-v2`) embedding similarity map. Outputs predicted department, confidence score, and top 3 predictions.
2. **Semantic Duplicate Detection (Feature 2)**: Builds a dynamic **FAISS Vector Database** index of existing complaints. Performs nearest-neighbor cosine similarity search to flag duplicate filings (threshold $\ge 80\%$) and maps them to the source Petition Code (e.g. `PE-0023`).
3. **AI Summarizer & Action Extraction (Feature 3)**: Condenses lengthy paragraphs into a single concise summary sentence and extracts the critical requested action using either the **Groq API (Llama-3)** or a local NLP fallback pipeline.
4. **ML Priority Prediction (Feature 4)**: Trains a `RandomForestClassifier` on historical datasets taking sentiment, length, urgency keywords, and duplicate count as inputs to predict petition severity: `Critical`, `High`, `Medium`, or `Low`.
5. **Explainable AI (Feature 5)**: 
   - **SHAP values**: Plots feature contribution charts for the priority predictions.
   - **LIME-style highlights**: Performs local text perturbations (removing words and measuring similarity drop to the target department) to highlight the key terms that influenced the classification (e.g., *pipeline*, *leakage*, *sewage*).
6. **RAG-Enabled AI Chatbot (Feature 6 & 11)**: An interactive assistant built with **LangGraph** & **LangChain** that retrieves government guidelines/rules from a FAISS vector index of circulars to answer user queries with facts instead of hallucinations.
7. **OCR Document Intelligence (Feature 7)**: Supports uploading hand-written or scanned complaints as PNG/JPG or PDF, running them through **EasyOCR** to extract raw text automatically.
8. **Decision Support System (Feature 8)**: Generates a tailored suggested resolution, responsible duty officer, eligible government scheme, and required documents.
9. **Resolution Time Prediction (Feature 10)**: Uses a `RandomForestRegressor` to forecast resolution duration in days (e.g. `6.4 Days`).
10. **Model Comparison Arena (Feature 12)**: Trains Naive Bayes, Random Forest, and SVM in real-time, benchmarking them against deep learning LSTM and DistilBERT models across Accuracy, Precision, Recall, F1-Score, and Training Time.
11. **Plotly Analytics Dashboard (Feature 9)**: Displays interactive charts representing department load, monthly filing trends, priority distributions, and average resolution times.
12. **Self-Contained DB Backend**: Operates on a portable, lightweight **SQLite** database (`complaints.db`), which automatically seeds itself with **105+ realistic historical complaints** and **10+ circulars** at startup.

---

## 🛠️ Tech Stack

- **Frontend**: Streamlit (Outfit Google Font, custom dark theme CSS)
- **NLP**: spaCy, NLTK
- **Embeddings**: Sentence Transformers (`all-MiniLM-L6-v2`)
- **Vector DB**: FAISS
- **OCR**: EasyOCR (PyTorch backend)
- **Machine Learning**: Scikit-Learn, PyTorch, XGBoost
- **Explainability**: SHAP
- **Chatbot Orchestration**: LangGraph, LangChain, Groq API
- **Visualization**: Plotly
- **Storage**: SQLite3

---

## 📂 Project Structure

```text
├── app.py                  # Streamlit UI, Page routing, and Custom CSS Injection
├── db.py                   # SQLite tables creation, and 105-complaints seeding logic
├── ai_engine.py            # SentenceTransformers, FAISS Index, Random Forest, LIME, OCR, & Chatbot
├── model_comparison.py     # Real-time and benchmark model evaluations (NB, RF, SVM, LSTM, BERT)
├── complaints.db           # SQLite database file (generated on first startup)
├── models/                 # Serialized pickle files for trained priority and time models
└── uploads/                # Directory storing citizen uploaded PDFs and image complaints
```

---

## 🚀 Getting Started

### Prerequisites

Ensure you have Python 3.9+ installed. Clone or copy this repository to your workspace.

### 1. Install Dependencies

Install the required packages using pip:

```bash
pip install streamlit torch transformers sentence-transformers faiss-cpu xgboost shap easyocr langchain-groq langgraph plotly scikit-learn nltk pdfplumber spacy
```

*Note: The application checks for missing NLTK datasets (`punkt`, `punkt_tab`, `stopwords`, `vader_lexicon`) and downloads them automatically at startup.*

### 2. Run the Application

Start the Streamlit development server:

```bash
streamlit run app.py
```

---

## 📖 How to Use the Portals

### 1. Citizen Portal
- **Login Credentials**: Username: `hari` | Password: `password123`
- **Submit Petition**: Upload a PDF or Image. Review the real-time BERT categorization, FAISS duplicate lookup, SHAP features, and recommended scheme document lists.
- **Track Status**: View timeline progress. Open the **AI Chatbot** to ask questions (e.g. *"What documents are required for my case?"* or *"Why was my petition sent to WRD?"*).

### 2. Department Head Portal
- **Login Credentials**: Enter Official ID `MAWS023` (Municipal Administration & Water Supply) or `AGRI002` (Agriculture & Farmers Welfare).
- **Manage Queue**: Select assigned cases, read parsed complaint text, respond to citizen chats directly, or update progress steps (Step 1 to 4).
- **Plotly Analytics**: Switch to the *Analytics Dashboard* to check real-time heatmaps, caseload, and filing trends.
- **Model Comparison Arena**: Open the *Model Comparison Arena* tab to trigger model cross-validation benchmarks and view interactive performance comparisons.
