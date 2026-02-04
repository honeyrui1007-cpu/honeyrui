import sys
import json
import os

# Add site-packages to path if not already there (handled by python execution context usually, but just in case)
sys.path.append(os.path.join(os.getcwd(), ".venv", "Lib", "site-packages"))

from notebooklm_mcp.api_client import NotebookLMClient
from notebooklm_mcp.auth import load_cached_tokens

def main():
    print("Loading cached tokens...")
    tokens = load_cached_tokens()
    if not tokens:
        print("No cached tokens found. Please run notebooklm-mcp-auth first.")
        sys.exit(1)
        
    print("Initializing client...")
    client = NotebookLMClient(cookies=tokens.cookies)
    
    # 1. List notebooks
    print("Listing notebooks...")
    try:
        notebooks = client.list_notebooks()
    except Exception as e:
        print(f"Error listing notebooks: {e}")
        # Try to print more info if possible
        import traceback
        traceback.print_exc()
        sys.exit(1)
        
    # target_title = "어닝시뮬레이커"
    target_id = "e547b319-9469-4144-aa79-13f15c634945"
    target_notebook = None
    
    print(f"Searching for notebook ID: {target_id}")
    for nb in notebooks:
        if nb.id == target_id:
            target_notebook = nb
            break
            
    if not target_notebook:
        print(f"Notebook ID '{target_id}' not found.")
        print("Available notebooks:")
        for nb in notebooks:
            print(f"- {nb.title} ({nb.id})")
        sys.exit(1)
        
    print(f"Found notebook: {target_notebook.title} ({target_notebook.id})")
    
    # 2. Get notebook details (to get sources)
    sources = target_notebook.sources
    print(f"Found {len(sources)} sources.")
    
    all_data = []
    
    for source in sources:
        sid = source['id']
        title = source['title']
        print(f"Fetching source: {title} ({sid})...")
        try:
            # using get_source_fulltext
            full_text_data = client.get_source_fulltext(sid)
            all_data.append({
                "source_id": sid,
                "title": title,
                "content": full_text_data.get("content", ""),
                "type": full_text_data.get("source_type", "unknown")
            })
        except Exception as e:
            print(f"Error fetching source {sid}: {e}")
            
    # Save to file
    output_file = "awning_data.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)
        
    print(f"Saved data to {output_file}")

if __name__ == "__main__":
    main()
