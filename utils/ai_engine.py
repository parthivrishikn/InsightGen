import json
import os
import anthropic
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv(override=True)

INSIGHTS_SYSTEM_PROMPT = """You are an expert, senior business intelligence analyst and data scientist.
Your job is to analyze dataset statistics and extract highly valuable, concrete, numbers-backed business insights.

You must follow these rules strictly:
1. Generate EXACTLY 5 insights.
2. Be specific. Reference actual numbers, percentages, and column names from the statistics.
3. Avoid generic, vague, or obvious observations (e.g. "Sales are high in some categories").
4. Each insight must contain:
   - "headline": string (maximum 8 words, plain text, no markdown bold markers)
   - "explanation": string (exactly 2 sentences quoting specific numbers from the stats)
   - "recommendation": string (exactly 1 sentence with a concrete, realistic business action)

Return ONLY a valid JSON array of 5 objects. Do NOT wrap the output in markdown code blocks.
"""


def _generate_with_gemini(contents, config: types.GenerateContentConfig) -> str:
    load_dotenv(override=True)
    gemini_key = os.getenv("GEMINI_API_KEY")
    if not gemini_key:
        raise ValueError("GEMINI_API_KEY is not set in your .env file.")

    client = genai.Client(api_key=gemini_key)
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=config,
        )
    except Exception as primary_error:
        print(f"Fallback to gemini-2.0-flash after gemini-2.5-flash error: {primary_error}")
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=contents,
            config=config,
        )
    return (response.text or "").strip()


def _generate_with_anthropic(system_prompt: str, messages: list, max_tokens: int = 1200, temperature: float = 0.2) -> str:
    load_dotenv(override=True)
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    if not anthropic_key:
        raise ValueError("ANTHROPIC_API_KEY is not set in your .env file.")

    client = anthropic.Anthropic(api_key=anthropic_key)
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=max_tokens,
        system=system_prompt,
        temperature=temperature,
        messages=messages,
    )
    return response.content[0].text.strip()


def generate_insights(stats: dict, domain: str = "Sales", provider: str = "Gemini") -> list:
    """
    Generate exactly 5 structured business insights using Gemini or Anthropic.
    Returns a list of dicts with keys: 'headline', 'explanation', 'recommendation'.
    """
    prompt = f"""Analyze the following dataset statistics for the '{domain}' domain and generate insights.

Dataset Statistics:
{json.dumps(stats, indent=2)}

Return a valid JSON array containing exactly 5 insights following the requested schema.
"""

    if provider == "Gemini":
        response_text = _generate_with_gemini(
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=INSIGHTS_SYSTEM_PROMPT,
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
    elif provider == "Anthropic":
        response_text = _generate_with_anthropic(
            system_prompt=INSIGHTS_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1500,
            temperature=0.2,
        )
    else:
        raise ValueError(f"Unknown provider: {provider}")

    try:
        if response_text.startswith("```"):
            lines = response_text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            response_text = "\n".join(lines).strip()

        parsed = json.loads(response_text)
        if isinstance(parsed, dict) and "insights" in parsed:
            parsed = parsed["insights"]
        if not isinstance(parsed, list):
            raise ValueError("Parsed output is not a JSON list.")
        return parsed[:5]
    except Exception as e:
        print(f"Error parsing AI JSON output: {e}\nRaw output: {response_text}")
        return [
            {
                "headline": "Data Analysis Completed",
                "explanation": (
                    f"The model responded but its output could not be parsed as structured cards. "
                    f"Total records analyzed: {stats.get('summary', {}).get('total_rows', 'N/A')}."
                ),
                "recommendation": "Try clicking Regenerate or review the summary stats in the Overview tab.",
            }
        ]


def generate_summary(stats: dict, domain: str = "Sales", provider: str = "Gemini") -> str:
    """Generate a concise executive summary paragraph for the dataset."""
    system_prompt = (
        "You are a senior business analyst. Write a concise 3-4 sentence executive summary "
        "highlighting dataset scope, standout metrics, and any data quality caveats."
    )
    prompt = f"Business domain: {domain}\n\nDataset statistics:\n{json.dumps(stats, indent=2)}"

    if provider == "Gemini":
        return _generate_with_gemini(
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.3,
                max_output_tokens=400,
            ),
        )
    elif provider == "Anthropic":
        return _generate_with_anthropic(
            system_prompt=system_prompt,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=400,
            temperature=0.3,
        )
    else:
        raise ValueError(f"Unknown provider: {provider}")


def answer_question(
    question: str,
    stats: dict,
    current_insights: list,
    history: list,
    provider: str = "Gemini",
) -> str:
    """Answer a natural-language business question using dataset stats and chat history."""
    system_prompt = """You are a friendly, senior business intelligence assistant.
Answer user questions about their dataset accurately using the provided statistics and insights.
Cite exact numbers, column names, and categories where relevant. Be concise and actionable.
If a question requires row-level data not present in the summary statistics, state that clearly.
If the user asks something unrelated to the data, politely guide them back.
"""

    context_prompt = f"""Dataset Statistics:
{json.dumps(stats, indent=2)}

Generated Insights:
{json.dumps(current_insights, indent=2)}

User Question: {question}
"""

    messages = [{"role": m["role"], "content": m["content"]} for m in history]
    messages.append({"role": "user", "content": context_prompt})

    if provider == "Gemini":
        contents = [
            types.Content(
                role="model" if m["role"] == "assistant" else "user",
                parts=[types.Part.from_text(text=m["content"])],
            )
            for m in messages
        ]
        return _generate_with_gemini(
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.5,
                max_output_tokens=800,
            ),
        )
    elif provider == "Anthropic":
        formatted_messages = [
            {
                "role": m["role"] if m["role"] in ("user", "assistant") else "user",
                "content": m["content"],
            }
            for m in messages
        ]
        return _generate_with_anthropic(
            system_prompt=system_prompt,
            messages=formatted_messages,
            max_tokens=800,
            temperature=0.5,
        )
    else:
        raise ValueError(f"Unknown provider: {provider}")
