from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_community.vectorstores import Chroma
from langchain_nomic.embeddings import NomicEmbeddings
import sys
import os

CHUNK_SIZE = 512
CHUNK_OVERLAP = 100

db_dir = ""
# first argument is the directory to store the database
if len(sys.argv) > 1:
    db_dir = sys.argv[1]
else:
    sys.exit("Please provide the database directory as the first argument.")
    

# iterate through all files in the directory and load them
docs_list = []
for file in os.listdir(db_dir):
    if file.endswith(".pdf"):
        loader = PyPDFLoader(db_dir + "/" + file)
        docs_list_pdf = loader.load()
        print(f'PDF docs_list length for file {file}: {len(docs_list_pdf)}')
        docs_list += docs_list_pdf
    elif file.endswith(".txt"):
        loader = TextLoader(db_dir + "/" + file)
        docs_list_txt = loader.load()
        print(f'TXT docs_list length for file {file}: {len(docs_list_txt)}')
        docs_list += docs_list_txt
    else:
        print(f'Skipping unsupported file type: {file}')
    
print(f'TOTAL docs_list length: {len(docs_list)}')

text_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
    chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
)
doc_splits = text_splitter.split_documents(docs_list)
print(f'doc_splits length: {len(doc_splits)}')

# Add to vectorDB
vectorstore = Chroma.from_documents(
    documents=doc_splits,
    collection_name="rag-chroma",
    embedding=NomicEmbeddings(model="nomic-embed-text-v1.5", inference_mode="local"),
    persist_directory=db_dir+"/chroma_db"
)
#vectorstore.persist()

retriever = vectorstore.as_retriever()

print('retriever generated')

question = "what is the main topic of the documents?"
docs = retriever.invoke(question)
doc_txt = docs[1].page_content

print(f'\n{question}\n')
print(doc_txt)
