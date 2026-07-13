# 🏭 Industrial Telemetry & RAG System "PRISMA"

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-Web%20Framework-lightgrey.svg)
![MS SQL Server](https://img.shields.io/badge/MS%20SQL%20Server-Database-red.svg)
![Databricks](https://img.shields.io/badge/Databricks-On--Premise-orange.svg)

## 📌 Overview
This project implements a highly specialized **Retrieval-Augmented Generation (RAG)** architecture tailored for industrial telemetry and operational data. It serves as an intelligent search and analytics platform, allowing for the rapid retrieval of complex technical documentation, operational metrics, and historical logs within an industrial manufacturing context.

The system was designed to optimize resource allocation and facilitate data-driven decision-making, successfully driving significant reductions in operational consumption through automated tracking and intelligent querying.

## 🏗️ Architecture & Technical Approach

The core infrastructure relies on integrating robust on-premise databases with advanced Natural Language Processing (NLP) capabilities. 

*   **Vector Search & Embeddings:** Documents and telemetry data are embedded using **Sentence Transformers**. 
*   **Distance Metric Optimization:** Instead of standard Euclidean distance, the retrieval engine utilizes **Cosine Similarity** to maximize semantic matching precision across high-dimensional vectors representing technical jargon and operational logs. 
*   **Data Pipeline:** The pipeline orchestrates massive datasets by querying an on-premise **MS SQL Server** and making on-premise calls to **Databricks** for distributed processing.

### Cosine Similarity Implementation
The semantic search relies on the following optimization to rank the most relevant industrial data context:
$$ \text{similarity} = \cos(\theta) = \frac{\mathbf{A} \cdot \mathbf{B}}{\|\mathbf{A}\| \|\mathbf{B}\|} $$

## 🛠️ Technology Stack

*   **Backend & API:** Flask, Python
*   **Data Engineering:** MS SQL Server, Databricks (On-premise integration)
*   **Machine Learning & NLP:** Sentence Transformers, Scikit-learn
*   **Data Manipulation & Math:** Pandas, NumPy
*   **Frontend / Visualization:** HTML, CSS, Matplotlib

## 🚀 Key Features & Impact

*   **Secure On-Premise Execution:** Ensures total data privacy by querying internal servers directly without exposing proprietary telemetry to external endpoints.
*   **High-Fidelity Retrieval:** Optimized vector similarity search capable of parsing complex industrial syntax.
*   **Resource Optimization Tracking:** Capable of synthesizing data that drives large-scale resource optimization (e.g., raw material or utility consumption tracking algorithms).
*   **Interactive Web Interface:** A lightweight, highly responsive Flask-based frontend with integrated Matplotlib visualizations for real-time data insights.

## ⚙️ Local Setup & Installation

> **Note:** Due to confidentiality and security policies, proprietary data, active endpoint URLs, and internal API keys have been removed from this repository. To run this project locally, you must provide your own environment variables and sample data.

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/YourUsername/industrial-rag-system.git](https://github.com/clemcast/prisma)
   cd PRISMA