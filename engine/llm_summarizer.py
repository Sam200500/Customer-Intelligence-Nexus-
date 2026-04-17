"""
LLM-Based Executive Summarization Module

Generates executive summaries of negative reviews using OpenAI GPT-4.
Provides insights into customer pain points and actionable recommendations.
"""

from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Optional

import pandas as pd

try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


def initialize_llm_client() -> Optional[OpenAI]:
    """Initialize OpenAI client with API key from environment."""
    if not HAS_OPENAI:
        return None
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("Warning: OPENAI_API_KEY not found. LLM features will be disabled.")
        return None
    
    return OpenAI(api_key=api_key)


def generate_aspect_summary(
    reviews: pd.DataFrame,
    aspect: str,
    max_reviews: int = 50,
    client: Optional[OpenAI] = None,
) -> dict[str, str]:
    """
    Generate an executive summary for a specific aspect from negative reviews.
    
    Args:
        reviews: DataFrame containing review data with 'sentiment_label' and 'review_text' columns
        aspect: The aspect to summarize (e.g., "Battery", "Camera")
        max_reviews: Maximum number of negative reviews to include
        client: OpenAI client instance
        
    Returns:
        Dictionary containing summary, key_issues, and recommendation
    """
    if client is None:
        client = initialize_llm_client()
        if client is None:
            return {
                "summary": "LLM service unavailable",
                "key_issues": [],
                "recommendation": "Configure OpenAI API key"
            }
    
    # Get negative reviews
    negative_reviews = reviews[reviews["sentiment_label"] == "negative"].copy()
    if negative_reviews.empty:
        return {
            "summary": f"No negative feedback found for {aspect}.",
            "key_issues": [],
            "recommendation": "Continue monitoring"
        }
    
    # Sample reviews
    sample_reviews = negative_reviews.sample(min(max_reviews, len(negative_reviews)))["review_text"].tolist()
    reviews_text = "\n".join([f"- {rev[:200]}" for rev in sample_reviews])
    
    prompt = f"""
    Analyze the following customer reviews about "{aspect}" and provide an executive summary.
    
    REVIEWS:
    {reviews_text}
    
    Provide your response in this exact JSON format:
    {{
        "summary": "A 3-sentence executive summary about the main issues with {aspect}",
        "key_issues": ["issue 1", "issue 2", "issue 3"],
        "impact": "Customer retention impact if addressed",
        "recommendation": "Specific action for the product team"
    }}
    
    Be specific with data-driven insights. Only mention statistics if they appear in reviews.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert product analyst providing executive summaries for C-level stakeholders."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=500
        )
        
        response_text = response.choices[0].message.content
        # Try to parse JSON from response
        try:
            result = json.loads(response_text)
        except json.JSONDecodeError:
            # Extract JSON from response if it's wrapped in text
            import re
            json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
            else:
                result = {
                    "summary": response_text,
                    "key_issues": [],
                    "impact": "See AI summary above",
                    "recommendation": "Review details with product team"
                }
        
        return result
        
    except Exception as e:
        print(f"Error calling OpenAI API: {e}")
        return {
            "summary": f"Error generating summary: {str(e)}",
            "key_issues": [],
            "recommendation": "Check API configuration"
        }


def generate_category_insights(
    reviews: pd.DataFrame,
    product_category: str,
    client: Optional[OpenAI] = None,
) -> str:
    """Generate strategic insights for a product category."""
    if client is None:
        client = initialize_llm_client()
        if client is None:
            return "LLM service unavailable"
    
    category_reviews = reviews[reviews["product_category"] == product_category]
    negative_share = (category_reviews["sentiment_label"] == "negative").mean()
    positive_share = (category_reviews["sentiment_label"] == "positive").mean()
    
    top_reviews = category_reviews[category_reviews["sentiment_label"] == "negative"].nlargest(5, "helpfulness_votes")
    review_excerpts = "\n".join([f"- {r}" for r in top_reviews["review_text"].tolist()[:3]])
    
    prompt = f"""
    Provide a strategic insight about the "{product_category}" category based on:
    - Negative sentiment share: {negative_share:.1%}
    - Positive sentiment share: {positive_share:.1%}
    - Top customer complaints:
    {review_excerpts}
    
    Provide ONE concise paragraph (3-4 sentences) suitable for executive briefing.
    Focus on business impact and strategic opportunities.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": "You are a strategic business analyst providing C-level insights."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=300
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        return f"Strategic insights unavailable: {str(e)}"


def generate_priority_actions(
    reviews: pd.DataFrame,
    aspect_matrix: pd.DataFrame,
    client: Optional[OpenAI] = None,
) -> list[str]:
    """Generate prioritized action items for product leadership."""
    if client is None:
        client = initialize_llm_client()
        if client is None:
            return []
    
    critical_aspects = aspect_matrix[aspect_matrix["status"] == "Critical"].head(5)
    aspects_text = "\n".join([f"- {row['aspect']}: {row['avg_sentiment']:.2f} sentiment ({row['mentions']} mentions)" 
                              for _, row in critical_aspects.iterrows()])
    
    prompt = f"""
    Based on these critical product issues:
    {aspects_text}
    
    Generate 3-4 prioritized action items for the executive team (numbered, max 1 line each).
    Format: "1. [Department] - [Specific action] (expected impact)"
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4",
            messages=[
                {
                    "role": "system",
                    "content": "You are a product strategy advisor."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.7,
            max_tokens=400
        )
        
        actions = response.choices[0].message.content.split("\n")
        return [a.strip() for a in actions if a.strip()]
        
    except Exception as e:
        return [f"Error: {str(e)}"]
