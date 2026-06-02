import os
from scraper import fetch_website_contents, fetch_website_links
from IPython.display import Markdown, display, update_display
import json
from openai import OpenAI

model = 'llama3.2'
openai = OpenAI(base_url='http://localhost:11434/v1', api_key='ollama')

link_syste_prompt = """
you are given a list of links from a website . your job is to 
decide which of the links are used for a company brochure 
such as links to an about page , carrer page , company pages and all .
you should respond in json as given in the example 

{
    "links": [
        {"type": "about page", "url": "https://full.url/goes/here/about"},
        {"type": "careers page", "url": "https://another.full.url/careers"}
    ]
}

"""

def get_links_user_prompt(url):
    user_prompt = f"""
here is a list of links on the webstie {url} - 
please decide which of the links are used for a company brochure 
respond with the full https url with the json formate 
avoid terms and conditions ,privacy , email links 

"""
    links = fetch_website_links(url)

    user_prompt += "\n".join(links)
    return user_prompt



def relevent_links(url):
    print(f"Selecting relevant links for {url} by calling {model}")

    response = openai.chat.completions.create(
        model = model,
        messages=[
            {"role":"system" , "content":link_syste_prompt},
            {"role":"user", "content":get_links_user_prompt(url)}
        ],
        response_format={"type":"json_object"}
    )
    result= response.choices[0].message.content
    
    links=  json.loads(result)
    print(f"Found {len(links['links'])} relevant links")
    return links


def fetch_page_and_all_relevant_links(url):
    contents = fetch_website_contents(url)
    relevant_links = relevent_links(url)
    result = f"## Landing Page:\n\n{contents}\n## Relevant Links:\n"
    for link in relevant_links['links']:
        
        link_url = link.get("url", "")
        if not link_url:
            print(f"WARNING: Skipping link with empty URL! Type was: {link.get('type', 'unknown')}")
            continue
        result += f"\n\n### Link: {link['type']}\n"
        try:
            result += fetch_website_contents(link_url)
        except Exception as e:
            result += f"*Failed to fetch: {e}*\n"
    return result

brochure_system_prompt = """
You are an assistant that analyzes the contents of several relevant pages from a company website
and creates a short, humorous, entertaining, witty brochure about the company for prospective customers, investors and recruits.
Respond in markdown without code blocks.
Include details of company culture, customers and careers/jobs if you have the information.
"""


def get_brochure_user_prompt(company_name, url):
    user_prompt = f"""
You are looking at a company called: {company_name}
Here are the contents of its landing page and other relevant pages;
use this information to build a short brochure of the company in markdown without code blocks.\n\n
"""
    user_prompt += fetch_page_and_all_relevant_links(url)
    user_prompt = user_prompt[:5_000] # Truncate if more than 5,000 characters
    return user_prompt


# def stream_brochure(company_name, url):
#     stream = openai.chat.completions.create(
#         model=model,
#         messages=[
#             {"role": "system", "content": brochure_system_prompt},
#             {"role": "user", "content": get_brochure_user_prompt(company_name, url)}
#           ],
#         stream=True
#     )    
#     response = ""
#     display_handle = display(Markdown(""), display_id=True)
#     for chunk in stream:
#         response += chunk.choices[0].delta.content or ''
#         update_display(Markdown(response), display_id=display_handle.display_id)

# REPLACE the stream_brochure function with this:

def stream_brochure(company_name, url):
    stream = openai.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": brochure_system_prompt},
            {"role": "user", "content": get_brochure_user_prompt(company_name, url)}
        ],
        stream=True
    )    
    
    response = ""
    for chunk in stream:
        content = chunk.choices[0].delta.content or ''
        if content:
            response += content
            print(content, end='', flush=True)  # ← Prints character by character!
    
    print("\n\n✅ Brochure complete!")
    return response


print(stream_brochure("HuggingFace", "https://huggingface.co"))
