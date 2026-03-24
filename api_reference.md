# Chiranjiv Chat Server API Reference

This API allows external developers to integrate with the Chiranjiv Chat Server. It supports multi-user sessions, threaded conversations, and Retrieval-Augmented Generation (RAG) chat.

## Base URL
`http://localhost:5678` (Local)
*(Replace with your deployed server URL, e.g., on Render or AWS)*

## Authentication
All API requests **MUST** include the `X-User-ID` header. This ID isolates the user's conversation threads and vector database checkpoints.

- **Header**: `X-User-ID`
- **Value**: A unique string identifying the user (e.g., `user_123`, `sandesh`).
- **Behavior**: If missing, the API returns `500 User context initialization failed`.

## Endpoints

### 1. List Threads
Retrieve all conversation threads for the authenticated user.

- **URL**: `/threads`
- **Method**: `GET`
- **Response**:
  ```json
  {
    "threads": [
      {
        "thread_id": "uuid-string",
        "first_message": "User's first message content..."
      }
    ]
  }
  ```

### 2. Create Thread
Start a new conversation thread.

- **URL**: `/threads`
- **Method**: `POST`
- **Response**:
  ```json
  {
    "thread_id": "new-uuid-string"
  }
  ```

### 3. Get Thread History
Retrieve the message history for a specific thread.

- **URL**: `/threads/<thread_id>`
- **Method**: `GET`
- **Response**:
  ```json
  {
    "thread_id": "uuid-string",
    "messages": [
      {"type": "human", "content": "Hello"},
      {"type": "ai", "content": "Hi there!"}
    ]
  }
  ```

### 4. Chat (Send Message)
Send a message to a specific thread and get a response.

- **URL**: `/threads/<thread_id>/chat`
- **Method**: `POST`
- **Body**:
  ```json
  {
    "message": "Your question here"
  }
  ```
- **Response**:
  ```json
  {
    "response": "AI generated answer..."
  }
  ```

### 5. Delete Thread
Delete a conversation thread and its history.

- **URL**: `/threads/<thread_id>`
- **Method**: `DELETE`
- **Response**:
  ```json
  {
    "status": "success",
    "message": "Thread <id> deleted"
  }
  ```

### 6. Get Document Stats
Retrieve statistics for documents used in the user's RAG database.

- **URL**: `/documents`
- **Method**: `GET`
- **Response**:
  ```json
  {
    "documents": [
      {
        "filename": "report.pdf",
        "size_bytes": 102456,
        "pages": 12
      }
    ]
  }
  ```

### 7. Server Status
Check if the server is running.

- **URL**: `/`
- **Method**: `GET`
- **Response**: `"You have reached the Chiranjiv chat server."`

## Example Usage (curl)

```bash
# Chat as 'developer_mike'
curl -X POST http://localhost:5678/threads/<thread_id>/chat \
  -H "Content-Type: application/json" \
  -H "X-User-ID: developer_mike" \
  -d '{"message": "Explain RAG APIs"}'

# Get documents for 'developer_mike'
curl -X GET http://localhost:5678/documents \
  -H "X-User-ID: developer_mike"
```
