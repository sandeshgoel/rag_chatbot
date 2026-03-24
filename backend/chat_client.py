import requests
import json
import sys

BASE_URL = "http://127.0.0.1:5678/"

def chat_with_bot(thread_id, message):
    url = BASE_URL + "threads/" + thread_id + "/chat"
    data = {"message": message}

    try:
        response = requests.post(url, headers=HEADERS, data=json.dumps(data), timeout=30)
    except Exception as e:
        return f'Exception: {e}'
    
    if response.status_code == 200:
        return response.json()["response"]
    else:
        return f"Error: {response.status_code}, {response.text}"

# Example usage
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python chat_client.py <username>")
        sys.exit(1)
    username = sys.argv[1]
    print(f"Logged in as: {username}")
    
    HEADERS = {"Content-Type": "application/json", "X-User-ID": username}

    try:
        res = requests.get(f"{BASE_URL}/threads", headers=HEADERS)
    except requests.exceptions.ConnectionError:
        print("Could not connect to server.")
        sys.exit(1)
    if res.status_code != 200:
        print(f"Error fetching threads: {res.text}")
        sys.exit(1)
        
    initial_threads = res.json().get('threads', [])

    if len(initial_threads) > 0:
        print("\nList of current conversations:\n")
        for i in range(len(initial_threads)):
            print(f"\t[{i+1}]: {initial_threads[i]['first_message']}")
        choice = input('\nEnter conversation number to resume (0 for new, x to delete, q to quit): ')
    else:
        print("\nNo conversations found.\n")
        choice = '0'
    
    if choice == 'q':
        sys.exit(0)
    elif choice == 'x':
        choice = input('\nEnter conversation number to delete: ')
        if int(choice) > len(initial_threads):
            print(f"\nInvalid choice: {choice}\n")
            sys.exit(1)
        thread_id = initial_threads[int(choice)-1]['thread_id']
        res = requests.delete(f"{BASE_URL}/threads/{thread_id}", headers=HEADERS)
        if res.status_code != 200:
            print(f"Error deleting thread: {res.text}")
        else:
            print("Thread deleted.")
        sys.exit(1)
    elif choice == '0':
        thread_id = None
    else:
        if int(choice) > len(initial_threads):
            print(f"\nInvalid choice: {choice}\n")
            sys.exit(1)
        thread_id = initial_threads[int(choice)-1]['thread_id']

    if thread_id:
        print(f"\nResuming conversation: {thread_id}\n")
        res = requests.get(f"{BASE_URL}/threads/{thread_id}", headers=HEADERS)
        if res.status_code != 200:
            print(f"Error fetching thread history: {res.text}")
            sys.exit(1)
            
        for m in res.json()['messages']:
            print(f"{m['type']}: {m['content']}")
    else:
        res = requests.post(f"{BASE_URL}/threads", headers=HEADERS)
        if res.status_code != 200:
            print(f"Error creating thread: {res.text}")
            sys.exit(1)

        thread_id = res.json().get('thread_id')
        print(f"\nNew conversation: {thread_id}\n")

    while True:
        user_input = input("You: ")

        if user_input.lower() in ["quit", "exit", "bye"]:
            print("Goodbye!")
            break
        
        bot_response = chat_with_bot(thread_id, user_input)
        print(f"Bot: {bot_response}")
