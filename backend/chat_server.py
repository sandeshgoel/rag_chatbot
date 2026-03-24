from fastapi import FastAPI, Request, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from rag_chat import rag_init, rag_predict, list_threads, delete_thread, get_thread_history, get_documents
import os
import uuid
import logging
import uvicorn
import sentry_sdk
from dotenv import load_dotenv

load_dotenv()

from uvicorn.logging import DefaultFormatter
import sys

# setup logging
log = logging.getLogger("uvicorn")
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(DefaultFormatter("%(levelprefix)s [%(asctime)s] %(message)s", datefmt="%H:%M:%S"))
logger = logging.getLogger("lifeos")
logger.addHandler(handler)
logger.setLevel(logging.INFO)
log = logger

# setup sentry
sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    send_default_pii=True,
)
# check if sentry is reachable
if not sentry_sdk.get_client().dsn:
    log.error("Sentry is not reachable (no DSN).")
else:
    log.info("Sentry is reachable.")

app = FastAPI(title="LifeOS Engine API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store app instances for each user
user_apps = {}
base_db_dir = 'data/'

class ChatMessage(BaseModel):
    message: str

def get_rag_app(x_user_id: Optional[str] = Header(None)):
    if not x_user_id:
        raise HTTPException(status_code=400, detail="X-User-ID header is required")
    
    # Sanitize user_id to prevent directory traversal
    user_id = "".join([c for c in x_user_id if c.isalnum() or c in ('-', '_')])
    if not user_id:
        raise HTTPException(status_code=400, detail="Invalid X-User-ID")
        
    user_db_dir = os.path.join(base_db_dir, user_id)
    
    if user_id not in user_apps:
        log.info(f"Initializing RAG app for user: {user_id} in {user_db_dir}")
        user_apps[user_id] = rag_init(user_db_dir)
        if user_apps[user_id] is None:
            log.error(f"Failed to initialize RAG app for user: {user_id}")
            raise HTTPException(status_code=500, detail="User context initialization failed")
        
    return user_apps[user_id], user_db_dir, user_id

@app.get("/")
async def home():
    return {"message": "You have reached the LifeOS Engine chat server."}

@app.get("/threads")
async def list_threads_route(context: tuple = Depends(get_rag_app)):
    rag_app, _, user_id = context
    threads = list_threads(rag_app, user_id)
    return {"threads": threads}

@app.post("/threads")
async def create_thread_route(context: tuple = Depends(get_rag_app)):
    _, _, user_id = context
    # Create a prefixed thread_id for multi-tenancy in shared Postgres
    return {"thread_id": f"{user_id}:{uuid.uuid4()}"}

@app.get("/threads/{thread_id}")
async def get_thread_route(thread_id: str, context: tuple = Depends(get_rag_app)):
    rag_app, _, user_id = context
    if not thread_id.startswith(f"{user_id}:"):
        raise HTTPException(status_code=403, detail="Unauthorized access to thread")
    
    history = get_thread_history(rag_app, thread_id)
    return {"thread_id": thread_id, "messages": history}

@app.delete("/threads/{thread_id}")
async def delete_thread_route(thread_id: str, context: tuple = Depends(get_rag_app)):
    rag_app, _, user_id = context
    if not thread_id.startswith(f"{user_id}:"):
        raise HTTPException(status_code=403, detail="Unauthorized access to thread")
        
    success = delete_thread(rag_app, thread_id)
    if success:
        return {"status": "success", "message": f"Thread {thread_id} deleted"}
    else:
        raise HTTPException(status_code=500, detail=f"Failed to delete thread {thread_id}")

@app.post("/threads/{thread_id}/chat")
async def thread_chat_route(thread_id: str, chat_msg: ChatMessage, context: tuple = Depends(get_rag_app)):
    rag_app, _, user_id = context
    if not thread_id.startswith(f"{user_id}:"):
        raise HTTPException(status_code=403, detail="Unauthorized access to thread")
    
    message = chat_msg.message
    log.info(f'Message received for thread {thread_id} from {user_id}: {message}')

    if message.lower().strip() == 'ping':
        response = 'pong'
    else:
        try:
            # Note: rag_predict is synchronous in your implementation
            response = rag_predict(rag_app, thread_id, message)
        except Exception as e:
            log.error(f'Exception: {str(e)}')
            raise HTTPException(status_code=400, detail=f"Exception: {str(e)}")
    
    return {"response": response}

@app.get("/documents")
async def get_documents_route(context: tuple = Depends(get_rag_app)):
    _, user_db_dir, _ = context
    if not os.path.exists(user_db_dir):
         raise HTTPException(status_code=404, detail="User documents not found")
         
    docs = get_documents(user_db_dir)
    return {"documents": docs}

if __name__ == '__main__':
    uvicorn.run(app, host="0.0.0.0", port=5678)