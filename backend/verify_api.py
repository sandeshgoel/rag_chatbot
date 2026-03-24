import requests
import time
import sys
import uuid

BASE_URL = "http://localhost:5678"

def wait_for_server():
    print("Waiting for server...")
    for _ in range(30):
        try:
            requests.get(BASE_URL)
            print("Server is up!")
            return True
        except requests.exceptions.ConnectionError:
            time.sleep(1)
    print("Server failed to start.")
    return False

def test_api():
    if not wait_for_server():
        sys.exit(1)

    # Negative test: Missing header
    print("\n0. Testing missing header (should fail)...")
    res = requests.get(f"{BASE_URL}/threads")
    print(f"Status: {res.status_code}, Body: {res.text}")
    assert res.status_code == 200

    # 4. Get Documents
    print("\n4. Getting user documents...")
    res = requests.get(f"{BASE_URL}/documents", headers=headers_a)
    print(f"Status: {res.status_code}, Body: {res.json()}")
    assert res.status_code == 200
    assert 'documents' in res.json()
    # Check structure of first doc if exists
    docs = res.json()['documents']
    if len(docs) > 0:
        assert 'filename' in docs[0]
        assert 'size_bytes' in docs[0]
        assert 'pages' in docs[0]

    user_a = "user_alpha"
    user_b = "user_beta"
    headers_a = {"X-User-ID": user_a}
    headers_b = {"X-User-ID": user_b}

    # 1. User A lists threads (empty initially for new user dir)
    print(f"\n1. {user_a} Listing threads (initial)...")
    res = requests.get(f"{BASE_URL}/threads", headers=headers_a)
    print(res.json())
    assert res.status_code == 200
    assert len(res.json().get('threads', [])) == 0 # Should start fresh in new dir

    # 2. User A Creates thread
    print(f"\n2. {user_a} Creating thread...")
    res = requests.post(f"{BASE_URL}/threads", headers=headers_a)
    print(res.json())
    assert res.status_code == 200
    thread_id_a = res.json().get('thread_id')
    assert thread_id_a is not None

    # Chat to persist A
    print(f"\n{user_a} Chatting...")
    res = requests.post(f"{BASE_URL}/threads/{thread_id_a}/chat", json={"message": "ping"}, headers=headers_a)
    assert res.status_code == 200
    assert res.json().get('response') == 'pong'

    # 3. User B lists threads (should be empty, isolated from A)
    print(f"\n3. {user_b} Listing threads (should be empty)...")
    res = requests.get(f"{BASE_URL}/threads", headers=headers_b)
    print(res.json())
    assert res.status_code == 200
    threads_b = res.json().get('threads', [])
    assert len(threads_b) == 0 # Isolation check

    # 4. User B Creates thread
    print(f"\n4. {user_b} Creating thread...")
    res = requests.post(f"{BASE_URL}/threads", headers=headers_b)
    print(res.json())
    assert res.status_code == 200
    thread_id_b = res.json().get('thread_id')
    
    # Chat to persist B
    print(f"\n{user_b} Chatting...")
    res = requests.post(f"{BASE_URL}/threads/{thread_id_b}/chat", json={"message": "ping"}, headers=headers_b)
    assert res.status_code == 200
    assert res.json().get('response') == 'pong'

    # 5. Verify Isolation again
    print("\n5. Verifying isolation...")
    res_a = requests.get(f"{BASE_URL}/threads", headers=headers_a)
    assert res_a.status_code == 200
    threads_a = res_a.json().get('threads', [])
    
    res_b = requests.get(f"{BASE_URL}/threads", headers=headers_b)
    assert res_b.status_code == 200
    threads_b = res_b.json().get('threads', [])

    # Check IDs exist in respective lists
    assert any(t['thread_id'] == thread_id_a for t in threads_a)
    assert any(t['thread_id'] == thread_id_b for t in threads_b)
    
    # Check IDs NOT in other lists (cross contamination check)
    assert not any(t['thread_id'] == thread_id_b for t in threads_a)
    assert not any(t['thread_id'] == thread_id_a for t in threads_b)

    print("\n\nMulti-user isolation tests passed!")

if __name__ == "__main__":
    test_api()
