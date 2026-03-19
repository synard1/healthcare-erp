import httpx
import json

def test_ai_proxy():
    # Based on our discovery, the proxy uses OpenAI format
    url = "http://103.42.117.19:8317/v1/chat/completions"
    headers = {
        "Authorization": "Bearer ollama",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "openrouter/stepfun/step-3.5-flash:free",
        "messages": [
            {"role": "user", "content": "Hello! Say 'Proxy is working!' if you can hear me."}
        ],
        "temperature": 0.7
    }
    
    print(f"Testing AI Proxy (OpenAI format) at: {url}")
    print(f"Model: {data['model']}")
    print("-" * 30)
    
    try:
        response = httpx.post(url, headers=headers, json=data, timeout=60.0)
        
        if response.status_code == 200:
            result = response.json()
            message = result['choices'][0]['message']['content']
            print(f"Success! Response: {message}")
            print("\nFull JSON Result:")
            print(json.dumps(result, indent=2))
        else:
            print(f"Failed! Status Code: {response.status_code}")
            print(f"Error Body: {response.text}")
            
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    test_ai_proxy()
