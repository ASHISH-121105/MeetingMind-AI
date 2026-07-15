import os
from groq import Groq

# --- COMMENTED OUT LOCAL OFFLINE MODEL ---
# import ollama
# MODEL_NAME = "llama3.1:8b-instruct-q4_K_M"

PROMPT_TEMPLATE = """
<system_instructions>
You are an expert meeting transcription analyst. Your job is to extract data from raw meeting logs and map them to a structured template using strict logical inference. Do not include an introduction, a conclusion, or conversational explanations. Output ONLY the completed template.
</system_instructions>

<extraction_rules>
1. ACTION ITEMS TABLE: 
   - Identify the core deliverables assigned to specific individuals.
   - To determine deadlines, logically infer them from the timeline discussion. For example: If an initial rollout date is set for July 15, all tasks required for that rollout inherit a July 15 deadline. If a task must be completed *before* that rollout, map it to the conditional prerequisite date mentioned (e.g., July 8).
   - Never write "Not mentioned" for a deadline if a target milestone date can be logically assigned to it.
2. DECISIONS LIST: Complete the pre-written bullet points below. Use only concise technical nouns, design choices, or system actions. Do not use personal pronouns, names, or conversational text.
3. PENDING ISSUES: Do not leave this section blank. Extract active blockers, dependencies, outstanding credentials, or data pipeline issues discussed by the team.
</extraction_rules>

<output_format>
## MINUTES OF MEETING

Meeting Title: [5-10 word project title summarizing the core objectives]

Date: [Extract specific date if explicitly stated, otherwise write "Not mentioned"]

Attendees:
* [Name 1]
* [Name 2]

Summary:
[A precise 2-3 sentence overview summarizing why the meeting was called and the primary topics covered.]

Completed Work:
* [Bullet point list of completed milestones, configurations, or shipped features mentioned.]

Key Points:
* [General project status updates, metrics, or core talking points discussed.]

Decisions:
* Implementation of 
* Automation of 
* Adoption of 

Action Items:
| Task | Owner | Deadline |
| :--- | :--- | :--- |
| [Task 1 Description] | [Owner 1] | [Inferred Date/Day] |
| [Task 2 Description] | [Owner 2] | [Inferred Date/Day] |
| [Task 3 Description] | [Owner 3] | [Inferred Date/Day] |
| [Task 4 Description] | [Owner 4] | [Inferred Date/Day] |

Pending Issues:
* [Active blockers, dependencies, or outstanding timeline requirements]
</output_format>

<transcript>
{transcript}
</transcript>
"""

def generate_mom(transcript):
    prompt = PROMPT_TEMPLATE.format(transcript=transcript)

    # --- GROQ API MoM GENERATION ---
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    client = Groq(api_key=GROQ_API_KEY)
    
    chat_completion = client.chat.completions.create(
        messages=[{"role": "user", "content": prompt}],
        model="llama-3.1-8b-instant", # Groq officially hosted Llama 3.1 8B model
        temperature=0.0,
        max_tokens=768
    )

    return chat_completion.choices[0].message.content

    # --- COMMENTED OUT LOCAL OLLAMA LOGIC ---
    # response = ollama.chat(
    #     model=MODEL_NAME,
    #     messages=[{"role": "user", "content": prompt}],
    #     options={
    #         "temperature": 0.0,
    #         "num_predict": 768,
    #         "num_thread": 6,
    #         "num_ctx": 4096,
    #     }
    # )
    # return response["message"]["content"]