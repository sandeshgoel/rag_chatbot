from langchain_chroma import Chroma
from chromadb.config import Settings
from langchain_core.prompts import PromptTemplate
from langchain_nomic.embeddings import NomicEmbeddings
from langchain_ollama import ChatOllama
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool
from langchain_core.output_parsers import StrOutputParser
from typing_extensions import TypedDict
from typing import Annotated
from langgraph.graph.message import add_messages
from langgraph.graph import END, StateGraph, START

import psycopg
import logging
import os
from pypdf import PdfReader

from langsmith import traceable
from dotenv import load_dotenv
load_dotenv()

from uvicorn.logging import DefaultFormatter
import sys

# setup logging
handler = logging.StreamHandler(sys.stdout)
handler.setFormatter(DefaultFormatter("%(levelprefix)s [%(asctime)s] %(message)s", datefmt="%H:%M:%S"))
logger = logging.getLogger("rag_chat")
logger.addHandler(handler)
logger.setLevel(logging.INFO)
log = logger

MAX_RESULT_DOCS = 3
CHECKPOINT_DIR = "/checkpoint"  
CHECKPOINT_SQLITE = CHECKPOINT_DIR+"/db.sqlite"

def rag_init(db_dir):
    log.info(f'Database directory: {db_dir} ...')
    if os.path.isdir(db_dir+"/chroma_db") == False:
        log.error(f"Chroma database directory {db_dir+'/chroma_db'} does not exist.")
        return None
    
    # check if postgres database exists or not
    postgres_url = os.getenv('POSTGRES_URL', 'undefined')
    if postgres_url == 'undefined':
        log.error('Postgres database URL not found.')
        return None
    # check if postgres datatbase is reachable or not
    try:
        conn = psycopg.connect(postgres_url)
        conn.close()
    except Exception as e:
        log.error(f'Postgres database is not reachable at {postgres_url}: {e}')
        return None
    log.info(f'Postgres database is reachable at {postgres_url}')

    # load vectorDB
    vectorstore = Chroma(
        embedding_function=NomicEmbeddings(model="nomic-embed-text-v1.5", inference_mode="local"),
        persist_directory=db_dir+"/chroma_db",
        collection_name="rag-chroma",
        client_settings=Settings(anonymized_telemetry=False),
    )

    num_docs = len(vectorstore.get('documents'))
    log.info(f'Number of docs in vector db: {num_docs}')
    if num_docs == 0:
        log.error('No documents in vector db!!!')
        return None

    # setup the LLM
    llm_source = os.getenv('LLM_SOURCE', 'undefined')
    log.info(f'******  LLM Source: {llm_source}  ******')

    # LLM
    if llm_source == 'local':
        llm_model = "llama3.1"# "mistral"
        llm = ChatOllama(model=llm_model, temperature=0)
        # check if ollama is running with this model
        try:
            llm.invoke("Hello")
        except Exception as e:
            log.error(f'Ollama is not running with this model {llm_model}: {e}')
            return None
    elif llm_source == 'groq':
        llm_model = "llama-3.1-70b-versatile"
        llm = ChatGroq(model=llm_model, temperature=0)
    elif llm_source == 'openai':
        # check if openai API keys are the correct length etc
        openai_api_key = os.getenv('OPENAI_API_KEY', 'undefined')
        if openai_api_key == 'undefined':
            log.error('OpenAI API key not found.')
            return None
        # OpenAI API keys: legacy format is 51 chars, project-based format (sk-proj-) is ~164 chars
        if len(openai_api_key) < 40:
            log.error('OpenAI API key is too short to be valid.')
            return None
        llm_model = "gpt-4o"
        llm = ChatOpenAI(model=llm_model, temperature=0)
    elif llm_source == 'gemini':
        # check if gemini API keys are the correct length etc
        google_api_key = os.getenv('GOOGLE_API_KEY', 'undefined')
        if google_api_key == 'undefined':
            log.error('Google API key not found.')
            return None
        if len(google_api_key) != 39:
            log.error('Google API key is not the correct length.')
            return None
        llm_model = "gemini-2.5-flash"
        llm = ChatGoogleGenerativeAI(model=llm_model, temperature=0)
    else:
        log.error(f'Unknown LLM source {llm_source}')
        return None

    # Prompt
    prompt = PromptTemplate(
            input_variables=['context', 'question', 'messages', 'summary'], 
            template=(
            "You are an assistant for answering questions about insights from genome "
            "sequencing and other medical reports for the user. Use the following "
            "pieces of retrieved context, the conversation summary, "
            "and the message history to answer the question. "
            "If you don't know the answer, just say that you don't know. "
            "Keep the answer as concise as possible. "
            "You may indulge in small chit chat, but don't make up facts.\n\n"
            "Question: {question} \n\n"
            "Context: {context} \n\n"
            "Summary: {summary}\n\n"
            "History: {messages} \n\n"
            "Answer: "
            )
        )
    #log.info(prompt.template)

    # Chain
    rag_chain = prompt | llm | StrOutputParser()

    ### Graph state

    class GraphState(TypedDict):
        question: str
        generation: str
        documents: list[str]
        messages: Annotated[list, add_messages]
        summary: str
        last_summarization_at: int

    ### Nodes
    @traceable(name="rewrite_short_query", run_type="tool", tags=[db_dir])
    def rewrite_short_query(state):
        """
        If the user input is less than 4 words, rewrite the prompt using any 
        suggestions that LLM made in the previous message, and combining that with user input.
        """
        question = state["question"]
        messages = state.get("messages", [])
        
        # Check if question is short
        if len(question.split()) < 4:
            # Look for the previous AI message
            prev_ai_msg = None
            if len(messages) >= 2:
                # The current user message is messages[-1]
                # We skip it and look for the last AI message
                for msg in reversed(messages[:-1]):
                    if isinstance(msg, AIMessage):
                        prev_ai_msg = msg.content
                        break
            
            if prev_ai_msg:
                print(f"--- REWRITING SHORT QUERY: '{question}' ---")
                rewrite_prompt = (
                    f"The user provided a very short follow-up: '{question}'.\n\n"
                    f"The previous AI response was: '{prev_ai_msg}'.\n\n"
                    f"Rewrite the user's short follow-up into a complete, specific, and descriptive search query "
                    f"that captures their likely intent by combining their input with relevant context or "
                    f"suggestions from the previous AI message.\n"
                    f"Output only the rewritten query and nothing else."
                )
                try:
                    rewritten_question = llm.invoke([HumanMessage(content=rewrite_prompt)]).content
                    log.info(f"Original: '{question}' -> Rewritten: '{rewritten_question}'")
                    return {"question": rewritten_question}
                except Exception as e:
                    log.error(f"Failed to rewrite query: {e}")
        
        return {"question": question}

    @traceable(name="retrieve", run_type="tool", tags=[db_dir])
    def retrieve(state):
        """
        Retrieve documents

        Args:
            state (dict): The current graph state

        Returns:
            state (dict): New key added to state, documents, that contains retrieved documents
        """
        print("---RETRIEVE---")
        question = state["question"]

        # Retrieval
        # documents = retriever.invoke(question)
        
        # Get documents with scores (distance)
        # Chroma returns distance (lower is better) by default
        docs_and_scores = vectorstore.similarity_search_with_score(question, k=MAX_RESULT_DOCS)
        log.info(f'Retrieved {len(docs_and_scores)} documents.')

        documents = []
        for doc, score in docs_and_scores:
            log.info(doc.metadata.keys())
            doc.metadata['score'] = score
            
            # Enrich metadata
            if 'source' in doc.metadata:
                doc.metadata['filename'] = os.path.basename(doc.metadata['source'])
            
            if 'page' not in doc.metadata:
                doc.metadata['page'] = 0
                
            documents.append(doc)
            log.info(f'Score {score}, File: {doc.metadata.get("filename")}, Page: {doc.metadata.get("page")}, Document: {doc.page_content[:50] if len(doc.page_content) > 50 else doc.page_content}')
            
        return {"documents": documents, "question": question}

    @traceable(name="generate", run_type="tool", tags=[db_dir])
    def generate(state):
        """
        Generate answer

        Args:
            state (dict): The current graph state

        Returns:
            state (dict): New key added to state, generation, that contains LLM generation
        """
        print("\n---GENERATE---")
        question = state["question"]
        documents = state["documents"]
        doc_contents = [doc.page_content for doc in documents]
        # RAG generation
        summary = state.get("summary", "")
        # Only pass the messages since the last summarization to the LLM (+2 for overlap)
        last_idx = state.get('last_summarization_at', 0) - 2
        if last_idx < 0:
            last_idx = 0
        recent_messages = state['messages'][last_idx:]
        
        log.info(f'Msgs: Total: {len(state['messages'])}, Last summarization at: {last_idx}, Recent passed to LLM: {len(recent_messages)}')

        generation = rag_chain.invoke({"context": doc_contents, 
                                       "question": question, 
                                       "messages": recent_messages,
                                       "summary": summary})
        return {
            "documents": documents, 
            "question": question, 
            "generation": generation, 
            'messages': [AIMessage(content=generation)],
            "summary": summary
        }

    @traceable(name="summarize_conversation", run_type="tool", tags=[db_dir])
    def summarize_conversation(state):
        """
        Summarize the conversation
        """
        print("---SUMMARIZE---")
        summary = state.get("summary", "")
        recent_messages = state['messages'][-10:]

        # Summarize the entire message history into a new concise summary
        summary_prompt = (
            f"Summarize the following conversation summary and the full message history into a concise summary: "
            f"Existing Summary: {summary}\n\n"
            f"Messages: {recent_messages}"
        )
        
        # Use the LLM to generate a new summary
        new_summary = llm.invoke([HumanMessage(content=summary_prompt)]).content
        
        # DO NOT return messages here, so history is preserved in the checkpoint
        return {
            "summary": new_summary,
            "last_summarization_at": len(state['messages'])
        }

    def should_summarize(state):
        """
        Conditional edge to determine if we should summarize
        """
        messages = state.get("messages", [])
        if len(messages) - state.get("last_summarization_at", 0) >= 10:
            return "summarize"
        return "end"

    ### Build Graph

    workflow = StateGraph(GraphState)

    # Define the nodes
    workflow.add_node("rewrite_short_query", rewrite_short_query)
    workflow.add_node("retrieve", retrieve)  # retrieve
    workflow.add_node("generate", generate)  # generatae
    workflow.add_node("summarize_conversation", summarize_conversation)

    # Build graph
    workflow.add_edge(START, "rewrite_short_query")
    workflow.add_edge("rewrite_short_query", "retrieve")
    workflow.add_edge("retrieve", "generate")
    
    workflow.add_conditional_edges(
        "generate",
        should_summarize,
        {
            "summarize": "summarize_conversation",
            "end": END,
        },
    )
    
    workflow.add_edge("summarize_conversation", END)

    # Memory checkpointer replacement with Postgres
    postgres_url = os.getenv("POSTGRES_URL")
    if not postgres_url:
        log.warning("POSTGRES_URL not found in environment. Falling back to MemorySaver (NON-PERSISTENT).")
        memory = MemorySaver()
    else:
        # We use a connection pool for better performance in a web environment
        # Note: In a real production app, you might want to manage this pool globally
        pool = ConnectionPool(conninfo=postgres_url, min_size=0, max_size=20)
        # PostgresSaver will manage tables automatically
        memory = PostgresSaver(pool)
        # Ensure tables exist (Safety check)
        try:
            # We don't use autocommit here because we are using a pool.
            # If setup() needs to create indexes, it might fail here,
            # but usually tables are already created by initialize_db.py
            memory.setup()
        except Exception as e:
            log.info(f"PostgresSaver setup check: {e} (Expected if tables already exist or transaction is active)")

    # Compile
    app = workflow.compile(checkpointer=memory)
    
    # Store pool on the app object for multi-tenancy helper functions (list_threads, delete_thread)
    if postgres_url:
        app.pool = pool
    else:
        app.pool = None

    # app.get_graph().draw_png(output_file_path='graph.png')
    return app

def list_threads(app, user_id):
    # LangGraph PostgresSaver stores checkpoints in a structured way.
    # We query the pool to find threads matching the user_id prefix.
    
    checkpointer = app.checkpointer
    thread_ids = []
    
    if isinstance(checkpointer, PostgresSaver) and hasattr(app, 'pool') and app.pool:
        try:
            with app.pool.connection() as conn:
                with conn.cursor() as cur:
                    # Query thread IDs matching the user's prefix
                    cur.execute(
                        "SELECT DISTINCT thread_id FROM checkpoints WHERE thread_id LIKE %s",
                        (f"{user_id}:%",)
                    )
                    thread_ids = [row[0] for row in cur.fetchall()]
        except Exception as e:
            log.error(f"Error listing threads from Postgres: {e}")
    else:
        log.info("Checkpointer is not PostgresSaver. Thread listing may not be supported or is empty.")

    log.info(f'Thread IDs: {thread_ids}')
    formatted_threads = []
    for tid in thread_ids:
        # Get first message for each thread
        history = get_thread_history(app, tid)
        first_msg = ""
        if history and len(history) > 0:
            first_msg = history[0].get('content', '')
        
        formatted_threads.append({
            'thread_id': tid,
            'first_message': first_msg
        })
            
    return formatted_threads

def get_documents(db_dir):
    docs = []
    if not os.path.exists(db_dir):
        return docs
    
    for filename in os.listdir(db_dir):
        filepath = os.path.join(db_dir, filename)
        if not os.path.isfile(filepath):
            continue
            
        if filename.endswith('.pdf') or filename.endswith('.txt'):
            size_bytes = os.path.getsize(filepath)
            pages = 1
            if filename.endswith('.pdf') and PdfReader:
                try:
                    reader = PdfReader(filepath)
                    pages = len(reader.pages)
                except Exception as e:
                    log.error(f"Error reading PDF {filename}: {e}")
                    pages = 0
            
            docs.append({
                "filename": filename,
                "size_bytes": size_bytes,
                "pages": pages
            })
    return docs

def delete_thread(app, thread_id):
    checkpointer = app.checkpointer
    if not isinstance(checkpointer, PostgresSaver):
        log.warning("Delete thread called but checkpointer is not Postgres.")
        return False

    try:
        if not hasattr(app, 'pool') or not app.pool:
            log.error("Delete thread failed: No pool attached to app.")
            return False
            
        with app.pool.connection() as conn:
            with conn.cursor() as cur:
                # Delete from all LangGraph checkpoint tables
                cur.execute("DELETE FROM checkpoint_writes WHERE thread_id = %s", (thread_id,))
                cur.execute("DELETE FROM checkpoint_blobs WHERE thread_id = %s", (thread_id,))
                cur.execute("DELETE FROM checkpoints WHERE thread_id = %s", (thread_id,))
                conn.commit()
        return True
    except Exception as e:
        log.error(f"Error deleting thread {thread_id} from Postgres: {e}")
        return False

def get_thread_history(app, thread_id):
    config = {"configurable": {"thread_id": thread_id}}
    state = app.get_state(config)
    if not state.values:
        return []
    
    # Extract messages in a cleaner format
    messages = state.values.get("messages", [])
    history = []
    for msg in messages:
        # Check type of message to label it
        msg_type = msg.type if hasattr(msg, 'type') else 'unknown'
        content = msg.content if hasattr(msg, 'content') else str(msg)
        history.append({"type": msg_type, "content": content})

    return history

def rag_predict(app, thread_id, ques):
    config = {"configurable": {"thread_id": thread_id}}
    log.info(f'Question:\n\n{ques}\n')
    result = app.invoke({'question': ques, 'messages': [HumanMessage(content=ques)]}, config=config)

    log.info(f'Answer:\n\n{result.get("generation", result)}\n')
    return result.get('generation', 'ERROR')

# add sources to response 
# selectable chat model
# add preprocessed summary to db
# start with greeting message