

# PRD: LifeOS AI Co‑Pilot (Chiranjiv‑GPT)

A specialised large language model (LLM) trained on genomics and health literature, integrated into the portal. Users can ask questions like “Which diet is optimal given my FTO and MC4R variants and my recent HbA1c?” The AI links genomic data with user‑provided health metrics to produce personalised recommendations.

transferred

# Implementation

The chatbot has following features

1. RAG-based chat
2. REST API access
3. Support for local LLMs using ollama
4. Multi-user support
5. Threaded conversations
6. Summarization of long conversations to limit context window
7. Enhancement of short queries with previous conversation history
8. Detailed tracing using langchain smith

This repo contains code to create a RAG-LLM based chatbot.

# backend/

## Step 1: Prepare the data

    python create.db.py <document_directory>
        This creates the retrieval database using all the documents in the given directory

## Step 2: Setup LLM
    
    A. In order to use local LLM, download and install ollama from ollama.com
    
    ollama pull llama3.1
        This installs the llama3.1 model locally
        Then, set llm_mode to 'local' in rag_chat.py

    B. In order to use remote LLM, set the llm_mode to 'groq' in rag_chat.py

    Also, copy file dotenv to .env

## Step 3: Running chat server

    python chat_server.py <document_directory>
        This creates a rest API endpoint for chat using flask

## Optional: Testing the chat server
    python chat_client.py
        This is a sample chat client which connects to chat_server

# frontend/

## Step 4: Launch the chatbot

    npm run dev
        This starts the frontend server and lists the url to access the chatbot

