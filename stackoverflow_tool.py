import requests
from crewai.tools import tool

@tool("Search Stack Overflow")
def search_stackoverflow(query: str) -> str:
    """
    Searches Stack Overflow for the highest-rated technical answers.
    Returns full question details and the text body of top answers.
    """
    search_url = "https://api.stackexchange.com/2.3/search/advanced"
    params = {
        "order": "desc",
        "sort": "relevance",
        "q": query,
        "site": "stackoverflow",
        "pagesize": 3
    }
    
    try:
        response = requests.get(search_url, params=params, timeout=10)
        response.raise_for_status()
        items = response.json().get("items", [])
        
        if not items:
            return f"No Stack Overflow threads found for: '{query}'."
            
        question_ids = [str(item["question_id"]) for item in items]
        ids_string = ";".join(question_ids)
        
        # !6W.4nGBM(McLa filter gives us access to body markdown contents
        answers_url = f"https://api.stackexchange.com/2.3/questions/{ids_string}/answers"
        answer_params = {
            "order": "desc",
            "sort": "votes",
            "site": "stackoverflow",
            "filter": "!6W.4nGBM(McLa" 
        }
        
        ans_response = requests.get(answers_url, params=answer_params, timeout=10)
        ans_response.raise_for_status()
        answers_data = ans_response.json().get("items", [])
        
        answers_map = {}
        for ans in answers_data:
            q_id = ans.get("question_id")
            if q_id not in answers_map:
                answers_map[q_id] = []
            answers_map[q_id].append(ans)

        output = []
        for item in items:
            q_id = item["question_id"]
            title = item["title"]
            link = item["link"]
            
            output.append(f"### Question: {title}\nURL: {link}")
            
            q_answers = answers_map.get(q_id, [])
            if q_answers:
                top_ans = q_answers[0]
                body = top_ans.get("body", "").replace("<p>", "").replace("</p>", "\n").replace("<code>", "```\n").replace("</code>", "\n```")
                output.append(f"**Top Answer (Score {top_ans.get('score')}):**\n{body[:1500]}\n")
            else:
                output.append("*No highly-rated answers available for this thread.*\n")
                
        return "\n---\n".join(output)
        
    except Exception as e:
        return f"Error retrieving data from Stack Overflow: {str(e)}"
