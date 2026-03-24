import os
import psycopg
from dotenv import load_dotenv
from collections import defaultdict
from langgraph.checkpoint.postgres import PostgresSaver

def list_conversations():
    """
    Standalone utility to list all conversation threads in PostgreSQL,
    grouped by user_id, with message counts and first message preview.
    """
    load_dotenv()
    postgres_url = os.getenv("POSTGRES_URL")

    if not postgres_url:
        print("❌ Error: POSTGRES_URL not found in .env file.")
        return

    print(f"Connecting to database and fetching threads...")
    try:
        with psycopg.connect(postgres_url) as conn:
            checkpointer = PostgresSaver(conn)
            
            # Fetch all checkpoints across all threads
            # The list() method yields CheckpointTuple objects.
            # We'll collect the latest checkpoint for each unique thread_id.
            latest_checkpoints = {}
            for cp_tuple in checkpointer.list(config=None):
                tid = cp_tuple.config["configurable"]["thread_id"]
                # PostgresSaver.list yields in chronological order (or latest first depending on impl)
                # For LangGraph 0.2+, it's usually latest first. 
                # We'll keep the first one we encounter for each thread_id.
                if tid not in latest_checkpoints:
                    latest_checkpoints[tid] = cp_tuple

            if not latest_checkpoints:
                print("No conversations found in the database.")
                return

            # Group by user and extract details
            users = defaultdict(list)
            for tid, cp in latest_checkpoints.items():
                if ":" in tid:
                    user_id, uuid_part = tid.split(":", 1)
                else:
                    user_id, uuid_part = "unassigned/legacy", tid

                # Extract messages from the checkpoint
                messages = cp.checkpoint.get("channel_values", {}).get("messages", [])
                msg_count = len(messages)
                
                # Get first message content
                first_msg = "No messages"
                if messages:
                    # Message objects have a 'content' attribute or dict key
                    msg = messages[0]
                    first_msg = getattr(msg, 'content', str(msg))
                    # Truncate if too long
                    if len(first_msg) > 60:
                        first_msg = first_msg[:57] + "..."

                users[user_id].append({
                    "id": uuid_part,
                    "count": msg_count,
                    "preview": first_msg.replace("\n", " ")
                })

            # Print formatted output
            print("\n" + "="*80)
            print(f"{'USER ID':<12} | {'MESSAGES':<8} | {'FIRST MESSAGE PREVIEW'}")
            print("-" * 80)
            
            for user_id, threads in sorted(users.items()):
                print(f"{user_id:<12} |")
                for index, t in enumerate(threads):
                    short_id = t['id'][:8]
                    print(f"{index+1:2}. {short_id:<8} | {t['count']:<8} | {t['preview']}")
                print("-" * 80)

            print(f"Total Users: {len(users)}")
            print(f"Total Threads: {len(latest_checkpoints)}")
            print("="*80 + "\n")

    except Exception as e:
        print(f"❌ Database error: {e}")

if __name__ == "__main__":
    list_conversations()
