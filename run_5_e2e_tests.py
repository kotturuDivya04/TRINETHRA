import http.client
import json
import time
import ssl

BASE_HOST = "ksp-50044179681.development.catalystappsail.in"

queries = [
    ("Theft cases", "What are the standard investigative procedures and legal sections for theft under Karnataka police guidelines?"),
    ("Chain snatching", "What immediate action plan and checkpost alerts should be activated for a daylight chain snatching incident?"),
    ("Cases under investigation", "What are the essential timeline milestones and case diary maintenance rules for pending investigations?"),
    ("NDPS cases", "What are the mandatory statutory compliance requirements under Section 50 of NDPS Act during search and seizure?"),
    ("Cybercrime and phishing", "What are the standard operating procedures for freezing fraudulent bank accounts in cyber financial phishing cases?")
]

ctx = ssl.create_default_context()

print("--- STARTING 5-TOPIC LIVE END-TO-END VALIDATION ---")
results = []

for idx, (topic, q) in enumerate(queries, 1):
    print(f"\n[{idx}/5] Topic: {topic}")
    print(f"Query: {q}")
    t0 = time.time()
    
    # 1. Submit async job
    conn = http.client.HTTPSConnection(BASE_HOST, context=ctx, timeout=30)
    payload = json.dumps({"query": q})
    headers = {"Content-Type": "application/json"}
    
    conn.request("POST", "/api/v1/chatbot/ask-async", body=payload, headers=headers)
    res = conn.getresponse()
    body = res.read().decode('utf-8')
    conn.close()
    
    if res.status != 200:
        print(f"FAILED to submit: HTTP {res.status} - {body}")
        results.append({"topic": topic, "status": "FAIL_SUBMIT", "time": time.time() - t0, "error": body})
        continue
        
    data = json.loads(body)
    job_id = data.get("data", {}).get("job_id") or data.get("job_id")
    print(f"Submitted successfully. Job ID: {job_id}")
    
    if not job_id:
        print(f"ERROR: Could not parse job_id from {data}")
        results.append({"topic": topic, "status": "NO_JOB_ID", "error": body})
        continue
    
    # 2. Poll job status
    poll_count = 0
    completed = False
    while time.time() - t0 < 80:
        time.sleep(2.0)
        poll_count += 1
        conn = http.client.HTTPSConnection(BASE_HOST, context=ctx, timeout=30)
        conn.request("GET", f"/api/v1/chatbot/job/{job_id}")
        poll_res = conn.getresponse()
        poll_body = poll_res.read().decode('utf-8')
        conn.close()
        
        if poll_res.status != 200:
            print(f"Poll {poll_count} status HTTP {poll_res.status}")
            continue
            
        res_json = json.loads(poll_body)
        job_data = res_json.get("data", {})
        job_status = job_data.get("status")
        
        if job_status == "COMPLETED":
            elapsed = time.time() - t0
            answer = job_data.get("answer", "")
            sources = job_data.get("sources", [])
            print(f"COMPLETED in {elapsed:.2f}s! (Polls: {poll_count})")
            print(f"Answer snippet: {answer[:180]}...")
            print(f"Sources ({len(sources)}): {sources}")
            results.append({
                "topic": topic,
                "status": "PASS",
                "elapsed": round(elapsed, 2),
                "polls": poll_count,
                "answer_len": len(answer),
                "answer_snippet": answer[:150],
                "sources": sources
            })
            completed = True
            break
        elif job_status == "FAILED":
            elapsed = time.time() - t0
            err_msg = job_data.get("error", "Unknown error")
            print(f"Job FAILED in {elapsed:.2f}s: {err_msg}")
            results.append({"topic": topic, "status": "FAIL_JOB", "elapsed": round(elapsed, 2), "error": err_msg})
            completed = True
            break
        else:
            print(f"  [Poll {poll_count} - {time.time()-t0:.1f}s] Status: {job_status}...")
            
    if not completed:
        print(f"TIMED OUT waiting for job {job_id}")
        results.append({"topic": topic, "status": "TIMEOUT", "elapsed": round(time.time() - t0, 2)})

print("\n--- FINAL SUMMARY OF 5-TOPIC LIVE VALIDATION ---")
print(json.dumps(results, indent=2))
with open("test_5_results.json", "w") as f:
    json.dump(results, f, indent=2)
