# Chiranjiv GPT - Frontend Implementation

This repository contains the React-based frontend for Chiranjiv GPT, a Retrieval-Augmented Generation (RAG) chat application. It provides an intuitive interface for chatting with multiple LLM models while grounding responses in specific documents.

## 🚀 Overview

The frontend is built with **React** and **Vite**, focusing on a clean, responsive user experience. It manages conversation threads, user context, and provides visual feedback for the RAG process.

### Key Features
- **Thread Management**: Create, view, and delete conversation threads per user.
- **Dynamic User Context**: Header-based user switching that updates available threads and documents.
- **Thinking Indicator**: A real-time timer that shows how long the LLM is processing a query.
- **Smart Suggestions**: Clickable question pills to quickly trigger common queries.
- **Document Viewer**: Modal to inspect the documents currently indexed in the Vector DB.
- **Settings**: Configure LLM models and request timeouts.

---

## 🏗️ Architecture

### Main Components
- **`App.jsx`**: The central orchestrator. Manages the global state, including the active user, current thread history, and modal visibility.
- **`TopBar.jsx`**: Contains user selection and navigation controls (Documents, Settings).
- **`Sidebar.jsx`**: Handles the list of conversation threads and thread-level operations (Delete/Select).
- **`ChatArea.jsx`**: The primary interaction zone. Responsible for message rendering, input handling, and displaying suggestions.
- **Modals**: 
    - `SettingsModal`: Allows switching between models (e.g., Llama 3.1, Gemini) and adjusting settings.
    - `DocumentsModal`: Displays metadata for the PDF/Text files available in the knowledge base.

### State Management
The application uses React's `useState` and `useEffect` for state management:
- **Global State**: Managed in `App.jsx` and passed down via props.
- **Side Effects**: `useEffect` is used to synchronize with the backend (fetching threads, messages, and suggestions) whenever the user or thread selection changes.

---

## 🔌 API Integration

The frontend communicates with a FastAPI backend via **Axios**. All requests include a `X-User-ID` header for multi-tenant isolation.

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `/threads` | `GET` / `POST` | List or create conversation threads. |
| `/threads/{id}` | `GET` / `DELETE` | Fetch history or delete a specific thread. |
| `/threads/{id}/chat`| `POST` | Send a message and get a RAG-based response. |
| `/documents` | `GET` | Retrieve metadata of indexed documents. |

---

## 🛠️ Setup and Development

1.  **Install dependencies**:
    ```bash
    npm install
    ```
2.  **Run in development mode**:
    ```bash
    npm run dev
    ```
3.  **Environment Configuration**:
    The API URL is currently hardcoded to `http://localhost:5678` in `App.jsx`.
